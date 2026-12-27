"""Tests for finding how to read a sensor from what its lists hold.

The formats of real integrations are here to try, and nowhere else: HAEO knows none of them.
"""

from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
import math
from zoneinfo import ZoneInfo

import pytest

from conftest import FakeEntityState
from custom_components.haeo.core.data.loader.source_settings import (
    SourceSettings,
    can_be_source,
    find_source_settings,
    sensor_unit,
)
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.state import EntityState

type Slot = tuple[datetime, float]
"""When a quarter of an hour starts, and its bare market price per kWh."""

ZONE = ZoneInfo("Europe/Amsterdam")
MIDNIGHT = datetime(2026, 12, 26, tzinfo=ZONE)
QUARTER = timedelta(minutes=15)
HOUR = timedelta(hours=1)
TODAY = 96


def _later(start: datetime) -> datetime:
    """Return the time a quarter of an hour later, also when the clock changes in between."""
    return (start.astimezone(UTC) + QUARTER).astimezone(ZONE)


def _prices(count: int, midnight: datetime = MIDNIGHT) -> list[Slot]:
    first = midnight.astimezone(UTC)
    return [
        ((first + index * QUARTER).astimezone(ZONE), round(0.09 + 0.04 * (index % 7 - 3), 5)) for index in range(count)
    ]


def _state(state: object, unit: str | None, **attributes: object) -> EntityState:
    return FakeEntityState("sensor.any", str(state), {"unit_of_measurement": unit, **attributes})


def _find(
    state: EntityState, output_type: OutputType = OutputType.PRICE, now: datetime = MIDNIGHT + 9.3 * HOUR
) -> SourceSettings | None:
    return find_source_settings(state, output_type, ZONE, now.timestamp())


def _current(slots: list[Slot], now: datetime) -> float:
    return next(price for start, price in reversed(slots) if start <= now)


def nordpool(slots: list[Slot], now: float, factor: float = 1, unit: str = "EUR/kWh") -> EntityState:
    """custom-components/nordpool, in its own units and with VAT."""

    def raw(part: list[Slot]) -> list[dict[str, object]]:
        return [{"start": start, "end": _later(start), "value": price * factor} for start, price in part]

    return _state(
        round(now * factor, 5),
        unit,
        today=[price * factor for _, price in slots[:TODAY]],
        tomorrow_valid=len(slots) > TODAY,
        raw_today=raw(slots[:TODAY]),
        raw_tomorrow=raw(slots[TODAY:]),
    )


def entsoe(slots: list[Slot], now: float) -> EntityState:
    """JaccoR/hass-entso-e, whose times are text with a space."""

    def stamped(part: list[Slot]) -> list[dict[str, object]]:
        return [{"time": str(start), "price": price} for start, price in part]

    today, tomorrow = stamped(slots[:TODAY]), stamped(slots[TODAY:])
    return _state(now, "EUR/kWh", prices_today=today, prices_tomorrow=tomorrow, prices=[*today, *tomorrow])


def epex_spot(slots: list[Slot], now: float) -> EntityState:
    """mampfes/ha_epex_spot."""
    data = [
        {"start_time": start.isoformat(), "end_time": _later(start).isoformat(), "price_per_kwh": price}
        for start, price in slots
    ]
    return _state(now, "€/kWh", data=data)


def energidataservice(slots: list[Slot], now: float) -> EntityState:
    """MTrab/energidataservice, with a forecast for the days after in a list of its own."""

    def raw(part: list[Slot]) -> list[dict[str, object]]:
        return [{"hour": start, "price": round(price, 3)} for start, price in part]

    return _state(
        round(now, 3),
        "EUR/kWh",
        raw_today=raw(slots[:TODAY]),
        raw_tomorrow=raw(slots[TODAY:]),
        forecast=raw([(start + timedelta(days=2), 1.0) for start, _ in slots[:TODAY]]),
    )


