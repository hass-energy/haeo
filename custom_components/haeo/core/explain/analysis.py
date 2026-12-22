"""Explain a solved plan: what it does in a period, and the reasons, read from the model and the outputs."""

from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import reduce
from typing import (
    Any,  # noqa: TID251  # a network's connections are Connection[Any]: Element is invariant in its output names, see connection.py
)

import numpy as np
from numpy.typing import NDArray

from custom_components.haeo.core.model import Network, OutputData, OutputType
from custom_components.haeo.core.model.element import NetworkElement
from custom_components.haeo.core.model.elements.battery import Battery
from custom_components.haeo.core.model.elements.connection import Connection
from custom_components.haeo.core.model.elements.segments import PowerLimitSegment
from custom_components.haeo.core.schema.elements import ELEMENT_CONFIG_SCHEMAS, ElementConfigData
from custom_components.haeo.core.schema.field_hints import extract_field_hints

from .types import (
    ElementGroup,
    EnergyFlow,
    ExpectedEnergy,
    Flow,
    LaterFlow,
    LaterValue,
    Limit,
    PlanExplanation,
    PlanItem,
    PriceRange,
    Reason,
    Shortage,
    StoredEnergy,
    TimeSpan,
    Unused,
)

# Smallest power, in kW, that counts as flowing: less shows as 0.0 kW
FLOW_THRESHOLD = 0.05
# Prices per kWh closer than this are equal: the difference is far below what any decision turns on
PRICE_TOLERANCE = 5e-4
# Smallest energy, in kWh, that is shown: less shows as 0.0 kWh
ENERGY_THRESHOLD = 0.05
# Smallest shadow price, per kWh, that counts as a reached limit
LIMIT_THRESHOLD = 1e-6
# The input field that holds what an element is expected to produce or consume
FORECAST_FIELD = "forecast"

type Outputs = Mapping[str, Mapping[str, Mapping[str, OutputData]]]
type Decision = frozenset[tuple[str, str]]


def participant_name(model_element: str, participants: Collection[str]) -> str:
    """Return the configured element a model element belongs to, such as ``Grid`` for ``Grid:import``."""
    owners = [name for name in participants if model_element == name or model_element.startswith(f"{name}:")]
    return max(owners, key=len, default=model_element)


def decision(explanation: PlanExplanation) -> Decision:
    """Return what the plan decided: the outputs that flow, without their amounts."""
    return frozenset((item.element, flow.output) for item in explanation.items for flow in item.flows)


def explain[DeviceName: str, OutputName: str](
    network: Network,
    element_outputs: Mapping[str, Mapping[DeviceName, Mapping[OutputName, OutputData]]],
    participants: Mapping[str, ElementConfigData],
    times: Sequence[float],
    unit: str,
    *,
    period: int = 0,
    previous: Decision | None = None,
) -> PlanExplanation:
    """Explain what the plan does in a period and why.

    ``times`` are the period boundaries in seconds since the epoch. ``previous`` is
    the decision last reported, so the plan names the elements whose decision
    changed since.
    """
    outputs: Outputs = {
        element: {
            str(device): {str(name): data for name, data in device_outputs.items()}
            for device, device_outputs in devices.items()
        }
        for element, devices in element_outputs.items()
    }
    groups = _groups(outputs, participants)
    named = {element: group.name for group in groups for element in group.elements}
    shown = _combined(outputs, groups)
    end = _decision_end(shown, period, len(times) - 1)
    forecasts = _element_forecasts(participants, named)
    return PlanExplanation(
        start=_time(times[period]),
        end=_time(times[end]),
        unit=unit,
        items=_plan(shown, times, period, end, previous),
        reasons=(
            *_with_limits(
                _EnergyFlows(network, participants, named, forecasts, times).reasons(period, end),
                outputs,
                period,
            ),
            *_unused(shown, forecasts, times, period, end),
            *_shortages(shown, forecasts, times, period, end),
        ),
        groups=groups,
    )


