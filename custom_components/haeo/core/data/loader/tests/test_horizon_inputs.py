"""Tests for reading where an input's forecast ends."""

from datetime import UTC, datetime, timedelta

import pytest

from conftest import FakeEntityState, FakeStateMachine
from custom_components.haeo.core.data.loader.horizon_inputs import HorizonInputReading, InputEnd, read_horizon_input
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema import SchemaValue, as_constant_value, as_entity_value, as_none_value

START = datetime(2026, 12, 23, tzinfo=UTC)
NOW = START.timestamp()
HOUR = 3600


def _forecast(entity_id: str, first: int, last: int, unit: str = "kW") -> FakeEntityState:
    """Return a sensor with an hourly forecast between two hours after now."""
    points = [{"time": (START + timedelta(hours=hour)).isoformat(), "value": 1.0} for hour in range(first, last + 1)]
    return FakeEntityState(entity_id, "1", {"forecast": points, "unit_of_measurement": unit})


@pytest.mark.parametrize(
    ("value", "states", "kind", "end_hour"),
    [
        pytest.param(as_constant_value(0.3), [], InputEnd.FIXED, None, id="fixed"),
        pytest.param(as_none_value(), [], InputEnd.EMPTY, None, id="no_value"),
        pytest.param(None, [], InputEnd.EMPTY, None, id="never_filled_in"),
        pytest.param(as_entity_value(["calendar.a"]), [], InputEnd.CALENDAR, None, id="calendar"),
        pytest.param(as_entity_value(["sensor.a"]), [], InputEnd.UNAVAILABLE, None, id="missing_sensor"),
        pytest.param(
            as_entity_value(["sensor.a"]),
            [FakeEntityState("sensor.a", "1", {"unit_of_measurement": "kW"})],
            InputEnd.CURRENT,
            None,
            id="one_number",
        ),
        pytest.param(as_entity_value(["sensor.a"]), [_forecast("sensor.a", 0, 24)], InputEnd.ENDS, 24, id="forecast"),
        pytest.param(
            as_entity_value(["sensor.a"]), [_forecast("sensor.a", -24, -1)], InputEnd.UNAVAILABLE, None, id="has_ended"
        ),
        pytest.param(
            as_entity_value(["sensor.a"]),
            [_forecast("sensor.a", 0, 24, "°C")],
            InputEnd.UNAVAILABLE,
            None,
            id="unusable_unit",
        ),
        pytest.param(
            as_entity_value(["sensor.a", "sensor.b"]),
            [_forecast("sensor.a", 0, 24), _forecast("sensor.b", 24, 48)],
            InputEnd.ENDS,
            48,
            id="tomorrow_follows_on_from_today",
        ),
        pytest.param(
            as_entity_value(["sensor.a", "sensor.b"]),
            [_forecast("sensor.a", 0, 24), _forecast("sensor.b", 0, 48)],
            InputEnd.ENDS,
            24,
            id="two_roofs_end_with_the_shortest",
        ),
    ],
)
def test_where_an_input_ends(
    value: SchemaValue | None, states: list[FakeEntityState], kind: InputEnd, end_hour: int | None
) -> None:
    """An input ends with its forecast, or says why there is no end."""
    sm = FakeStateMachine({state.entity_id: state for state in states})

    reading = read_horizon_input(sm, value, OutputType.POWER, NOW)

    assert reading.kind is kind
    assert reading.end == (None if end_hour is None else NOW + end_hour * HOUR)


def test_endless_is_not_the_same_as_no_data_now() -> None:
    """A sensor without data keeps its last known end, and one without an end does not."""
    assert not InputEnd.UNAVAILABLE.is_endless
    assert not InputEnd.ENDS.is_endless
    assert InputEnd.FIXED.is_endless


def test_sample_adds_up_forecasts() -> None:
    """The graph has the sum of the forecasts about every hour, leaving out what is not a number."""
    rising = [(NOW, 0.0), (NOW + 4 * HOUR, 4.0)]
    flat = [(NOW, 1.0), (NOW + HOUR, float("nan")), (NOW + 5 * HOUR, 1.0)]

    values = HorizonInputReading(InputEnd.ENDS, (rising, flat)).sample(NOW, NOW + 4 * HOUR)

    assert values == [1.0, 2.0, 3.0, 4.0, 5.0]


def test_sample_of_a_long_forecast_stays_small() -> None:
    """A forecast of a year is sent as a few hundred values."""
    end = NOW + 365 * 24 * HOUR

    values = HorizonInputReading(InputEnd.ENDS, ([(NOW, 0.0), (end, 1.0)],)).sample(NOW, end)

    assert (len(values), values[0], values[-1]) == (400, 0.0, 1.0)
