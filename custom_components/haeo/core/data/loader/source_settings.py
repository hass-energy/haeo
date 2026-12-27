"""Find how to read a sensor's lists from what they hold.

No format is known here. A list's times are the names whose values are
times, and its value is the name that agrees with the sensor's own state:
as the price now, or as the energy of the whole list. The input's form
starts with what is found, for the user to check.
"""

from collections.abc import Iterator, Mapping, Sequence
from datetime import tzinfo
import math
from typing import Final, NamedTuple, NotRequired, TypedDict

from custom_components.haeo.core.data.util.field_units import field_unit_spec, source_units
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.util import matches_unit_spec
from custom_components.haeo.core.state import NO_READING_STATES, EntityState
from custom_components.haeo.core.units import (
    UnitOfMeasurement,
    base_unit_conversion,
    convert_to_base_unit,
    currency_symbol,
    price_currency,
    price_units,
)

from .attribute_sources import ENERGY_PER_PERIOD_UNIT, SourceReadError, read_list
from .extractors.haeo import InterpolationMode
from .extractors.utils import parse_datetime_to_timestamp

_SECONDS_PER_HOUR: Final = 3600

# How far a rounded price may lie from the state, as a share of it, before agreeing says nothing
_PRICE_SHARE: Final = 0.05
# How far the energy of a list may lie from the state, as a share of it
_ENERGY_SHARE: Final = 0.01
# How many times closer to the state one name has to be than another that agrees as well
_CLEARLY_CLOSER: Final = 10
# How much further from the state a list that goes on longer may be than another, as a share of the state
_SAME_SHARE: Final = 0.001
# What calculating with fractions leaves
_NOTHING: Final = 1e-9


class SourceSettings(TypedDict):
    """How to read a sensor: the attribute, the names its items have for each box, and the other settings.

    A name or unit that cannot be told is left out. ``more`` has the
    attributes with the same names whose times do not overlap these.
    """

    attribute: str
    time: str
    end: NotRequired[str]
    value: NotRequired[str]
    unit: NotRequired[str]
    interpolation: NotRequired[str]
    more: list[str]


class _Listed(NamedTuple):
    """The items of one attribute in time order, with the names of their times and numbers."""

    attribute: str
    time: str
    end: str | None
    periods: list[tuple[float, float]]
    numbers: dict[str, list[float]]

    @property
    def lasts(self) -> float:
        """How long the list goes on."""
        return self.periods[-1][1] - self.periods[0][0]

    @property
    def step(self) -> float:
        """How long its shortest item lasts."""
        return min(end - start for start, end in self.periods)


class _Agreement(NamedTuple):
    """A name whose values agree with the state in a unit, and how far they lie from it, as a share of it."""

    name: str
    unit: str
    difference: float


def find_source_settings(
    state: EntityState, output_type: OutputType, time_zone: tzinfo, now: float
) -> SourceSettings | None:
    """Return how to read a sensor for an input, or None when it has no list with times.

    Of several lists the one closest to the state is taken, then the one that
    goes on the longest, and then the one with the shortest steps.
    """
    listed = sorted(_lists(state.attributes, time_zone), key=lambda items: (-items.lasts, items.step))
    if not listed:
        return None
    unit = sensor_unit(state, output_type)
    agreed = [(items, found) for items in listed if (found := _agreeing(items, state, output_type, unit, now))]
    closest = min((found.difference for _, found in agreed), default=0.0)
    chosen, agreement = next(
        ((items, found) for items, found in agreed if found.difference <= closest + _SAME_SHARE), (listed[0], None)
    )
    settings: SourceSettings = {
        "attribute": chosen.attribute,
        "time": chosen.time,
        "more": _following(chosen, listed, state.attributes),
    }
    if chosen.end is not None:
        settings["end"] = chosen.end
    if agreement is not None:
        settings["value"] = agreement.name
        unit = agreement.unit
    if unit is not None:
        settings["unit"] = unit
    if (interpolation := _interpolation(output_type, unit)) is not None:
        settings["interpolation"] = interpolation.value
    return settings


def _interpolation(output_type: OutputType, unit: str | None) -> InterpolationMode | None:
    """Return what values are between two times: a price or an energy holds, and a power changes gradually."""
    if output_type is OutputType.PRICE or unit == ENERGY_PER_PERIOD_UNIT:
        return InterpolationMode.PREVIOUS
    return None if unit is None else InterpolationMode.LINEAR


