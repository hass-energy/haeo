"""Make one series from the attributes of an input's sensors, as the input says to read them.

An input can say for each of its sensors which attributes hold a series,
and give Home Assistant templates for the time, end, and value of their
items. The integration renders the templates and injects what they give into
the sensor's state as a reading, the same way calendar events are injected
into a calendar's state. Only the reading is kept of the state, so captured
states hold nothing else of the sensor and diagnostics replay without
rendering a template.

The readings then become one series: the source used as the base, with the
rule of each other source applied in the order the input lists them.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import tzinfo
from itertools import pairwise
import math
from typing import Final, NotRequired, TypedDict, TypeGuard

import numpy as np

from custom_components.haeo.core.annotated_state import AnnotatedState
from custom_components.haeo.core.data.util import ForecastSeries
from custom_components.haeo.core.data.util.field_units import check_source_unit
from custom_components.haeo.core.data.util.input_values import InputError
from custom_components.haeo.core.data.util.series_segments import (
    RULES,
    Segment,
    Segments,
    published_until,
    segment_points,
)
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.entity_value import USE_BASE, EntityValue, SourceAttributes
from custom_components.haeo.core.state import NO_READING_STATES, EntityState, StateMachine
from custom_components.haeo.core.units import UnitConversion, UnitOfMeasurement, base_unit_conversion

from .extractors.haeo import InterpolationMode
from .extractors.utils import parse_datetime_to_timestamp, separate_duplicate_timestamps

# State attribute carrying what inputs read from a sensor's attributes, injected by the integration
READINGS_ATTRIBUTE: Final = "haeo_attribute_readings"

# The unit of values that are the energy of each item's period, which reads as the period's mean power
ENERGY_PER_PERIOD_UNIT: Final = "kWh per period"

_SECONDS_PER_HOUR: Final = 3600

type SeriesItem = Sequence[float | None]
"""An item's start, end, and value: POSIX seconds, with no end when the input gives none, and a number.

When the input says which values are published, whether this one is comes last.
"""


class SourceError(TypedDict):
    """Why a sensor's attributes cannot be read, as the translation that says so."""

    key: str
    placeholders: dict[str, str]


class AttributeReading(TypedDict):
    """What an input read from a sensor's attributes: the items, or the error that kept them from being read."""

    attributes: SourceAttributes
    items: Sequence[SeriesItem]
    error: NotRequired[SourceError]


class SourceReadError(ValueError):
    """A sensor's attributes cannot be read as the input says."""

    def __init__(self, *, key: str, **placeholders: str) -> None:
        """Record the translation key and placeholders that describe the error."""
        super().__init__(key, placeholders)
        self.error: SourceError = {"key": key, "placeholders": placeholders}


type ReadItem = tuple[float, float | None, float] | tuple[float, float | None, float, bool]
"""What an input reads from an item: a :data:`SeriesItem` whose start and value are known."""

type Render = Callable[[str, object], str]
"""Render a template for one item. Raises :class:`SourceReadError` when the template fails."""


def read_attributes(
    state_attributes: Mapping[str, object], source: SourceAttributes, render: Render, time_zone: tzinfo
) -> AttributeReading:
    """Read a sensor's attributes as an input says to, keeping of each item only what the input asks for.

    Items are in time order. Times without a time zone are read in
    ``time_zone``.
    """
    attributes = source_attributes(source)
    try:
        items = [read for _, read in read_items(state_attributes, attributes, render, time_zone)]
        if "end" not in attributes and len({item[0] for item in items}) == 1:
            raise SourceReadError(key="source_single_time")
    except SourceReadError as err:
        return {"attributes": attributes, "items": [], "error": err.error}
    return {"attributes": attributes, "items": items}


def read_items(
    state_attributes: Mapping[str, object], source: SourceAttributes, render: Render, time_zone: tzinfo
) -> list[tuple[object, ReadItem]]:
    """Return a sensor's items in time order, each with what an input reads from it.

    Raises:
        SourceReadError: If there are no items, or one cannot be read.

    """
    items = [
        (item, _read_item(item, number, source, render, time_zone))
        for number, item in enumerate(_items(state_attributes, source["attribute"]), start=1)
    ]
    return sorted(items, key=lambda item: item[1][0])


