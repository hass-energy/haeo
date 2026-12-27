"""Tests for a planning horizon that follows the hub's prices and solar to the end of their forecasts."""

from collections.abc import Sequence
from datetime import timedelta
from types import MappingProxyType

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState, ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
import voluptuous as vol

from conftest import add_participant
from custom_components.haeo import HaeoRuntimeData
from custom_components.haeo.const import DOMAIN
from custom_components.haeo.core.const import CONF_HORIZON, CONF_NAME, HUB_SECTION_COMMON
from custom_components.haeo.core.schema import SchemaValue, as_constant_value, as_entity_value
from custom_components.haeo.core.schema.entity_value import SourceAttributes
from custom_components.haeo.core.schema.horizon_value import HorizonInput, as_horizon_following_value
from custom_components.haeo.flows.horizon import async_horizon_preset_labels, horizon_settings_field, validate_horizon
from custom_components.haeo.flows.horizon_selector import HorizonInputOption
from custom_components.haeo.horizon import HorizonManager

NOW = "2026-12-23T20:00:00+00:00"
START = dt_util.parse_datetime(NOW, raise_on_error=True)
HOUR = 3600
WEEK = 7 * 24 * HOUR
PRICE = "sensor.price"
SOLAR = "sensor.solar"


@pytest.fixture(autouse=True)
def start_time(freezer: FrozenDateTimeFactory, haeo_translations: None) -> None:
    """Start every test at the same time, with HAEO's texts loaded."""
    freezer.move_to(NOW)


def _set_forecast(hass: HomeAssistant, entity_id: str, hours: int, unit: str) -> None:
    """Give a sensor an hourly forecast that ends the given number of hours after the start."""
    points = [{"time": (START + timedelta(hours=hour)).isoformat(), "value": 1.0} for hour in range(hours + 1)]
    hass.states.async_set(entity_id, "1", {"forecast": points, "unit_of_measurement": unit})


