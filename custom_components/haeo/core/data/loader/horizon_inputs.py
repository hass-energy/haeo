"""Read where an input's forecast ends, for a planning horizon that follows it."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

import numpy as np

from custom_components.haeo.core.data.util import ForecastSeries
from custom_components.haeo.core.data.util.forecast_combiner import join_forecasts, split_sensor_payloads
from custom_components.haeo.core.data.util.input_values import InputError
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema import SchemaValue, is_constant_value, is_entity_value
from custom_components.haeo.core.state import StateMachine

from .attribute_sources import load_attribute_sources
from .extractors import calendar_events
from .sensor_loader import load_sensors

_SAMPLE_SECONDS: Final = 3600
_MAX_SAMPLES: Final = 400


class InputEnd(StrEnum):
    """Whether an input has an end a planning horizon can follow, and why not."""

    ENDS = "ends"
    FIXED = "fixed"
    CURRENT = "current"
    CALENDAR = "calendar"
    EMPTY = "empty"
    UNAVAILABLE = "unavailable"

    @property
    def is_endless(self) -> bool:
        """Return whether the input has no end as it is configured, rather than no data for now."""
        return self not in (InputEnd.ENDS, InputEnd.UNAVAILABLE)


@dataclass(frozen=True, slots=True)
class HorizonInputReading:
    """Where an input's forecast ends."""

    kind: InputEnd
    forecasts: tuple[ForecastSeries, ...] = ()
    """The forecasts that add up to the input, in base units."""

    @property
    def end(self) -> float | None:
        """Return when the first of the forecasts that add up ends, from which the input is no longer complete."""
        return min((forecast[-1][0] for forecast in self.forecasts), default=None)

    def sample(self, start: float, end: float) -> list[float]:
        """Return the input's values evenly spaced from start to end, for a graph of its shape.

        They are about an hour apart, or further to keep a long forecast to a
        few hundred values, and to four significant figures.
        """
        count = round((end - start) / _SAMPLE_SECONDS) + 1
        times = np.linspace(start, end, min(max(2, count), _MAX_SAMPLES))
        total = np.zeros(len(times))
        for forecast in self.forecasts:
            points = np.asarray(forecast, dtype=np.float64)
            points = points[np.isfinite(points).all(axis=1)]
            if len(points):
                total += np.interp(times, points[:, 0], points[:, 1])
        return [float(f"{value:.4g}") for value in total]


def read_horizon_input(
    sm: StateMachine, value: SchemaValue | None, output_type: OutputType, now: float
) -> HorizonInputReading:
    """Return where the forecast of an input's configured value ends.

    A forecast that has already ended gives no end to follow, the same as a sensor without data.
    """
    if is_constant_value(value):
        return HorizonInputReading(InputEnd.FIXED)
    if not is_entity_value(value):
        return HorizonInputReading(InputEnd.EMPTY)
    if any(entity_id.partition(".")[0] == calendar_events.DOMAIN for entity_id in value["value"]):
        return HorizonInputReading(InputEnd.CALENDAR)
    try:
        if value.get("attributes"):
            series = load_attribute_sources(sm, value, output_type=output_type)
            forecasts = None if series is None else [series]
        else:
            payloads = load_sensors(sm, value["value"], output_type=output_type)
            forecasts = None if payloads is None else split_sensor_payloads(payloads)[1]
    except InputError:
        forecasts = None
    if forecasts is None:
        return HorizonInputReading(InputEnd.UNAVAILABLE)
    if not forecasts:
        return HorizonInputReading(InputEnd.CURRENT)
    reading = HorizonInputReading(InputEnd.ENDS, tuple(join_forecasts(forecasts)))
    if reading.end is None or reading.end <= now:
        return HorizonInputReading(InputEnd.UNAVAILABLE)
    return reading


__all__ = ["HorizonInputReading", "InputEnd", "read_horizon_input"]