def _groups(outputs: Outputs, participants: Mapping[str, ElementConfigData]) -> tuple[ElementGroup, ...]:
    """Return the elements shown as one: two or more of one type that only produce, following a forecast."""
    by_type: dict[str, list[str]] = {}
    for element, config in participants.items():
        directions = {
            data.direction
            for device in outputs.get(element, {}).values()
            for data in device.values()
            if data.type == OutputType.POWER and data.direction is not None
        }
        if directions == {"+"} and next(_forecast_values(config, "+"), None) is not None:
            by_type.setdefault(config["element_type"], []).append(element)
    return tuple(
        ElementGroup(", ".join(elements), element_type, tuple(elements))
        for element_type, elements in by_type.items()
        if len(elements) > 1
    )


def _combined(outputs: Outputs, groups: Sequence[ElementGroup]) -> Outputs:
    """Return the outputs with each group's elements as one, their power outputs added together."""
    group_of = {element: group for group in groups for element in group.elements}
    combined: dict[str, Mapping[str, Mapping[str, OutputData]]] = {}
    for element, devices in outputs.items():
        group = group_of.get(element)
        if group is None:
            combined[element] = devices
        elif group.name not in combined:
            combined[group.name] = _added([outputs[member] for member in group.elements if member in outputs])
    return combined


def _added(members: Sequence[Mapping[str, Mapping[str, OutputData]]]) -> dict[str, dict[str, OutputData]]:
    """Return the power outputs of several elements, each added up over the elements by device and name."""
    added: dict[str, dict[str, OutputData]] = {}
    for devices in members:
        for device, device_outputs in devices.items():
            for name, data in device_outputs.items():
                if data.type != OutputType.POWER:
                    continue
                totals = added.setdefault(device, {})
                total = totals.get(name)
                totals[name] = (
                    data if total is None else replace(total, values=tuple(np.add(total.values, data.values)))
                )
    return added


def _element_forecasts(
    participants: Mapping[str, ElementConfigData], named: Mapping[str, str]
) -> dict[str, dict[str, NDArray[np.float64]]]:
    """Return each element's forecast in each direction, a group's added together under the group's name."""
    forecasts: dict[str, dict[str, NDArray[np.float64]]] = {}
    for element, config in participants.items():
        for direction in ("+", "-"):
            for values in _forecast_values(config, direction):
                by_direction = forecasts.setdefault(named.get(element, element), {})
                total = by_direction.get(direction)
                by_direction[direction] = values if total is None else total + values
    return forecasts


def _decision_end(outputs: Outputs, period: int, n_periods: int) -> int:
    """Return the boundary where the plan first decides differently from the period, or the end of the horizon."""
    decided = _decision_in(outputs, period)
    end = period + 1
    while end < n_periods and _decision_in(outputs, end) == decided:
        end += 1
    return end


def _decision_in(outputs: Outputs, period: int) -> Decision:
    """Return what the plan decides in a period: the outputs that flow."""
    return frozenset(
        (element, name)
        for element, devices in outputs.items()
        for device in devices.values()
        for name, _ in _flowing(device.items(), period)
    )


def _flowing(device_outputs: Iterable[tuple[str, OutputData]], period: int) -> Iterator[tuple[str, float]]:
    """Return the power outputs that flow in a period, with their power."""
    for name, data in device_outputs:
        if data.type == OutputType.POWER and data.direction is not None and data.values[period] > FLOW_THRESHOLD:
            yield name, float(data.values[period])


def _time(timestamp: float) -> datetime:
    return datetime.fromtimestamp(timestamp, tz=UTC)


def _span(times: Sequence[float], start: int, end: int) -> TimeSpan:
    """Return the time between two boundaries, without an end where the plan ends."""
    return TimeSpan(_time(times[start]), _time(times[end]) if end < len(times) - 1 else None)


def _next_stretch(holds: NDArray[np.bool_], start: int) -> tuple[int, int] | None:
    """Return the boundaries of the first stretch of periods from ``start`` on where a condition holds."""
    found = np.flatnonzero(holds[start:])
    if not len(found):
        return None
    first = start + int(found[0])
    after = np.flatnonzero(~holds[first:])
    return first, first + int(after[0]) if len(after) else len(holds)