def source_attributes(source: SourceAttributes) -> SourceAttributes:
    """Return a copy of how a sensor is read, in the form it is captured in.

    Home Assistant freezes the lists in a config entry into tuples, which
    captured states do not keep, so both are compared in this one form.
    """
    copy: SourceAttributes = {
        "attribute": list(source["attribute"]),
        "time": source["time"],
        "value": source["value"],
        "unit": source["unit"],
        "interpolation": source["interpolation"],
        "use_as": source["use_as"],
    }
    if end := source.get("end"):
        copy["end"] = end
    if published := source.get("published"):
        copy["published"] = published
    return copy


def _items(state_attributes: Mapping[str, object], names: Sequence[str]) -> list[object]:
    """Return the items of a sensor's attributes as one list."""
    items = [item for name in names for item in read_list(state_attributes, name)]
    if not items:
        raise SourceReadError(key="source_empty", attribute=", ".join(names))
    return items


def read_list(state_attributes: Mapping[str, object], name: str) -> list[object]:
    """Return the items of one of a sensor's attributes.

    A table of values by time gives an item with a ``time`` and a ``value``
    for each. An attribute without a value has no items, as a list for
    tomorrow can be until its data arrives.

    Raises:
        SourceReadError: If the attribute is not a list or table.

    """
    match state_attributes.get(name):
        case None:
            return []
        case Mapping() as table:
            return [{"time": time, "value": value} for time, value in table.items()]
        case Sequence() as listed if not isinstance(listed, str):
            return list(listed)
        case _:
            raise SourceReadError(key="source_not_a_list", attribute=name)


def _read_item(item: object, number: int, source: SourceAttributes, render: Render, time_zone: tzinfo) -> ReadItem:
    """Return the time, end, and value the templates give for one item, and whether it is published when they say so.

    Only a template that gives ``True`` makes a value published.
    """

    def rendered(template: str) -> str:
        try:
            return render(template, item).strip()
        except SourceReadError as err:
            raise SourceReadError(
                key=err.error["key"], **err.error["placeholders"], template=template, item=str(number)
            ) from err

    def time(template: str) -> float:
        result = rendered(template)
        try:
            return float(parse_datetime_to_timestamp(result, time_zone))
        except (ValueError, OverflowError) as err:
            raise SourceReadError(key="source_not_a_time", template=template, item=str(number), result=result) from err

    start = time(source["time"])
    end = time(source["end"]) if "end" in source else None
    if end is not None and end <= start:
        raise SourceReadError(key="source_end_before_time", item=str(number))
    result = rendered(source["value"])
    try:
        value = float(result)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise SourceReadError(key="source_not_a_number", template=source["value"], item=str(number), result=result)
    if "published" not in source:
        return start, end, value
    return start, end, value, rendered(source["published"]) == str(True)


class _KeptState:
    """A sensor's state of which only an input's reading of its attributes is kept."""

    def __init__(self, base: EntityState, source: SourceAttributes, readings: Sequence[AttributeReading]) -> None:
        self._entity_id = base.entity_id
        self._state = base.state
        self._attributes = {"unit_of_measurement": source["unit"], READINGS_ATTRIBUTE: readings}
        self._serialized = {**base.as_dict(), "attributes": self._attributes}

    @property
    def entity_id(self) -> str:
        """Entity identifier."""
        return self._entity_id

    @property
    def state(self) -> str:
        """Raw state string."""
        return self._state

    @property
    def attributes(self) -> Mapping[str, object]:
        """The reading, with its unit."""
        return self._attributes

    def as_dict(self) -> Mapping[str, object]:
        """Return the serialized state."""
        return self._serialized


def _is_reading(value: object) -> TypeGuard[AttributeReading]:
    return isinstance(value, Mapping) and "attributes" in value and "items" in value


def _readings(state: EntityState) -> list[AttributeReading]:
    """Return the readings a state carries."""
    readings = state.attributes.get(READINGS_ATTRIBUTE)
    if not isinstance(readings, Sequence):
        return []
    return [reading for reading in readings if _is_reading(reading)]


def find_reading(state: EntityState, source: SourceAttributes) -> AttributeReading | None:
    """Return what a state carries of being read as an input says to, or None when it was not."""
    attributes = source_attributes(source)
    return next((reading for reading in _readings(state) if reading["attributes"] == attributes), None)