def frank_energie(slots: list[Slot], now: float) -> EntityState:
    """Bajansen and HiDiHo01/home-assistant-frank_energie, whose times are in UTC."""
    prices = [
        {"from": start.astimezone(UTC), "till": _later(start).astimezone(UTC), "price": price} for start, price in slots
    ]
    return _state(now, "€/kWh", prices=prices)


def ge_spot(slots: list[Slot], now: float) -> EntityState:
    """enoch85/ge-spot, whose own price is the one with VAT."""

    def listed(part: list[Slot]) -> list[dict[str, object]]:
        return [{"time": start, "value": round(price * 1.19, 4), "raw_value": round(price, 4)} for start, price in part]

    return _state(
        round(now * 1.19, 4),
        "EUR/kWh",
        today_interval_prices=listed(slots[:TODAY]),
        tomorrow_interval_prices=listed(slots[TODAY:]),
    )


def awattar(slots: list[Slot], now: float, unit: str = "EUR/MWh", factor: float = 1000) -> EntityState:
    """Have the fields of the aWATTar API, whose prices are per MWh."""
    prices = [
        {"start": start.isoformat(), "end": _later(start).isoformat(), "marketprice": round(price * 1000, 2)}
        for start, price in slots
    ]
    return _state(round(now * factor, 5), unit, prices=prices)


def zonneplan(slots: list[Slot], now: float) -> EntityState:
    """fsaris/home-assistant-zonneplan-one per quarter, whose own price is inside another name."""

    def total(price: float) -> float:
        return (price + 0.10837) * 1.21

    forecast = [
        {
            "start_date": start,
            "end_date": _later(start),
            "price_tax_included": {"amount": round(total(price) * 1e7)},
            "sustainability_score": {"permille": 383},
            "epex_price": price,
            "return_price": price + 0.0165,
            "bonus_active": False,
        }
        for start, price in slots
    ]
    return _state(round(total(now), 7), "€/kWh", forecast=forecast)


def zonneplan_hourly(slots: list[Slot], now: float) -> EntityState:
    """fsaris/home-assistant-zonneplan-one per hour, whose prices are in ten millionths."""
    forecast = [
        {
            "start_date": start,
            "datetime": start.astimezone(UTC).isoformat(),
            "electricity_price": round((price + 0.2) * 1e7),
            "sustainability_score": 922,
            "tariff_group": "low",
        }
        for start, price in slots[::4]
    ]
    return _state(round(now + 0.2, 7), "€/kWh", forecast=forecast)


def spot_forecast(slots: list[Slot], now: float) -> EntityState:
    """cygnusb/ha-spot-forecast, with predicted prices per hour after the known ones."""
    known = [{"time": start.isoformat(), "price": price, "source": "market"} for start, price in slots]
    after = _later(slots[-1][0])
    predicted = [
        {"time": (after + hour * HOUR).isoformat(), "price": 0.05 + hour / 1000, "source": "forecast"}
        for hour in range(48)
    ]
    return _state(now, "EUR/kWh", prices=[*known, *predicted])


def open_spot_forecast(slots: list[Slot], _now: float) -> EntityState:
    """Have a list with only predicted prices, whose own price is the first of them."""
    after = _later(slots[-1][0])
    predictions = [
        {
            "start": (after + index * QUARTER).isoformat(),
            "end": (after + (index + 1) * QUARTER).isoformat(),
            "price": 0.08535 + index / 1000,
            "price_low": -0.04437 + index / 1000,
            "price_high": 0.11843 + index / 1000,
            "confidence": 0.75,
            "unit": "EUR/kWh",
        }
        for index in range(96)
    ]
    return _state(0.08535, "EUR/kWh", predictions=predictions)


def odd_names(slots: list[Slot], now: float) -> EntityState:
    """No integration: names that say nothing, a time that says when it was made, and items in no order."""
    made = (MIDNIGHT - HOUR).isoformat()
    items = [
        {"made": made, "until": _later(start).isoformat(), "zz": start.isoformat(), "x": 7, "qq": price}
        for start, price in slots
    ]
    return _state(now, "EUR/kWh", foo=[*items[50:], *items[:50]])