def _plan(
    outputs: Outputs, times: Sequence[float], period: int, end: int, previous: Decision | None
) -> tuple[PlanItem, ...]:
    """Return what each element does: the power outputs that flow in the period, and its charge level until the end."""
    changed: list[PlanItem] = []
    unchanged: list[PlanItem] = []
    for element, devices in outputs.items():
        device_outputs = [(name, data) for device in devices.values() for name, data in device.items()]
        flows = tuple(Flow(name, power) for name, power in _flowing(device_outputs, period))
        level = next(
            (
                (float(data.values[period]) * 100.0, float(data.values[end]) * 100.0)
                for _, data in device_outputs
                if data.type == OutputType.STATE_OF_CHARGE and data.direction is None
            ),
            None,
        )
        before = None
        if previous is not None:
            was = tuple(sorted(output for owner, output in previous if owner == element and _is_flow(devices, output)))
            if was != tuple(sorted(flow.output for flow in flows)):
                before = was
        if not flows and level is None and before is None:
            continue
        later = _next_discharge(device_outputs, times, period) if level is not None else None
        item = PlanItem(element, flows, level, before, later)
        (changed if before is not None else unchanged).append(item)
    return (*changed, *unchanged)


def _next_discharge(
    device_outputs: Sequence[tuple[str, OutputData]], times: Sequence[float], period: int
) -> LaterFlow | None:
    """Return when a storage element next discharges, or None when it does in the period or not at all."""
    for name, data in device_outputs:
        if data.type == OutputType.POWER and data.direction == "+":
            stretch = _next_stretch(np.asarray(data.values, dtype=float) > FLOW_THRESHOLD, period)
            if stretch is not None and stretch[0] > period:
                return LaterFlow(name, _span(times, *stretch))
    return None


def _is_flow(devices: Mapping[str, Mapping[str, OutputData]], output: str) -> bool:
    return any(output in device and device[output].type == OutputType.POWER for device in devices.values())


def _forecast_values(config: ElementConfigData, direction: str) -> Iterator[NDArray[np.float64]]:
    """Return the values of an element's forecast inputs in a direction."""
    hints = extract_field_hints(ELEMENT_CONFIG_SCHEMAS[config["element_type"]])
    for section, fields in hints.items():
        hint = fields.get(FORECAST_FIELD)
        section_config = config.get(section)
        if hint is None or hint.direction != direction or not isinstance(section_config, Mapping):
            continue
        if (values := section_config.get(FORECAST_FIELD)) is not None:
            yield np.atleast_1d(np.asarray(values, dtype=float))


