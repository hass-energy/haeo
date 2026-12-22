"""Compare the inputs a plan was made with to those of the plan that revises it."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import pairwise

import numpy as np
from numpy.typing import NDArray

from custom_components.haeo.core.data.loader.config_loader import is_percent_field
from custom_components.haeo.core.data.util.field_units import field_unit_label
from custom_components.haeo.core.model import OutputData, OutputType
from custom_components.haeo.core.model.const import ON_OFF_OUTPUT_TYPES
from custom_components.haeo.core.schema.elements import ELEMENT_CONFIG_SCHEMAS, ElementConfigData
from custom_components.haeo.core.schema.field_hints import (
    FieldHint,
    extract_field_hints,
    extract_list_field_hints,
    field_inputs,
)
from custom_components.haeo.core.units import localize_currency

from .types import Difference, PlanExplanation, TimeSpan, decimals

# The input field that holds what an element is expected to produce or consume
_FORECAST_FIELD = "forecast"
# Amounts a single value gives at the start of the plan, such as a charge level or a meter reading.
# They change as the plan runs, so an earlier plan's value says nothing about now.
_AMOUNT_TYPES = frozenset({OutputType.STATE_OF_CHARGE, OutputType.ENERGY, OutputType.DISTANCE})


@dataclass(frozen=True, slots=True)
class _Input:
    """One input's values: one, or one per period or boundary, in its unit."""

    values: NDArray[np.float64] | float | bool
    boundaries: bool
    on_off: bool
    unit: str | None


type _Key = tuple[str, str, str | None]


@dataclass(frozen=True, slots=True)
class PlanInputs:
    """The inputs and charge levels a plan was made with, and the range its explanation covered.

    ``inputs`` is keyed by element, input translation key and list item name.
    Elements shown as one in the plan add their forecasts together under the
    group's name. ``levels`` holds each element's charge level in percent at
    every boundary of ``times``.
    """

    start: datetime
    end: datetime
    times: tuple[float, ...]
    inputs: Mapping[_Key, _Input]
    levels: Mapping[str, NDArray[np.float64]]


def plan_inputs[DeviceName: str, OutputName: str](
    explanation: PlanExplanation,
    element_outputs: Mapping[str, Mapping[DeviceName, Mapping[OutputName, OutputData]]],
    participants: Mapping[str, ElementConfigData],
    times: Sequence[float],
) -> PlanInputs:
    """Return what a plan was made with, to compare it with the plan that revises it.

    Calendar amounts placed at a boundary and amounts at the start of the plan are
    left out: where they fall depends on when the plan was made.
    """
    named = {element: group.name for group in explanation.groups for element in group.elements}
    inputs: dict[_Key, _Input] = {}
    for element, config in participants.items():
        element_type = config["element_type"]
        for field, hint, value, item in _config_inputs(config):
            if value is None or (hint.calendar is not None and hint.boundaries):
                continue
            if not hint.time_series and hint.output_type in _AMOUNT_TYPES:
                continue
            values = _values(value, hint)
            grouped = field == _FORECAST_FIELD and element in named
            key = (named[element] if grouped else element, f"{element_type}_{field}", item)
            if grouped and key in inputs:
                values = np.add(inputs[key].values, values)
            inputs[key] = _Input(
                values,
                hint.boundaries,
                hint.output_type in ON_OFF_OUTPUT_TYPES,
                localize_currency(field_unit_label(hint.output_type), explanation.unit),
            )
    levels = {
        element: np.asarray(data.values, dtype=float) * 100.0
        for element, devices in element_outputs.items()
        for data in (next(_levels(devices), None),)
        if data is not None
    }
    return PlanInputs(explanation.start, explanation.end, tuple(times), inputs, levels)


def _config_inputs(config: ElementConfigData) -> Iterator[tuple[str, FieldHint, object, str | None]]:
    """Return each input of a loaded config with its hint, value, and the name of the list item it belongs to."""
    schema = ELEMENT_CONFIG_SCHEMAS[config["element_type"]]
    for section, fields in extract_field_hints(schema).items():
        values = config.get(section)
        if not isinstance(values, Mapping):
            continue
        for field_name, field_hint in fields.items():
            for name, hint in field_inputs(field_name, field_hint):
                yield name, hint, values.get(name), None
    for list_key, list_hints in extract_list_field_hints(schema).items():
        items = config.get(list_key)
        if not isinstance(items, list | tuple):
            continue
        for item in items:
            if isinstance(item, Mapping):
                for name, hint in list_hints.item_fields(item).items():
                    yield name, hint, item.get(name), str(item.get("name"))