READ_PRICES = [
    (
        nordpool,
        {"attribute": "raw_today", "time": "start", "end": "end", "value": "value", "unit": "€/kWh"},
    ),
    (
        lambda slots, now: nordpool(slots, now, 1.21),
        {"attribute": "raw_today", "time": "start", "end": "end", "value": "value", "unit": "€/kWh"},
    ),
    (
        lambda slots, now: nordpool(slots, now, 100, "ct/kWh"),
        {"attribute": "raw_today", "time": "start", "end": "end", "value": "value", "unit": "ct/kWh"},
    ),
    (
        epex_spot,
        {"attribute": "data", "time": "start_time", "end": "end_time", "value": "price_per_kwh", "unit": "€/kWh"},
    ),
    (
        energidataservice,
        {"attribute": "raw_today", "time": "hour", "value": "price", "unit": "€/kWh"},
    ),
    (frank_energie, {"attribute": "prices", "time": "from", "end": "till", "value": "price", "unit": "€/kWh"}),
    (
        ge_spot,
        {
            "attribute": "today_interval_prices",
            "time": "time",
            "value": "value",
            "unit": "€/kWh",
        },
    ),
    (awattar, {"attribute": "prices", "time": "start", "end": "end", "value": "marketprice", "unit": "€/MWh"}),
    (spot_forecast, {"attribute": "prices", "time": "time", "value": "price", "unit": "€/kWh"}),
    (
        open_spot_forecast,
        {"attribute": "predictions", "time": "start", "end": "end", "value": "price", "unit": "€/kWh"},
    ),
    (odd_names, {"attribute": "foo", "time": "zz", "end": "until", "value": "qq", "unit": "€/kWh"}),
    # Their own price is not in the list as it is, so only the value is left to choose
    (zonneplan, {"attribute": "forecast", "time": "start_date", "end": "end_date", "unit": "€/kWh"}),
    (zonneplan_hourly, {"attribute": "forecast", "time": "start_date", "unit": "€/kWh"}),
    (
        lambda slots, now: awattar(slots, now, "EUR/kWh", 1),
        {"attribute": "prices", "time": "start", "end": "end", "unit": "€/kWh"},
    ),
]
IDS = [
    "nordpool",
    "nordpool_with_vat",
    "nordpool_in_cents",
    "epex_spot",
    "energidataservice",
    "frank_energie",
    "ge_spot",
    "awattar",
    "spot_forecast",
    "open_spot_forecast",
    "odd_names",
    "zonneplan",
    "zonneplan_hourly",
    "awattar_in_another_unit",
]


@pytest.mark.parametrize(("hours", "days"), [(9.3, 1), (9.3, 2), (20.3, 2)], ids=["morning", "early", "evening"])
@pytest.mark.parametrize(
    "midnight", [MIDNIGHT, datetime(2026, 10, 25, tzinfo=ZONE), datetime(2026, 3, 29, tzinfo=ZONE)]
)
@pytest.mark.parametrize(("sensor", "expected"), READ_PRICES, ids=IDS)
def test_price_sensors(
    sensor: Callable[[list[Slot], float], EntityState],
    expected: dict[str, str],
    midnight: datetime,
    hours: float,
    days: int,
) -> None:
    """The price that is the sensor's own is found by itself, and a value that only may be right never is.

    The clock changes on 25 October and 29 March.
    """
    slots = _prices(days * TODAY, midnight)
    now = midnight + hours * HOUR

    found = _find(sensor(slots, _current(slots, now)), now=now)

    assert found is not None
    assert {key: value for key, value in found.items() if key != "more"} == {**expected, "interpolation": "previous"}


def test_the_longest_list_is_taken() -> None:
    """A list that has all prices is taken over one with only today's, once it has more."""
    now = MIDNIGHT + 9.3 * HOUR
    found = [_find(entsoe(slots, _current(slots, now)), now=now) for slots in (_prices(TODAY), _prices(2 * TODAY))]

    assert [settings and settings["attribute"] for settings in found] == ["prices_today", "prices"]