class _EnergyFlows:
    """The energy between elements in a solved plan, and what it costs along the connections it takes."""

    def __init__(
        self,
        network: Network,
        participants: Mapping[str, ElementConfigData],
        named: Mapping[str, str],
        forecasts: Mapping[str, Mapping[str, NDArray[np.float64]]],
        times: Sequence[float],
    ) -> None:
        self._participants = participants
        self._named = named
        self._forecasts = forecasts
        self._times = times
        self._elements = {
            name: element for name, element in network.elements.items() if isinstance(element, NetworkElement)
        }
        self._stored = {
            name: _stored_value(element) for name, element in self._elements.items() if isinstance(element, Battery)
        }
        self._salvage = {
            name: float(element.salvage_value)
            for name, element in self._elements.items()
            if isinstance(element, Battery)
        }
        self._ways = [
            _Way(
                connection=element,
                price=element.tag_prices(network.cost_coefficients),
                efficiency=element.tag_efficiencies(),
                power=element.tag_power(),
                open=_open(element, network.n_periods),
            )
            for element in network.elements.values()
            if isinstance(element, Connection)
        ]
        self._received = self._net_power()
        self._deliveries: dict[tuple[str, int, str], tuple[NDArray[np.float64], NDArray[np.float64]]] = {}

    def reasons(self, period: int, end: int) -> list[Reason]:
        """Return the flows of the periods until the end, those not used, and what stored energy is worth."""
        used = self._used(period, end)
        free = {costs.receiver for flow, costs in used if any(self._is_free([source]) for source in flow.sources)}
        return [
            *_joined([flow for flow, _ in used]),
            *self._cheapest_unused(used, period, end),
            *self._charging_unused(period, end),
            *self._free_charging_later(end, free),
            *(self._stored_energy(name, period) for name in self._stored),
        ]

    def _net_power(self) -> dict[tuple[str, int], NDArray[np.float64]]:
        """Return the power of each tag each element receives in each period, negative where it gives it."""
        net: dict[tuple[str, int], NDArray[np.float64]] = {}
        for way in self._ways:
            for tag, power in way.power.items():
                source, target = (way.connection.source, tag), (way.connection.target, tag)
                net[source] = net.get(source, np.zeros_like(power)) - power
                net[target] = net.get(target, np.zeros_like(power)) + power * way.efficiency[tag]
        return net

    def _name(self, element: str) -> str:
        """Return the name a model element is shown under."""
        owner = participant_name(element, self._participants)
        return self._named.get(owner, owner)

    def _is_free(self, sources: Iterable[str]) -> bool:
        """Return whether all of some elements produce what a forecast gives, which costs nothing."""
        return all("+" in self._forecasts.get(source, {}) for source in sources)

    def _givers(self, tag: int, period: int, receiver: str) -> list[str]:
        """Return the model elements that give energy of a tag in a period, at least the one that gives most."""
        given = {
            element: -float(power[period])
            for (element, given_tag), power in self._received.items()
            if given_tag == tag and element != receiver and power[period] < 0.0
        }
        return [name for name, power in given.items() if power > FLOW_THRESHOLD] or [max(given, key=lambda n: given[n])]

    def _delivered(self, source: str, tag: int, destination: str) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
        """Return what a kWh of a tag from an element costs delivered to another in each period, and earns there.

        The cost is the lowest over the ways between them, infinite where all are
        closed. It starts at the value of energy taken from storage, and at
        nothing otherwise. Sold energy costs what it does where it leaves, and
        earns the price of the connection it leaves over.
        """
        key = (source, tag, destination)
        if key not in self._deliveries:
            self._deliveries[key] = self._cheapest_way(source, tag, destination)
        return self._deliveries[key]

    def _cheapest_way(self, source: str, tag: int, destination: str) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
        """Return the cost and earnings of ``_delivered`` from every way between two elements."""
        start = self._stored.get(source, np.zeros(len(self._times) - 1))
        costs = np.full_like(start, np.inf)
        earns = np.zeros_like(start)
        pending = [(source, start, frozenset({source}))]
        while pending:
            at, cost, passed = pending.pop()
            for way in self._ways:
                connection = way.connection
                if connection.source != at or connection.target in passed or tag not in way.price:
                    continue
                arriving = np.where(way.open, (cost + way.price[tag]) / way.efficiency[tag], np.inf)
                if connection.target == destination:
                    leaving = np.where(way.open, cost, np.inf)
                    offered = leaving if self._sells(connection) else arriving
                    earns = np.where(offered < costs, -way.price[tag], earns)
                    costs = np.minimum(costs, offered)
                elif connection.target not in self._stored and not self._buys(connection.target):
                    pending.append((connection.target, arriving, passed | {connection.target}))
        return costs, earns

    def _sells(self, connection: Connection[Any]) -> bool:
        """Return whether an external connection belongs to the element it leads to, so it takes energy out."""
        owners = {participant_name(name, self._participants) for name in (connection.name, connection.target)}
        return connection.is_external and len(owners) == 1

    def _buys(self, element: str) -> bool:
        """Return whether energy is sold to an element, so none passes through it."""
        return any(way.connection.target == element and self._sells(way.connection) for way in self._ways)

    def _tags(self, source: str, destination: str) -> Iterator[int]:
        """Return the tags of energy an element gives that another takes."""
        outbound, inbound = self._elements[source].outbound_tags, self._elements[destination].inbound_tags
        for tag in sorted({tag for way in self._ways for tag in way.price}):
            if (outbound is None or tag in outbound) and (inbound is None or tag in inbound):
                yield tag

    def _used(self, period: int, end: int) -> "list[tuple[EnergyFlow, _Costs]]":
        """Return the flows that run in the periods until the end, with their cost in each, the free ones first."""
        n_periods = len(self._times) - 1
        prices: dict[tuple[tuple[str, ...], str], NDArray[np.float64]] = {}
        values: dict[tuple[tuple[str, ...], str], NDArray[np.float64]] = {}
        for (receiver, tag), power in self._received.items():
            for at in range(period, end):
                if power[at] <= FLOW_THRESHOLD:
                    continue
                givers = self._givers(tag, at, receiver)
                names = {self._name(giver) for giver in givers}
                sources = tuple(sorted(names, key=lambda name: (not self._is_free([name]), name)))
                if sources == (self._name(receiver),):
                    continue
                key = (sources, receiver)
                paid = [giver for giver in givers if not self._is_free([self._name(giver)])]
                delivered = [self._delivered(giver, tag, receiver) for giver in paid or givers]
                price = prices.setdefault(key, np.full(n_periods, np.nan))
                cost, earns = max((float(costs[at]), float(earned[at])) for costs, earned in delivered)
                price[at] = np.fmax(price[at], cost)
                if self._buys(receiver):
                    # Free energy has no price of its own, so what it costs on the way comes off what it earns
                    values.setdefault(key, np.full(n_periods, np.nan))[at] = earns if paid else earns - cost
        flows = [
            (
                EnergyFlow(
                    sources,
                    (self._name(receiver),),
                    price=None if self._is_free(sources) else _price_range(price),
                    value=_price_range(values[sources, receiver]) if (sources, receiver) in values else None,
                ),
                _Costs(receiver, price),
            )
            for (sources, receiver), price in prices.items()
        ]
        return sorted(
            flows,
            key=lambda used: (
                used[0].price is not None,
                used[0].value is not None,
                used[1].receiver not in self._stored,
            ),
        )

    def _payable(self) -> Iterator[str]:
        """Return the model elements whose energy has a price: storage, and what produces without a forecast."""
        for name, element in self._elements.items():
            if element.is_source and element.outbound_tags != frozenset() and not self._is_free([self._name(name)]):
                yield name

    def _cost(self, source: str, destination: str) -> NDArray[np.float64]:
        """Return the least a kWh from an element costs delivered to another in each period."""
        costs = [self._delivered(source, tag, destination)[0] for tag in self._tags(source, destination)]
        return reduce(np.minimum, costs, np.full(len(self._times) - 1, np.inf))

    def _cheapest_unused(
        self, used: "Sequence[tuple[EnergyFlow, _Costs]]", period: int, end: int
    ) -> Iterator[EnergyFlow]:
        """Return, for each element served with paid energy, the cheapest source it does not use."""
        served: dict[str, list[EnergyFlow]] = {}
        paid: dict[str, NDArray[np.float64]] = {}
        for flow, costs in used:
            served.setdefault(costs.receiver, []).append(flow)
            if flow.price is not None and flow.value is None:
                paid[costs.receiver] = np.fmax(paid.get(costs.receiver, costs.price), costs.price)
        for receiver, price in paid.items():
            using = {source for flow in served[receiver] for source in flow.sources} | {self._name(receiver)}
            extras = {
                self._name(source): extra
                for source in self._payable()
                if self._name(source) not in using
                and (extra := _price_range((self._cost(source, receiver) - price)[period:end])) is not None
            }
            if extras:
                source = min(extras, key=lambda name: extras[name].lowest + extras[name].highest)
                yield EnergyFlow((source,), (self._name(receiver),), extra=extras[source])

    def _charging_unused(self, period: int, end: int) -> Iterator[EnergyFlow]:
        """Return, for each idle storage element, how much more charging it costs than its energy is worth."""
        for name, value in self._stored.items():
            idle = all(
                np.all(np.abs(power[period:end]) <= FLOW_THRESHOLD)
                for (element, _), power in self._received.items()
                if element == name
            )
            extras = {
                self._name(source): extra
                for source in self._payable()
                if idle
                and source not in self._stored
                and (extra := _price_range((self._cost(source, name) - value)[period:end])) is not None
            }
            if extras:
                source = min(extras, key=lambda other: extras[other].lowest + extras[other].highest)
                yield EnergyFlow((source,), (self._name(name),), extra=extras[source])

    def _free_charging_later(self, end: int, charging: Collection[str]) -> Iterator[EnergyFlow]:
        """Return, for each storage element free energy does not charge yet, when it next does and what is forecast."""
        n_periods = len(self._times) - 1
        for name in self._stored:
            if name in charging:
                continue
            sources = [
                {
                    self._name(giver)
                    for (receiver, tag), power in self._received.items()
                    if receiver == name and power[at] > FLOW_THRESHOLD
                    for giver in self._givers(tag, at, name)
                    if self._is_free([self._name(giver)])
                }
                for at in range(n_periods)
            ]
            stretch = _next_stretch(np.array([bool(names) for names in sources]), end)
            if stretch is None:
                continue
            first, last = stretch
            names = sorted(set().union(*sources[first:last]))
            hours = _hours(self._times)[first:last]
            energy = sum(float(np.sum(self._forecasts[source]["+"][first:last] * hours)) for source in names)
            yield EnergyFlow(
                tuple(names),
                (self._name(name),),
                expected=ExpectedEnergy(_span(self._times, first, last), energy),
            )

    def _stored_energy(self, name: str, period: int) -> StoredEnergy:
        """Return what a kWh kept in a storage element is worth, and what it next changes to."""
        values = self._stored[name]
        value = float(values[period])
        n_periods = len(values)
        later: LaterValue | None = None
        if (changed := _next_stretch(np.abs(values - value) > PRICE_TOLERANCE, period)) is not None:
            start = changed[0]
            following = _next_stretch(np.abs(values - values[start]) > PRICE_TOLERANCE, start)
            stop = following[0] if following is not None else n_periods
            later = LaterValue(float(values[start]), _span(self._times, start, stop))
        elif abs(self._salvage[name] - value) > PRICE_TOLERANCE:
            later = LaterValue(self._salvage[name], TimeSpan(_time(self._times[-1]), None))
        return StoredEnergy(self._name(name), value, later)