def _add(hass: HomeAssistant, entry: MockConfigEntry, name: str, section: str, **fields: SchemaValue) -> str:
    """Add an element with one section of fields, returning its subentry's ID."""
    element_type = name.lower()
    subentry = ConfigSubentry(
        data=MappingProxyType({"element_type": element_type, "name": name, section: fields}),
        subentry_type=element_type,
        title=name,
        unique_id=None,
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    return subentry.subentry_id


def _follow(
    hass: HomeAssistant, entry: MockConfigEntry, inputs: Sequence[HorizonInput], *, longest_days: int | None = 7
) -> None:
    common = {CONF_NAME: "Test Hub", CONF_HORIZON: as_horizon_following_value(inputs, longest_days=longest_days)}
    hass.config_entries.async_update_entry(entry, data={**entry.data, HUB_SECTION_COMMON: common})


def _hub(
    hass: HomeAssistant, entry: MockConfigEntry, price: SchemaValue, *, solar: SchemaValue | None = None
) -> list[HorizonInput]:
    """Set up a hub following its import price, and its solar when given, and return what it follows."""
    grid = _add(hass, entry, "Grid", "pricing", price_source_target=price, price_target_source=as_constant_value(0.1))
    follows: list[HorizonInput] = [{"subentry": grid, "section": "pricing", "field": "price_source_target"}]
    if solar is not None:
        roof = _add(hass, entry, "Solar", "forecast", forecast=solar)
        follows.append({"subentry": roof, "section": "forecast", "field": "forecast"})
    _follow(hass, entry, follows)
    return follows


def _length(manager: HorizonManager) -> float:
    times = manager.get_forecast_timestamps()
    assert sum(manager.periods_seconds) == times[-1] - times[0]
    return times[-1] - START.timestamp()


async def test_plan_ends_with_the_first_followed_forecast(hass: HomeAssistant, hub_entry: MockConfigEntry) -> None:
    """The shortest of the followed forecasts ends the plan."""
    _set_forecast(hass, PRICE, 30, "€/kWh")
    _set_forecast(hass, SOLAR, 50, "kW")
    _hub(hass, hub_entry, as_entity_value([PRICE]), solar=as_entity_value([SOLAR]))

    assert _length(HorizonManager(hass, hub_entry)) == 30 * HOUR


@pytest.mark.parametrize(
    ("hours", "longest_days", "expected"),
    [
        pytest.param(400, 7, WEEK, id="limited"),
        pytest.param(400, 10, 10 * 24 * HOUR, id="limit_past_the_presets"),
        pytest.param(400, None, 400 * HOUR, id="unlimited"),
        pytest.param(30, 10, 30 * HOUR, id="ends_before_the_limit"),
        pytest.param(None, None, WEEK, id="nothing_followed"),
        pytest.param(None, 3, 3 * 24 * HOUR, id="nothing_followed_with_a_short_limit"),
        pytest.param(None, 14, 14 * 24 * HOUR, id="nothing_followed_with_a_long_limit"),
    ],
)
async def test_how_far_the_plan_reaches(
    hass: HomeAssistant, hub_entry: MockConfigEntry, hours: int | None, longest_days: int | None, expected: int
) -> None:
    """The plan reaches the first end within its limit, the limit without an end, and a week without either."""
    follows: list[HorizonInput] = []
    if hours is not None:
        _set_forecast(hass, PRICE, hours, "€/kWh")
        follows = _hub(hass, hub_entry, as_entity_value([PRICE]))
    _follow(hass, hub_entry, follows, longest_days=longest_days)

    assert _length(HorizonManager(hass, hub_entry)) == expected


async def test_new_prices_make_the_plan_longer(hass: HomeAssistant, hub_entry: MockConfigEntry) -> None:
    """The plan moves with the end of the forecast, telling subscribers once and only when the end moved."""
    _set_forecast(hass, PRICE, 4, "€/kWh")
    _set_forecast(hass, SOLAR, 100, "kW")
    _hub(hass, hub_entry, as_entity_value([PRICE]), solar=as_entity_value([SOLAR]))
    manager = HorizonManager(hass, hub_entry)
    stop = manager.start()
    heard: list[float] = []
    manager.subscribe(lambda: heard.append(_length(manager)))

    _set_forecast(hass, PRICE, 28, "€/kWh")
    _set_forecast(hass, SOLAR, 101, "kW")
    await hass.async_block_till_done()
    _set_forecast(hass, SOLAR, 102, "kW")
    await hass.async_block_till_done()

    assert heard == [28 * HOUR]
    stop()
    _set_forecast(hass, PRICE, 30, "€/kWh")
    await hass.async_block_till_done()
    assert _length(manager) == 28 * HOUR


async def test_sensor_without_data_keeps_the_last_known_end(
    hass: HomeAssistant, hub_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """The plan keeps its end while a sensor is away, and lets go of it once that end has passed."""
    _set_forecast(hass, PRICE, 4, "€/kWh")
    _hub(hass, hub_entry, as_entity_value([PRICE]))
    manager = HorizonManager(hass, hub_entry)
    stop = manager.start()

    hass.states.async_set(PRICE, "unavailable")
    await hass.async_block_till_done()
    assert _length(manager) == 4 * HOUR
    assert not ir.async_get(hass).issues

    freezer.tick(timedelta(hours=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _length(manager) == 5 * HOUR + WEEK
    stop()


async def test_pausing_freezes_the_end_until_resumed(hass: HomeAssistant, hub_entry: MockConfigEntry) -> None:
    """A paused horizon ignores new prices, and reads them when it resumes, even one waiting to be read."""
    _set_forecast(hass, PRICE, 4, "€/kWh")
    _hub(hass, hub_entry, as_entity_value([PRICE]))
    manager = HorizonManager(hass, hub_entry)
    stop = manager.start()

    _set_forecast(hass, PRICE, 10, "€/kWh")
    manager.pause()
    _set_forecast(hass, PRICE, 20, "€/kWh")
    await hass.async_block_till_done()
    assert _length(manager) == 4 * HOUR

    manager.resume()
    assert _length(manager) == 20 * HOUR
    _set_forecast(hass, PRICE, 30, "€/kWh")
    await hass.async_block_till_done()
    assert _length(manager) == 30 * HOUR
    stop()


async def test_price_made_fixed_raises_an_issue_until_it_has_an_end(
    hass: HomeAssistant, hub_entry: MockConfigEntry
) -> None:
    """A followed price without an end is named in a repair issue, which goes away on its own."""
    _set_forecast(hass, SOLAR, 50, "kW")
    _hub(hass, hub_entry, as_constant_value(0.3), solar=as_entity_value([SOLAR]))
    issue_id = f"horizon_inputs_endless_{hub_entry.entry_id}"

    assert _length(HorizonManager(hass, hub_entry)) == 50 * HOUR

    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_placeholders == {"inputs": "- Grid: Import price"}

    grid = next(subentry for subentry in hub_entry.subentries.values() if subentry.title == "Grid")
    _set_forecast(hass, PRICE, 30, "€/kWh")
    pricing = {**grid.data["pricing"], "price_source_target": as_entity_value([PRICE])}
    hass.config_entries.async_update_subentry(hub_entry, grid, data={**grid.data, "pricing": pricing})
    assert _length(HorizonManager(hass, hub_entry)) == 30 * HOUR
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


async def test_deleted_element_raises_an_issue(hass: HomeAssistant, hub_entry: MockConfigEntry) -> None:
    """Deleting an element the plan followed is reported, and the plan goes by what is left."""
    _set_forecast(hass, PRICE, 30, "€/kWh")
    _set_forecast(hass, SOLAR, 20, "kW")
    follows = _hub(hass, hub_entry, as_entity_value([PRICE]), solar=as_entity_value([SOLAR]))
    hass.config_entries.async_remove_subentry(hub_entry, follows[1]["subentry"])

    assert _length(HorizonManager(hass, hub_entry)) == 30 * HOUR
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"horizon_input_removed_{hub_entry.entry_id}") is not None


async def _options(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, HorizonInputOption]:
    _, selector = horizon_settings_field(hass, entry, await async_horizon_preset_labels(hass))
    assert vol.Schema(selector.CONFIG_SCHEMA)(selector.config) == selector.config
    return {option["label"]: option for option in selector.config["inputs"]}


async def test_settings_offer_every_price_and_solar(hass: HomeAssistant, hub_entry: MockConfigEntry) -> None:
    """The settings list each input by the user's name for it, with its end and shape, or why it has none."""
    add_participant(hass, hub_entry, "Node")
    _set_forecast(hass, PRICE, 30, "€/kWh")
    _hub(hass, hub_entry, as_entity_value([PRICE]), solar=as_entity_value([SOLAR]))

    options = await _options(hass, hub_entry)

    end = START.timestamp() + 30 * HOUR
    assert list(options) == ["Grid: Import price", "Grid: Export price", "Solar: Forecast"]
    price = options["Grid: Import price"]
    assert (price["kind"], price.get("end")) == ("ends", end)
    assert price.get("values") == [1.0] * 31
    assert options["Grid: Export price"]["kind"] == "fixed"
    assert options["Solar: Forecast"]["kind"] == "unavailable"
    assert "end" not in options["Solar: Forecast"]


async def test_settings_show_the_last_known_end(hass: HomeAssistant, hub_entry: MockConfigEntry) -> None:
    """An input whose sensor is away shows the end a running hub still goes by."""
    _set_forecast(hass, PRICE, 30, "€/kWh")
    _hub(hass, hub_entry, as_entity_value([PRICE]))
    hub_entry.runtime_data = HaeoRuntimeData(horizon_manager=HorizonManager(hass, hub_entry))
    hub_entry.mock_state(hass, ConfigEntryState.LOADED)
    hass.states.async_set(PRICE, "unavailable")

    price = (await _options(hass, hub_entry))["Grid: Import price"]

    assert (price["kind"], price.get("end")) == ("unavailable", START.timestamp() + 30 * HOUR)
    assert "values" not in price


async def test_follows_a_price_built_from_sensors(hass: HomeAssistant, hub_entry: MockConfigEntry) -> None:
    """A price made from a sensor's attributes ends with its last period, and follows what its templates read."""
    source: SourceAttributes = {
        "attribute": ["items"],
        "time": "{{ value.start }}",
        "end": "{{ as_datetime(value.start) + timedelta(hours=states('input_number.hours') | int) }}",
        "value": "{{ value.price }}",
        "unit": "€/kWh",
        "interpolation": "previous",
        "use_as": "base",
    }
    hass.states.async_set("input_number.hours", "6")
    hass.states.async_set(PRICE, "1", {"items": [{"start": NOW, "price": 0.2}]})
    _hub(hass, hub_entry, as_entity_value([PRICE], attributes={PRICE: source}))
    manager = HorizonManager(hass, hub_entry)
    stop = manager.start()
    assert _length(manager) == 6 * HOUR

    hass.states.async_set("input_number.hours", "9")
    await hass.async_block_till_done()

    assert _length(manager) == 9 * HOUR
    stop()


@pytest.mark.parametrize(
    ("price", "longest_days", "errors"),
    [
        pytest.param(as_constant_value(0.3), None, {"common": "horizon_endless"}, id="endless"),
        pytest.param(None, None, {"common": "horizon_endless"}, id="nothing_followed"),
        pytest.param(as_constant_value(0.3), 7, {}, id="endless_with_a_limit"),
        pytest.param(as_entity_value([PRICE]), None, {}, id="with_an_end"),
        pytest.param(as_entity_value(["sensor.away"]), None, {}, id="without_data_for_now"),
    ],
)
async def test_settings_need_an_end_or_a_limit(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    price: SchemaValue | None,
    longest_days: int | None,
    errors: dict[str, str],
) -> None:
    """The settings refuse a plan that would go on forever."""
    _set_forecast(hass, PRICE, 30, "€/kWh")
    follows = [] if price is None else _hub(hass, hub_entry, price)
    found: dict[str, str] = {}

    horizon = as_horizon_following_value(follows, longest_days=longest_days)
    validate_horizon(hass, horizon, found, error_key="common", entry=hub_entry)

    assert found == errors