@pytest.mark.parametrize(
    ("sensor", "days", "more"),
    [
        pytest.param(nordpool, 1, [], id="an_empty_list_has_no_times"),
        pytest.param(nordpool, 2, ["raw_tomorrow"], id="the_next_day"),
        pytest.param(energidataservice, 2, ["raw_tomorrow", "forecast"], id="several"),
        pytest.param(entsoe, 2, [], id="lists_with_the_same_times"),
    ],
)
def test_lists_that_follow_are_named(
    sensor: Callable[[list[Slot], float], EntityState], days: int, more: list[str]
) -> None:
    """Lists with the same names at other times are named, for the user to add."""
    slots = _prices(days * TODAY)
    found = _find(sensor(slots, _current(slots, MIDNIGHT + 9.3 * HOUR)))

    assert found is not None
    assert found["more"] == more


def _sun(hour: float) -> float:
    return max(0.0, 1 - ((hour - 12) / 4) ** 2) * 0.4


def solcast(dampened: float = 1) -> EntityState:
    """BJReplay/ha-solcast-solar, whose values are the average power of each period."""

    def listed(step: float) -> list[dict[str, object]]:
        return [
            {
                "period_start": MIDNIGHT + hour * step * HOUR,
                "pv_estimate": round((_sun(hour * step) + _sun((hour + 0.5) * step)) / 2 * dampened, 4),
                "pv_estimate10": round(_sun(hour * step) * 0.4 * dampened, 4),
                "pv_estimate90": round(_sun(hour * step) * 1.8 * dampened, 4),
                "dampening_factor": 1.0,
            }
            for hour in range(round(24 / step))
        ]

    half_hours = listed(0.5)
    total = sum(float(str(item["pv_estimate"])) for item in half_hours) / 2
    return _state(round(total, 4), "kWh", detailedForecast=half_hours, detailedHourly=listed(1))


def pv_strings() -> EntityState:
    """Have a list with the energy of each hour."""
    forecast = [
        {
            "datetime": (MIDNIGHT + hour * HOUR).isoformat(),
            "potential_kwh": round(_sun(hour), 4),
            "unshaded_kwh": round(_sun(hour) * 1.005, 4),
        }
        for hour in range(24)
    ]
    return _state(round(sum(_sun(hour) for hour in range(24)), 3), "kWh", forecast=forecast)


def open_meteo() -> EntityState:
    """rany2/ha-open-meteo-solar-forecast, with tables whose power is not exactly the total."""
    watts = {(MIDNIGHT + index * QUARTER).isoformat(): round(_sun(index / 4) * 1000) for index in range(96)}
    energy = {(MIDNIGHT + hour * HOUR).isoformat(): _sun(hour) * 1000 for hour in range(24)}
    return _state(round(sum(watts.values()) / 4000 * 1.006, 5), "kWh", watts=watts, wh_period=energy)


@pytest.mark.parametrize(
    ("sensor", "expected"),
    [
        pytest.param(
            solcast(),
            {
                "attribute": "detailedForecast",
                "time": "period_start",
                "value": "pv_estimate",
                "unit": "kW",
                "interpolation": "linear",
            },
            id="solcast",
        ),
        pytest.param(
            pv_strings(),
            {
                "attribute": "forecast",
                "time": "datetime",
                "value": "potential_kwh",
                "unit": "kWh per period",
                "interpolation": "previous",
            },
            id="pv_strings",
        ),
        pytest.param(
            open_meteo(),
            {"attribute": "watts", "time": "time", "value": "value", "unit": "W", "interpolation": "linear"},
            id="open_meteo",
        ),
        pytest.param(
            solcast(dampened=0), {"attribute": "detailedForecast", "time": "period_start"}, id="a_day_without_sun"
        ),
    ],
)
def test_solar_sensors(sensor: EntityState, expected: dict[str, str]) -> None:
    """The value whose energy is the sensor's total is found, with the unit in which it is."""
    assert _find(sensor, OutputType.POWER) == {**expected, "more": []}