@dataclass(frozen=True, slots=True)
class _Way:
    """A connection with the price, efficiency and power of each tag, and the periods power can take it."""

    connection: Connection[Any]
    price: dict[int, NDArray[np.float64]]
    efficiency: dict[int, NDArray[np.float64]]
    power: dict[int, NDArray[np.float64]]
    open: NDArray[np.bool_]


@dataclass(frozen=True, slots=True)
class _Costs:
    """What a kWh of a used flow costs in each period, not a number where it does not run."""

    receiver: str
    price: NDArray[np.float64]


def _price_range(prices: NDArray[np.float64]) -> PriceRange | None:
    """Return the lowest and highest of the prices that are numbers, or None when none is."""
    known = prices[np.isfinite(prices)]
    return PriceRange(float(known.min()), float(known.max())) if len(known) else None


def _joined(flows: Sequence[EnergyFlow]) -> Iterator[EnergyFlow]:
    """Return the flows with those from the same sources that differ in nothing but their destination as one."""
    joined: dict[tuple[tuple[str, ...], PriceRange | None, PriceRange | None], EnergyFlow] = {}
    for flow in flows:
        key = (flow.sources, flow.price, flow.value)
        same = joined.get(key)
        joined[key] = (
            flow
            if same is None
            else replace(same, destinations=tuple(dict.fromkeys((*same.destinations, *flow.destinations))))
        )
    yield from joined.values()