def input_readings(states: StateMachine, value: EntityValue) -> dict[str, AttributeReading]:
    """Return what the states carry of being read as an input says to, without the sensors that were not read."""
    return {
        entity_id: reading
        for entity_id, source in value.get("attributes", {}).items()
        if (state := states.get(entity_id)) is not None and (reading := find_reading(state, source)) is not None
    }


def keep_reading(state: EntityState, source: SourceAttributes) -> EntityState:
    """Return a state with none of its attributes kept but the input's reading of them, if it carries one."""
    reading = find_reading(state, source)
    return _KeptState(state, source, [] if reading is None else [reading])


def has_reading(state: EntityState) -> bool:
    """Return whether a state has a value of its own, or carries a reading of its attributes."""
    return state.state not in NO_READING_STATES or bool(_readings(state))


def has_error(state: EntityState) -> bool:
    """Return whether a state carries a reading of its attributes that failed."""
    return any("error" in reading for reading in _readings(state))


def merge_captured_states(captured: Iterable[Mapping[str, EntityState]]) -> dict[str, EntityState]:
    """Return the states several inputs captured as one state for each entity.

    Inputs can read one sensor's attributes in different ways, so its state
    carries every reading. It keeps the rest of the sensor only when an input
    reads the sensor itself.
    """
    states: dict[str, EntityState] = {}
    readings: dict[str, list[AttributeReading]] = {}
    for inputs in captured:
        for entity_id, state in inputs.items():
            found = _readings(state)
            if READINGS_ATTRIBUTE not in state.attributes or entity_id not in states:
                states[entity_id] = state
            known = readings.setdefault(entity_id, [])
            known.extend(reading for reading in found if reading not in known)
    return {
        entity_id: AnnotatedState(state, {READINGS_ATTRIBUTE: readings[entity_id]})
        if readings[entity_id] != _readings(state)
        else state
        for entity_id, state in states.items()
    }


def load_attribute_sources(sm: StateMachine, value: EntityValue, *, output_type: OutputType) -> ForecastSeries | None:
    """Return the one series an input makes from its sensors' attributes, in base units.

    Returns None when a sensor is missing or was not read.

    Raises:
        InputError: If a sensor's attributes cannot be read as the input
            says, or its unit does not convert to the input's unit.

    """
    segments = _load_segments(sm, value, output_type)
    if segments is None:
        return None
    points = np.asarray(segment_points(segments), dtype=np.float64)
    return separate_duplicate_timestamps(points[:, 0], points[:, 1])


def tells_published(value: EntityValue) -> bool:
    """Return whether an input says of any of its sources which values are published."""
    return any("published" in source for source in value.get("attributes", {}).values())


def load_published_until(sm: StateMachine, value: EntityValue, *, output_type: OutputType, now: float) -> float | None:
    """Return until when the series an input makes is published from now on, or None when its value now is not.

    Raises:
        InputError: As :func:`load_attribute_sources` does.

    """
    segments = _load_segments(sm, value, output_type)
    return None if segments is None else published_until(segments, now)


def _load_segments(sm: StateMachine, value: EntityValue, output_type: OutputType) -> Segments | None:
    """Return the one series an input makes, or None when a sensor is missing or was not read."""
    sources: dict[str, Segments] = {}
    for entity_id, source in input_sources(value).items():
        state = sm.get(entity_id)
        reading = None if state is None else find_reading(state, source)
        if reading is None:
            return None
        if (error := reading.get("error")) is not None:
            raise InputError(
                translation_key=error["key"],
                translation_placeholders={**error["placeholders"], "source": entity_id},
            )
        sources[entity_id] = source_segments(reading, output_type)
    return combine_sources(value, sources)


def input_sources(value: EntityValue) -> dict[str, SourceAttributes]:
    """Return how each of an input's sensors is read, the base first and the others in the order listed."""
    attributes = value.get("attributes", {})
    return {
        entity_id: attributes[entity_id]
        for entity_id in sorted(value["value"], key=lambda entity_id: attributes[entity_id]["use_as"] != USE_BASE)
    }


def combine_sources(value: EntityValue, sources: Mapping[str, Segments]) -> Segments:
    """Return the one series of an input's sources: the base, with each other source's rule applied to it in order."""
    (base, _), *others = input_sources(value).items()
    combined = sources[base]
    for entity_id, source in others:
        combined = RULES[source["use_as"]](combined, sources[entity_id])
    return combined