def _values(value: object, hint: FieldHint) -> NDArray[np.float64] | float | bool:
    """Return an input's value as a plan compares it: a copy, in percent for a percentage."""
    if isinstance(value, bool | np.bool_):
        return bool(value)
    scale = 100.0 if is_percent_field(hint) else 1.0
    array = np.array(value, dtype=float) * scale
    return array if array.ndim else float(array)


def _levels[DeviceName: str, OutputName: str](
    devices: Mapping[DeviceName, Mapping[OutputName, OutputData]],
) -> Iterator[OutputData]:
    for device in devices.values():
        for data in device.values():
            if data.type == OutputType.STATE_OF_CHARGE and data.direction is None:
                yield data


def revision(planned: PlanInputs, current: PlanInputs) -> tuple[Difference, ...] | None:
    """Return what differs from a plan, when the current plan revises it before the end of its range.

    The current plan starts now. An input is compared now, and only when no input
    differs now, at the time it differs most until either plan's horizon ends.
    Values compare as they are shown, so a difference the text would not show is
    none. Returns None when the current plan starts at or after the end of the
    planned range.
    """
    if current.start >= planned.end:
        return None
    now = [
        difference
        for key, value in current.inputs.items()
        if key in planned.inputs and (difference := _now(key, planned.inputs[key], value, planned.times, current.times))
    ]
    now.extend(
        Difference(element, None, round(float(levels[0])), planned_level, "%")
        for element, levels in current.levels.items()
        if element in planned.levels
        and (planned_level := round(float(np.interp(current.times[0], planned.times, planned.levels[element]))))
        != round(float(levels[0]))
    )
    return tuple(
        now
        or (
            difference
            for key, value in current.inputs.items()
            if key in planned.inputs
            and (difference := _later(key, planned.inputs[key], value, planned.times, current.times))
        )
    )


def _shown(value: float | bool, item: _Input) -> float | bool:  # noqa: FBT001  # an input is a number or on and off
    """Return a value as the text shows it: on or off, or rounded to the decimals of its unit."""
    if isinstance(value, bool):
        return value
    if item.on_off:
        return value > 0.5  # noqa: PLR2004  # an on/off series is 0 or 1
    return round(value, decimals(item.unit))


def _now(
    key: _Key, planned: _Input, current: _Input, planned_times: Sequence[float], times: Sequence[float]
) -> Difference | None:
    """Return the difference of an input now: in the current plan's first period or at its first boundary."""
    element, name, item = key
    was, value = planned.values, current.values
    if isinstance(value, np.ndarray) and isinstance(was, np.ndarray):
        if planned.boundaries:
            then = float(np.interp(times[0], planned_times, was))
        elif times[1] <= planned_times[-1]:
            then = _mean(planned_times, was, times[0], times[1])
        else:
            return None
        now_value, then_value = _shown(float(value[0]), current), _shown(then, current)
    elif isinstance(value, np.ndarray) or isinstance(was, np.ndarray):
        return None
    else:
        now_value, then_value = _shown(value, current), _shown(was, current)
    if now_value == then_value:
        return None
    shown_name = None if name.endswith(f"_{_FORECAST_FIELD}") else name
    return Difference(element, shown_name, now_value, then_value, current.unit, item=item)


def _later(
    key: _Key, planned: _Input, current: _Input, planned_times: Sequence[float], times: Sequence[float]
) -> Difference | None:
    """Return where an input differs most later: at a boundary or over a span both plans have."""
    was, value = planned.values, current.values
    if not isinstance(value, np.ndarray) or not isinstance(was, np.ndarray):
        return None
    shared = sorted(set(planned_times) & set(times))
    if planned.boundaries:
        pairs = [(at, at, float(value[times.index(at)]), float(was[planned_times.index(at)])) for at in shared]
    else:
        pairs = [
            (start, stop, _mean(times, value, start, stop), _mean(planned_times, was, start, stop))
            for start, stop in pairwise(shared)
        ]
    differing = [
        (abs(new - old), start, stop, new_value, old_value)
        for start, stop, new, old in pairs
        if (new_value := _shown(new, current)) != (old_value := _shown(old, current))
    ]
    if not differing:
        return None
    _, start, stop, new_value, old_value = max(differing, key=lambda found: (found[0], -found[1]))
    element, name, item = key
    span = TimeSpan(datetime.fromtimestamp(start, tz=UTC), datetime.fromtimestamp(stop, tz=UTC))
    return Difference(element, name, new_value, old_value, current.unit, span, item)


def _mean(times: Sequence[float], values: NDArray[np.float64], start: float, stop: float) -> float:
    """Return the time-weighted mean from start to stop of values that hold over each period."""
    boundaries = np.asarray(times, dtype=float)
    total = np.concatenate(([0.0], np.cumsum(values * np.diff(boundaries))))
    return float((np.interp(stop, boundaries, total) - np.interp(start, boundaries, total)) / (stop - start))