def _stored_value(battery: Battery) -> NDArray[np.float64]:
    """Return what a kWh kept in a storage element is worth in each period.

    Stored energy has no origin, so it has one value. The solver can value a tag
    that does not flow into the element higher than the energy it would become,
    and never lower.
    """
    value: NDArray[np.float64] = np.min(list(battery.energy_values().values()), axis=0)
    return value


def _open(connection: Connection[Any], n_periods: int) -> NDArray[np.bool_]:
    """Return the periods in which no power limit of a connection is zero."""
    limits = [
        np.broadcast_to(np.asarray(segment.max_power, dtype=float), n_periods) > 0.0
        for segment in connection.segments.values()
        if isinstance(segment, PowerLimitSegment) and segment.max_power is not None
    ]
    return np.all(limits, axis=0) if limits else np.ones(n_periods, dtype=bool)


def _limits(outputs: Outputs, period: int) -> Iterator[tuple[Limit, str | None]]:
    """Return the limits reached in the period, with the value and the direction of the output each limits."""
    for element, devices in outputs.items():
        for device in devices.values():
            for name, data in device.items():
                if data.type != OutputType.LIMIT_SHADOW_PRICE or data.limits is None:
                    continue
                if abs(data.values[period]) <= LIMIT_THRESHOLD:
                    continue
                limited = device[data.limits]
                index = period + 1 if len(limited.values) > len(data.values) else period
                value = float(limited.values[index]) * (100.0 if limited.unit == "%" else 1.0)
                yield Limit(element, name, data.limits, value, limited.unit), limited.direction