def _list(*items: tuple[float, Mapping[str, object]]) -> list[dict[str, object]]:
    return [{"at": (MIDNIGHT + hour * HOUR).isoformat(), **item} for hour, item in items]


@pytest.mark.parametrize(
    ("state", "unit", "items", "value"),
    [
        pytest.param(
            "0.2", "EUR/kWh", _list((9, {"a": 0.2, "b": 0.2}), (10, {"a": 0.2, "b": 0.3})), None, id="two_agree"
        ),
        pytest.param(
            "0.2", "EUR/kWh", _list((9, {"a": 0.2, "b": 0.2}), (10, {"a": 0.3, "b": 0.3})), "a", id="the_same"
        ),
        pytest.param("0.1", "EUR/kWh", _list((9, {"a": 0.12}), (10, {"a": 0.3})), None, id="too_coarse_to_tell"),
        pytest.param("0.151", "EUR/kWh", _list((9, {"a": 0.15094}), (10, {"a": 0.3})), "a", id="rounded"),
        pytest.param(
            "0.151", "EUR/kWh", _list((9, {"a": 0.15094, "b": 0.151}), (10, {"a": 1, "b": 2})), "b", id="closest"
        ),
        pytest.param("0.0", "EUR/kWh", _list((9, {"a": 0}), (10, {"a": 300})), None, id="nothing_in_any_unit"),
        pytest.param("0.2", "EUR/kWh", _list((7, {"a": 0.2}), (8, {"a": 0.2})), None, id="all_past"),
        pytest.param("unknown", "EUR/kWh", _list((9, {"a": 0.2}), (10, {"a": 0.3})), None, id="no_state"),
        pytest.param("0.2", "°C", _list((9, {"a": 0.2}), (10, {"a": 0.3})), None, id="another_quantity"),
        pytest.param("0.2", None, _list((9, {"a": 0.2}), (10, {"a": 0.3})), None, id="no_unit"),
        pytest.param("0.2", "EUR/kWh", _list((9, {"a": 0.2}), (10, {"a": None})), None, id="not_always_a_number"),
        pytest.param("1", "EUR/kWh", _list((9, {"a": True}), (10, {"a": True})), None, id="yes_or_no"),
        pytest.param("0.2", "EUR/kWh", _list((9, {"a": 0.2}), (10, {"a": math.nan})), None, id="not_finite"),
    ],
)
def test_a_value_is_only_found_when_one_agrees(
    state: str, unit: str | None, items: list[dict[str, object]], value: str | None
) -> None:
    """Without one name that is sure to be the sensor's own value, it is left to the user."""
    found = _find(_state(state, unit, items=items))

    assert found is not None
    assert (found["attribute"], found["time"], found.get("value")) == ("items", "at", value)


def test_the_closest_list_is_taken() -> None:
    """A list that is the state is taken over a longer one that only comes near it."""
    near = _list((9, {"a": 0.1994}), (10, {"a": 0.3}), (11, {"a": 0.4}))
    found = _find(_state("0.20", "EUR/kWh", near=near, same=_list((9, {"b": 0.2}), (10, {"b": 0.3}))))

    assert found is not None
    assert (found["attribute"], found.get("value")) == ("same", "b")


def test_energy_needs_a_sensor_of_energy() -> None:
    """A total only says something when it is an energy."""
    found = _find(_state(2, "kW", items=_list((9, {"a": 1}), (10, {"a": 1}))), OutputType.POWER)

    assert found == {"attribute": "items", "time": "at", "unit": "kW", "interpolation": "linear", "more": []}


@pytest.mark.parametrize(
    "attributes",
    [
        pytest.param({}, id="nothing"),
        pytest.param({"items": []}, id="empty"),
        pytest.param({"items": [0.1, 0.2], "text": "x", "number": 1}, id="only_numbers"),
        pytest.param({"items": [{"name": "a", "price": 1}, {"name": "b", "price": 2}]}, id="no_times"),
        pytest.param({"items": _list((9, {"a": 0.2}))}, id="one_item"),
        pytest.param({"items": _list((9, {"a": 0.2}), (9, {"a": 0.3}))}, id="one_time"),
        pytest.param({"metrics": {"bias": 0.1, "unit": "x"}}, id="a_table_of_other_things"),
    ],
)
def test_a_sensor_without_a_list_with_times(attributes: dict[str, object]) -> None:
    """There is nothing to read when no list has times."""
    assert _find(_state(0.2, "EUR/kWh", **attributes)) is None