def sensor_unit(state: EntityState, output_type: OutputType) -> str | None:
    """Return a sensor's own unit when an input can use it, as the input's form offers it."""
    unit = state.attributes.get("unit_of_measurement")
    spec = field_unit_spec(output_type)
    if not isinstance(unit, str) or spec is None:
        return None
    conversion, base_unit, _ = base_unit_conversion(unit, None)
    if not matches_unit_spec(str(base_unit), spec):
        return None
    currency = price_currency(unit)
    # The form offers a currency by its symbol, where a sensor can have its code
    offered = [] if currency is None else price_units(currency_symbol(currency))
    return next((other for other in offered if base_unit_conversion(other, None)[0] == conversion), unit)


def can_be_source(state: EntityState, output_type: OutputType, time_zone: tzinfo) -> bool:
    """Return whether an input may read a sensor's lists.

    A sensor in another unit cannot be read, nor can one without a list that
    has times. With a fitting unit, a list whose items have several values can
    have a time that only a template reads, and a sensor that has no data now
    may have it later.
    """
    unit = state.attributes.get("unit_of_measurement")
    if unit is not None and sensor_unit(state, output_type) is None and not _tells_energy(unit, output_type):
        return False
    empty = state.state in NO_READING_STATES
    has_items = False
    for attribute in state.attributes:
        try:
            items = read_list(state.attributes, attribute)
        except SourceReadError:
            continue
        if not items:
            empty = True
        elif any(_times([value], time_zone) for value in _values(items[0])):
            return True
        elif _values(items[0]) and not isinstance(state.attributes[attribute], Mapping):
            has_items = True
    return unit is not None and (empty or has_items)


def _values(item: object) -> list[object]:
    """Return the values of an item that has several, by name or in order."""
    match item:
        case Mapping():
            return list(item.values())
        case Sequence() if not isinstance(item, str):
            return list(item)
        case _:
            return []


def _tells_energy(unit: object, output_type: OutputType) -> bool:
    """Return whether a sensor's state is the energy of the powers an input reads."""
    return (
        isinstance(unit, str)
        and field_unit_spec(output_type) == field_unit_spec(OutputType.POWER)
        and base_unit_conversion(unit, None)[1] == UnitOfMeasurement.KILO_WATT_HOUR
    )


def _lists(state_attributes: Mapping[str, object], time_zone: tzinfo) -> Iterator[_Listed]:
    """Return the attributes that hold more than one item with a time."""
    for attribute in state_attributes:
        try:
            items = read_list(state_attributes, attribute)
        except SourceReadError:
            continue
        named = [item for item in items if isinstance(item, Mapping)]
        if len(named) == len(items) > 1 and (found := _read_list(attribute, named, time_zone)) is not None:
            yield found


def _read_list(attribute: str, items: Sequence[Mapping[str, object]], time_zone: tzinfo) -> _Listed | None:
    """Return a list's items in time order, or None when no name tells their times apart.

    The time is the earliest of an item's times. The next one is its end when
    every item ends before the following one starts.
    """
    times = {name: moments for name in items[0] if (moments := _times([item.get(name) for item in items], time_zone))}
    most = max((len(set(moments)) for moments in times.values()), default=0)
    if most < 2:  # noqa: PLR2004 (one time for every item does not tell them apart)
        return None
    # A name such as when the list was made is the same for many items
    names = sorted((name for name, moments in times.items() if len(set(moments)) == most), key=lambda n: times[n][0])
    time = names[0]
    order = sorted(range(len(items)), key=lambda index: times[time][index])
    starts = [times[time][index] for index in order]
    end = next((name for name in names if _are_ends([times[name][index] for index in order], starts)), None)
    ends = [times[end][index] for index in order] if end else [*starts[1:], 2 * starts[-1] - starts[-2]]
    numbers = {name: values for name in items[0] if (values := _numbers([items[index].get(name) for index in order]))}
    return _Listed(attribute, time, end, list(zip(starts, ends, strict=True)), numbers)