def _with_limits(reasons: Sequence[Reason], outputs: Outputs, period: int) -> Iterator[Reason]:
    """Return the reasons with the limits reached in the period, each on the flow it holds back.

    A limit on an element's power holds back the one flow that starts or ends
    there. Where there are several, or none, it is a reason of its own, as is a
    limit of a charge level.
    """
    flows = [reason for reason in reasons if isinstance(reason, EnergyFlow) and reason.extra is None]
    held: dict[int, list[Limit]] = {}
    own: list[Limit] = []
    for limit, direction in _limits(outputs, period):
        ends = {"+": "sources", "-": "destinations"}.get(direction or "")
        matching = [
            flow
            for flow in flows
            if ends is not None and flow.expected is None and getattr(flow, ends) == (limit.element,)
        ]
        if len(matching) == 1:
            held.setdefault(id(matching[0]), []).append(limit)
        else:
            own.append(limit)
    for reason in reasons:
        if isinstance(reason, EnergyFlow) and id(reason) in held:
            yield replace(reason, limits=tuple(held[id(reason)]))
        else:
            yield reason
    yield from own


def _below_forecast(
    outputs: Outputs,
    forecasts: Mapping[str, Mapping[str, NDArray[np.float64]]],
    direction: str,
    times: Sequence[float],
    period: int,
    end: int,
) -> Iterator[tuple[str, float]]:
    """Return the elements whose power in a direction is below their forecast until the end, with the energy in kWh."""
    hours = _hours(times)[period:end]
    for element, devices in outputs.items():
        forecast = forecasts.get(element, {}).get(direction)
        if forecast is None:
            continue
        for device in devices.values():
            for data in device.values():
                if data.type == OutputType.POWER and data.direction == direction and not data.fixed:
                    below = np.maximum(forecast - np.asarray(data.values, dtype=float), 0.0)[period:end]
                    if (energy := float(np.sum(below * hours))) > ENERGY_THRESHOLD:
                        yield element, energy


def _unused(
    outputs: Outputs,
    forecasts: Mapping[str, Mapping[str, NDArray[np.float64]]],
    times: Sequence[float],
    period: int,
    end: int,
) -> Iterator[Unused]:
    """Return the production the plan does not use until the end."""
    for element, energy in _below_forecast(outputs, forecasts, "+", times, period, end):
        yield Unused(element, energy)


def _shortages(
    outputs: Outputs,
    forecasts: Mapping[str, Mapping[str, NDArray[np.float64]]],
    times: Sequence[float],
    period: int,
    end: int,
) -> Iterator[Shortage]:
    """Return the consumption the plan does not serve until the end, and the targets it falls short of at the end."""
    for element, energy in _below_forecast(outputs, forecasts, "-", times, period, end):
        yield Shortage(element, energy)
    for element, devices in outputs.items():
        for device in devices.values():
            for data in device.values():
                if data.type == OutputType.SHORTFALL:
                    energy = float(data.values[min(end, len(data.values) - 1)])
                    if energy > ENERGY_THRESHOLD:
                        yield Shortage(element, energy)


def _hours(times: Sequence[float]) -> NDArray[np.float64]:
    """Return the length of each period in hours."""
    return np.diff(np.asarray(times, dtype=float)) / 3600.0