def test_an_end_does_not_reach_into_the_next_item() -> None:
    """A later time that is not when an item ends is not taken for it."""
    items = _list(*((hour, {"check": (MIDNIGHT + (hour + 5) * HOUR).isoformat(), "a": 0.2}) for hour in (9, 10, 11)))

    found = _find(_state(0.2, "EUR/kWh", items=items))

    assert found is not None
    assert (found["time"], found.get("end")) == ("at", None)


@pytest.mark.parametrize(
    ("unit", "output_type", "expected"),
    [
        ("EUR/kWh", OutputType.PRICE, "€/kWh"),
        ("SEK/MWh", OutputType.PRICE, "kr/MWh"),
        ("ct/kWh", OutputType.PRICE, "ct/kWh"),
        ("c/kWh", OutputType.PRICE, "c/kWh"),
        ("W", OutputType.POWER, "W"),
        ("kWh", OutputType.POWER, None),
        ("kW", OutputType.STATUS, None),
        (None, OutputType.PRICE, None),
    ],
)
def test_sensor_unit(unit: str | None, output_type: OutputType, expected: str | None) -> None:
    """A sensor's unit is given as the form offers it, when the input can use it."""
    assert sensor_unit(_state(1, unit), output_type) == expected


SLOT = {"start": "2026-12-27T00:00:00+01:00", "price": 0.1}


@pytest.mark.parametrize(
    ("state", "unit", "attributes", "price", "power"),
    [
        pytest.param("0.1", "EUR/kWh", {"prices": [SLOT]}, True, False, id="prices"),
        pytest.param("6", "kWh", {"hours": [SLOT]}, False, True, id="energy"),
        pytest.param("6", "W", {"table": {"2026-12-27T00:00:00+01:00": 5}}, False, True, id="power"),
        pytest.param("40", "%", {"cloud_cover": [SLOT]}, False, False, id="another_quantity"),
        pytest.param("6", None, {"hours": [SLOT]}, True, True, id="no_unit"),
        pytest.param("0.1", "EUR/kWh", {"options": ["a", "b"], "text": "x"}, False, False, id="no_times"),
        pytest.param("0.1", "EUR/kWh", {"today": [0.1, 0.2]}, False, False, id="only_numbers"),
        pytest.param("0.1", "EUR/kWh", {"errors": {"mean": 0.1}}, False, False, id="a_table_of_other_things"),
        pytest.param("0.1", "EUR/kWh", {"prices": [[1766790000000, 0.1]]}, True, False, id="a_time_for_a_template"),
        pytest.param("0.1", None, {"prices": [[1766790000000, 0.1]]}, False, False, id="nor_a_unit"),
        pytest.param("0.1", None, {"prices": [["2026-12-27T00:00:00+01:00", 0.1]]}, True, True, id="without_names"),
        pytest.param("0.1", "EUR/kWh", {}, False, False, id="no_list"),
        pytest.param("0.1", "EUR/kWh", {"prices": []}, True, False, id="empty_now"),
        pytest.param("unavailable", "EUR/kWh", {}, True, False, id="unavailable"),
        pytest.param("unknown", "kWh", {}, False, True, id="unknown"),
        pytest.param("unavailable", None, {}, False, False, id="nothing_to_tell_it_by"),
    ],
)
def test_sensors_that_can_be_read(
    state: str, unit: str | None, attributes: dict[str, object], price: bool, power: bool
) -> None:
    """A sensor is offered for its unit and its times, and for its unit alone while it has no data."""
    sensor = _state(state, unit, **attributes)

    assert can_be_source(sensor, OutputType.PRICE, ZONE) is price
    assert can_be_source(sensor, OutputType.POWER, ZONE) is power