def _times(values: Sequence[object], time_zone: tzinfo) -> list[float]:
    """Return values as times, or nothing when one of them is not a time."""
    try:
        return [float(parse_datetime_to_timestamp(value, time_zone)) for value in values]
    except (ValueError, OverflowError):
        return []


def _numbers(values: Sequence[object]) -> list[float]:
    """Return values as numbers, or nothing when one of them is not a number."""
    numbers = [
        float(value)
        for value in values
        if isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)
    ]
    return numbers if len(numbers) == len(values) else []


def _are_ends(times: Sequence[float], starts: Sequence[float]) -> bool:
    """Return whether times lie after their item starts and no later than the next one does."""
    return all(start < time for start, time in zip(starts, times, strict=True)) and all(
        time <= following for time, following in zip(times, starts[1:], strict=False)
    )


def _following(chosen: _Listed, listed: Sequence[_Listed], state_attributes: Mapping[str, object]) -> list[str]:
    """Return the other attributes with the same names whose times come before or after, in the sensor's order."""
    start, end = chosen.periods[0][0], chosen.periods[-1][1]
    following = {
        items.attribute
        for items in listed
        if (items.time, items.end, items.numbers.keys()) == (chosen.time, chosen.end, chosen.numbers.keys())
        and (items.periods[0][0] >= end or items.periods[-1][1] <= start)
    }
    return [attribute for attribute in state_attributes if attribute in following]


def _agreeing(
    items: _Listed, state: EntityState, output_type: OutputType, unit: str | None, now: float
) -> _Agreement | None:
    """Return the one name whose values agree with the state, or None when none does or several do."""
    try:
        target = float(state.state)
    except ValueError:
        return None
    if target == 0:
        # Zero is the same in every unit, with or without tax
        return None
    if output_type is OutputType.PRICE:
        found = _agreeing_prices(items, target, _precision(state.state), unit, now)
    else:
        found = _agreeing_energies(items, target, state)
    if not found:
        return None
    closest = min(found, key=lambda agreement: agreement.difference)
    as_close = [
        agreement for agreement in found if agreement.difference <= closest.difference * _CLEARLY_CLOSER + _NOTHING
    ]
    return closest if len({tuple(items.numbers[agreement.name]) for agreement in as_close}) == 1 else None


def _precision(number: str) -> float:
    """Return the size of a written number's last decimal."""
    return 10.0 ** -len(number.partition(".")[2])


def _agreeing_prices(items: _Listed, target: float, precision: float, unit: str | None, now: float) -> list[_Agreement]:
    """Return the names that have the state as their price now, or as their first price when they start later."""
    current = 0 if now < items.periods[0][0] else None
    for index, (start, end) in enumerate(items.periods):
        if start <= now < end:
            current = index
    if current is None or unit is None:
        return []
    # A coarse state, such as 0.1, is only sure to be a price that is the same
    margin = precision / 2 if precision / 2 <= _PRICE_SHARE * abs(target) else 0.0
    differences = {name: abs(values[current] - target) for name, values in items.numbers.items()}
    return [
        _Agreement(name, unit, difference / abs(target))
        for name, difference in differences.items()
        if difference <= margin + _NOTHING
    ]


def _agreeing_energies(items: _Listed, target: float, state: EntityState) -> list[_Agreement]:
    """Return the names whose values are the state's energy over the whole list, with the unit in which they are."""
    unit = state.attributes.get("unit_of_measurement")
    total, base_unit, _ = convert_to_base_unit(target, unit if isinstance(unit, str) else None, None)
    if base_unit != UnitOfMeasurement.KILO_WATT_HOUR or total <= 0:
        return []
    hours = [(end - start) / _SECONDS_PER_HOUR for start, end in items.periods]
    found: list[_Agreement] = []
    for name, values in items.numbers.items():
        powers = sum(value * hour for value, hour in zip(values, hours, strict=True))
        energies = {ENERGY_PER_PERIOD_UNIT: sum(values)} | {
            power: base_unit_conversion(power, None)[0].apply(powers) for power in source_units(OutputType.POWER)
        }
        found.extend(
            _Agreement(name, energy_unit, abs(energy - total) / total)
            for energy_unit, energy in energies.items()
            if abs(energy - total) <= _ENERGY_SHARE * total
        )
    return found


__all__ = ["SourceSettings", "can_be_source", "find_source_settings", "sensor_unit"]
