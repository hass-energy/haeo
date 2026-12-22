"""Render a plan explanation as text from translations: a line for the plan, and one for its reasons.

Both lines share one format, ``Word [from-to] Name: details | Name: details``.
Signs and order are the same in every language: a translation is only a label,
never part of a sentence. Numbers and times follow a ``TextFormat``.

``common`` holds HAEO's ``common`` translations by key. Plan words are
``plan_<output>`` and limit labels ``limit_<output>``; an output without a plan
word shows only its power, and a limit without a label shows its sensor's name.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, tzinfo

from .types import (
    Difference,
    EnergyFlow,
    Limit,
    PlanExplanation,
    PlanItem,
    PriceRange,
    Reason,
    Shortage,
    StoredEnergy,
    TimeSpan,
    Unused,
    decimals,
)

# Smallest change of charge level, in percent, shown as a change
LEVEL_CHANGE = 0.5


@dataclass(frozen=True, slots=True)
class ExplanationNames:
    """The translations an explanation's text is made from, each by its key.

    ``sensor_names`` holds the names of HAEO's sensors by output name,
    ``input_names`` those of its input entities by translation key, and
    ``element_types`` the name of each element type, which stands for a group of
    elements of that type.
    """

    common: Mapping[str, str]
    sensor_names: Mapping[str, str]
    input_names: Mapping[str, str]
    element_types: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class TextFormat:
    """How numbers and times are written: the time zone, the decimal sign, and a clock of 12 or 24 hours."""

    time_zone: tzinfo
    decimal_sign: str = "."
    twelve_hours: bool = False


def render_plan(explanation: PlanExplanation, names: ExplanationNames, text_format: TextFormat) -> str:
    """Return what the plan does as one line, with what was planned where it revises an earlier plan."""
    text = _Text(explanation, names, text_format)
    word = "explain_plan" if explanation.revises is None else "explain_revision"
    differences: dict[str, list[Difference]] = {}
    for difference in explanation.revises or ():
        differences.setdefault(difference.element, []).append(difference)
    parts = [(item.element, text.item(item, differences.pop(item.element, []))) for item in explanation.items]
    parts.extend((element, [text.difference(d) for d in found]) for element, found in differences.items())
    return text.line(word, ((text.name(element), details) for element, details in parts))


def render_reasons(explanation: PlanExplanation, names: ExplanationNames, text_format: TextFormat) -> str | None:
    """Return why the plan does it as one line, or None when it has no reasons."""
    if not explanation.reasons:
        return None
    text = _Text(explanation, names, text_format)
    parts: dict[str, list[str]] = {}
    # What an element does not use shows where the energy it does produce goes
    used: dict[str, str] = {}
    for reason in explanation.reasons:
        name = text.reason_name(reason)
        if isinstance(reason, EnergyFlow) and reason.extra is None and reason.expected is None:
            for source in reason.sources:
                used.setdefault(source, name)
        elif isinstance(reason, Unused):
            name = used.get(reason.element, name)
        parts.setdefault(name, []).extend(text.reason(reason))
    return text.line("explain_reason", parts.items())


class _Text:
    """Turns the parts of an explanation into text."""

    def __init__(self, explanation: PlanExplanation, names: ExplanationNames, text_format: TextFormat) -> None:
        self._explanation = explanation
        self._names = names
        self._common = names.common
        self._groups = {
            group.name: names.element_types.get(group.element_type, group.name) for group in explanation.groups
        }
        self._format = text_format
        self._start = explanation.start.astimezone(text_format.time_zone)

    def line(self, word: str, parts: Iterable[tuple[str, list[str]]]) -> str:
        """Return an entry: its word, the plan's range, and each name with its details."""
        shown = " | ".join(f"{name}: {', '.join(details)}" if details else name for name, details in parts)
        span = self._span(TimeSpan(self._explanation.start, self._explanation.end))
        return f"{self._common[word]} {span} {shown}"

    def name(self, element: str) -> str:
        """Return the name an element shows under: its type's for a group."""
        return self._groups.get(element, element)

    def _clock(self, local: datetime) -> str:
        """Return the time of day of a local time."""
        if self._format.twelve_hours:
            return f"{local.hour % 12 or 12}:{local:%M} {'AM' if local.hour < 12 else 'PM'}"  # noqa: PLR2004  # noon
        return f"{local:%H:%M}"

    def _time(self, moment: datetime) -> str:
        """Return the time of day, after the weekday when it is not on the day the plan starts."""
        local = moment.astimezone(self._start.tzinfo)
        clock = self._clock(local)
        if local.date() == self._start.date():
            return clock
        return f"{self._common[f'explain_weekday_{local.isoweekday()}']} {clock}"

    def _span(self, span: TimeSpan) -> str:
        """Return a stretch of time in brackets, the weekday of its end only where that is another day."""
        start = self._time(span.start)
        if span.end is None:
            return f"[{start}+]"
        if span.end == span.start:
            return f"[{start}]"
        zone = self._start.tzinfo
        same_day = span.end.astimezone(zone).date() == span.start.astimezone(zone).date()
        end = self._clock(span.end.astimezone(zone)) if same_day else self._time(span.end)
        return f"[{start}-{end}]"

    def _flow(self, output: str, power: str) -> str:
        word = self._common.get(f"plan_{output}")
        return f"{word} {power}" if word else power

    def item(self, item: PlanItem, differences: list[Difference]) -> list[str]:
        """Return what an element does, what was planned instead, and when it next discharges."""
        powers = [self._amount(flow.power, "kW") for flow in item.flows]
        idle = self._common["explain_idle"]
        flows = ", ".join(self._flow(flow.output, power) for flow, power in zip(item.flows, powers, strict=True))
        level = ""
        steady = True
        if item.charge_level is not None:
            start, end = (self._amount(level, "%") for level in item.charge_level)
            steady = start == end or abs(item.charge_level[1] - item.charge_level[0]) < LEVEL_CHANGE
            level = f"({start})" if steady else f"({start} → {end})"
            powers.append(start)
        now = flows or (idle if steady or item.previous is not None else "")
        if item.previous is not None:
            words = [word for output in item.previous if (word := self._common.get(f"plan_{output}"))]
            before = ", ".join(words) if item.previous else idle
            # An element whose name says what it does has no word for what it did
            now = f"{before} → {now}" if before else now
        details = [" ".join(part for part in (now, level) if part)]
        for difference in differences:
            shown = difference.input is None and self._value(difference.value, difference.unit) in powers
            details.append(self._planned(difference) if shown else self.difference(difference))
        if item.next_discharge is not None:
            word = self._common.get(f"plan_{item.next_discharge.output}", "")
            details.append(f"{self._span(item.next_discharge.span)} {word}".rstrip())
        return details

    def _planned(self, difference: Difference) -> str:
        return f"{self._common['explain_planned']} {self._value(difference.planned, difference.unit)}"

    def difference(self, difference: Difference) -> str:
        """Return an input's value and what was planned, under its name."""
        if difference.input is not None:
            label = self._names.input_names.get(difference.input, difference.input)
            label = label.format(item_name=difference.item or "")
        else:
            label = self._common["explain_forecast"] if difference.unit != "%" else ""
        value = f"{label} {self._value(difference.value, difference.unit)}, {self._planned(difference)}".lstrip()
        return value if difference.span is None else f"{self._span(difference.span)} {value}"

    def _value(self, value: float | bool, unit: str | None) -> str:  # noqa: FBT001  # an input is a number or on and off
        if isinstance(value, bool):
            return self._common["explain_on" if value else "explain_off"]
        return self._amount(value, unit)

    def reason_name(self, reason: Reason) -> str:
        """Return the element a reason is about, or where its energy comes from and goes."""
        if isinstance(reason, EnergyFlow):
            return f"{self._together(reason.sources)} → {self._together(reason.destinations)}"
        return self.name(reason.element)

    def _together(self, elements: tuple[str, ...]) -> str:
        names = " + ".join(self.name(element) for element in elements)
        return f"({names})" if len(elements) > 1 else names

    def reason(self, reason: Reason) -> list[str]:
        """Return the details of a reason."""
        match reason:
            case EnergyFlow():
                return self._energy_flow(reason)
            case StoredEnergy(value=value, later=later):
                now = f"{self._common['explain_value']} {self._price(value)}"
                return [now] if later is None else [now, f"{self._span(later.span)} {self._price(later.value)}"]
            case Limit():
                return [self._limit(reason)]
            case Unused(energy=energy):
                return [f"{self._common['explain_unused']} {self._amount(energy, 'kWh')}"]
            case Shortage(energy=energy):
                return [f"{self._common['explain_shortage']} {self._amount(energy, 'kWh')}"]

    def _energy_flow(self, flow: EnergyFlow) -> list[str]:
        details: list[str] = []
        if flow.price is not None:
            details.append(f"{self._common['explain_price']} {self._prices(flow.price)}")
        if flow.value is not None:
            details.append(f"{self._common['explain_value']} {self._prices(flow.value)}")
        if flow.extra is not None:
            details.append(self._prices(flow.extra, signed=True))
        details.extend(
            f"{self._common['explain_limit']} {self._amount(limit.value, limit.unit)}" for limit in flow.limits
        )
        if flow.expected is not None:
            energy = self._amount(flow.expected.energy, "kWh")
            details.append(f"{self._span(flow.expected.span)} {self._common['explain_forecast']} {energy}")
        return details

    def _limit(self, limit: Limit) -> str:
        """Return a limit with its value: a charge level needs no name, a power limit shows which it is."""
        value = self._amount(limit.value, limit.unit)
        if limit.unit == "%":
            return f"{self._common['explain_limit']} {value}"
        label = self._common.get(f"limit_{limit.output}") or self._names.sensor_names.get(limit.output, limit.output)
        return f"{label} {value}"

    def _price(self, value: float) -> str:
        return f"{self._number(value, 3)} {self._explanation.unit}/kWh"

    def _prices(self, prices: PriceRange, *, signed: bool = False) -> str:
        lowest, highest = self._number(prices.lowest, 3), self._number(prices.highest, 3)
        if signed and not lowest.startswith("-"):
            lowest = f"+{lowest}"
            shown = lowest if lowest == f"+{highest}" else f"{lowest}~{highest}"
        elif signed and not highest.startswith("-"):
            shown = f"{lowest}~+{highest}"
        else:
            shown = lowest if lowest == highest else f"{lowest}~{highest}"
        return f"{shown} {self._explanation.unit}/kWh"

    def _number(self, value: float, precision: int) -> str:
        """Return a number with a fixed number of decimals, without a sign on zero."""
        return f"{round(value, precision) + 0.0:.{precision}f}".replace(".", self._format.decimal_sign)

    def _amount(self, value: float, unit: str | None) -> str:
        """Return a value in its unit, with the decimals the unit is shown with."""
        number = self._number(value, decimals(unit))
        if unit is None:
            return number
        return f"{number}{unit}" if unit == "%" else f"{number} {unit}"