def source_segments(reading: AttributeReading, output_type: OutputType) -> Segments:
    """Return a reading's series, in base units.

    Raises:
        InputError: If its unit does not convert to the input's unit.

    """
    source = reading["attributes"]
    mode = InterpolationMode(source["interpolation"])
    items = _typed_items(reading)
    if source["unit"] == ENERGY_PER_PERIOD_UNIT:
        items = _mean_powers(items)
        conversion, base_unit = UnitConversion(), UnitOfMeasurement.KILO_WATT
    else:
        conversion, base_unit, _ = base_unit_conversion(source["unit"], None)
    check_source_unit(source["unit"], None if base_unit is None else str(base_unit), output_type)
    return [
        Segment(start, end, conversion.apply(start_value), conversion.apply(end_value), published)
        for start, end, start_value, end_value, published in _interpolate(items, mode)
        if start < end
    ]


def item_periods(reading: AttributeReading) -> list[tuple[float, float]]:
    """Return from when to when each of a reading's items lasts, leaving out those that last no time."""
    items = _typed_items(reading)
    return [(start, until) for (start, *_), until in zip(items, held_until(items), strict=True) if until > start]


type _Item = tuple[float, float | None, float, bool]


def _typed_items(reading: AttributeReading) -> list[_Item]:
    """Return a reading's items, whose start and value are always given, each with whether it is published."""
    return [
        (start, end, value, all(published))
        for start, end, value, *published in reading["items"]
        if start is not None and value is not None
    ]


def held_until(items: Sequence[_Item]) -> list[float]:
    """Return when each item's value stops counting.

    That is its end, or the next item's time when that is earlier or the item
    has no end. The last item without an end counts for as long as the step
    before it.
    """
    starts = [start for start, *_ in items]
    following = [*starts[1:], math.inf]
    distinct = sorted(set(starts))
    last = 2 * distinct[-1] - distinct[-2] if len(distinct) > 1 else distinct[-1]
    return [
        min(last if end is None else end, next_start) for (_, end, *_), next_start in zip(items, following, strict=True)
    ]


def _mean_powers(items: Sequence[_Item]) -> list[_Item]:
    """Return items whose value is the energy of their period with its mean power instead.

    An item that counts for no time, as the first of two at one time does, has no period.
    """
    return [
        (start, end, value * _SECONDS_PER_HOUR / (until - start), published)
        for (start, end, value, published), until in zip(items, held_until(items), strict=True)
        if until > start
    ]


def _interpolate(items: Sequence[_Item], mode: InterpolationMode) -> list[Segment]:
    """Return the segments between the items for an interpolation mode, some of which may take no time.

    Items at a single time have nothing to interpolate to, so the last holds until its end.
    A segment is published when every item it takes its value from is.
    """
    if items[0][0] == items[-1][0] or mode is InterpolationMode.PREVIOUS:
        return [
            Segment(start, until, value, value, published)
            for (start, _, value, published), until in zip(items, held_until(items), strict=True)
        ]
    pairs = [
        ((start, value, published), (end, end_value, end_published))
        for (start, _, value, published), (end, _, end_value, end_published) in pairwise(items)
    ]
    match mode:
        case InterpolationMode.LINEAR:
            return [
                Segment(start, end, value, end_value, published and end_published)
                for (start, value, published), (end, end_value, end_published) in pairs
            ]
        case InterpolationMode.NEXT:
            return [
                Segment(start, end, end_value, end_value, end_published)
                for (start, *_), (end, end_value, end_published) in pairs
            ]
        case InterpolationMode.NEAREST:
            return [
                segment
                for (start, value, published), (end, end_value, end_published) in pairs
                for segment in (
                    Segment(start, (start + end) / 2, value, value, published),
                    Segment((start + end) / 2, end, end_value, end_value, end_published),
                )
            ]


__all__ = [
    "ENERGY_PER_PERIOD_UNIT",
    "READINGS_ATTRIBUTE",
    "AttributeReading",
    "ReadItem",
    "Render",
    "SourceError",
    "SourceReadError",
    "combine_sources",
    "find_reading",
    "has_error",
    "has_reading",
    "held_until",
    "input_readings",
    "input_sources",
    "item_periods",
    "keep_reading",
    "load_attribute_sources",
    "load_published_until",
    "merge_captured_states",
    "read_attributes",
    "read_items",
    "read_list",
    "source_attributes",
    "source_segments",
    "tells_published",
]
