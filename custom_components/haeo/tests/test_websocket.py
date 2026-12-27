"""Tests for HAEO's websocket commands."""

from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from freezegun import freeze_time
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import Unauthorized
import numpy as np
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.haeo import HaeoRuntimeData
from custom_components.haeo.const import CONF_INTEGRATION_TYPE, DOMAIN, INTEGRATION_TYPE_HUB
from custom_components.haeo.core.const import CONF_NAME
from custom_components.haeo.core.data.loader.extractors import EntityMetadata
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema import as_connection_target, as_constant_value
from custom_components.haeo.core.schema.elements import ElementConfigData, ElementType
from custom_components.haeo.core.schema.elements.battery import BatteryConfigData
from custom_components.haeo.core.schema.elements.grid import GridConfigData
from custom_components.haeo.flows.input_selector import ATTRIBUTE_SOURCES_SCHEMA, INPUT_STRINGS
from custom_components.haeo.websocket import (
    BUFFER_PREVIEW,
    ENTITY_PREVIEWS,
    FRONTEND_PATH,
    INPUT_PREVIEW,
    SOURCE_SENSORS,
    SOURCE_SETTINGS,
    SOURCES_PREVIEW,
    SUBSCRIBE_FRONTEND,
    ws_buffer_preview,
    ws_entity_previews,
    ws_input_preview,
    ws_source_sensors,
    ws_source_settings,
    ws_sources_preview,
    ws_subscribe_frontend,
)

TIMES = (1_000_000.0, 1_001_800.0, 1_003_600.0)
DAY = 86_400
FRONTEND_SOURCE = Path(__file__).parents[3] / "frontend" / "haeo-forecast-card" / "src"


@pytest.mark.parametrize(
    "command",
    [
        BUFFER_PREVIEW,
        ENTITY_PREVIEWS,
        INPUT_PREVIEW,
        SOURCE_SENSORS,
        SOURCE_SETTINGS,
        SOURCES_PREVIEW,
        SUBSCRIBE_FRONTEND,
    ],
)
def test_the_frontend_calls_each_command_by_its_name(command: str) -> None:
    """Every command is one the frontend calls."""
    modules = (path for path in FRONTEND_SOURCE.rglob("*.ts*") if ".test." not in path.name)
    assert any(f'"{command}"' in path.read_text(encoding="utf-8") for path in modules)


@pytest.fixture
def hub(hass: HomeAssistant) -> MockConfigEntry:
    """Add a loaded hub whose horizon is two half-hour intervals."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_INTEGRATION_TYPE: INTEGRATION_TYPE_HUB, CONF_NAME: "Home"},
        entry_id="hub",
    )
    entry.add_to_hass(hass)
    entry._async_set_state(hass, ConfigEntryState.LOADED, None)
    entry.runtime_data = HaeoRuntimeData(horizon_manager=Mock(get_forecast_timestamps=Mock(return_value=TIMES)))
    return entry


def _preview(hass: HomeAssistant, entity_ids: list[str], entry_id: str = "hub") -> Mock:
    """Run the preview command as an admin and return the connection it answered on."""
    connection = Mock(user=Mock(is_admin=True))
    msg = {
        "id": 1,
        "type": INPUT_PREVIEW,
        "entry_id": entry_id,
        "entity_ids": entity_ids,
        "output_type": OutputType.POWER,
        "boundaries": False,
        "non_negative": True,
    }
    ws_input_preview(hass, connection, msg)
    return connection


@pytest.mark.usefixtures("hub")
def test_preview_sums_current_values_for_now_and_across_the_horizon(hass: HomeAssistant) -> None:
    """Sensors read as their current value give the value for now, which repeats when there is no forecast."""
    hass.states.async_set("sensor.house", "1.5", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.pump", "500", {"unit_of_measurement": "W"})

    connection = _preview(hass, ["sensor.house", "sensor.pump"])

    connection.send_result.assert_called_once_with(1, {"times": list(TIMES), "values": [2.0, 2.0], "days": []})


@pytest.mark.parametrize(
    ("entry_id", "state", "error"),
    [
        pytest.param("missing", ("1", "kW"), "not_found", id="no_hub"),
        pytest.param("hub", None, "not_found", id="no_entity"),
        pytest.param("hub", ("20", "°C"), "invalid_format", id="wrong_unit"),
        pytest.param("hub", ("-3", "kW"), "invalid_format", id="negative_for_a_non_negative_input"),
    ],
)
@pytest.mark.usefixtures("hub")
def test_preview_reports_what_it_cannot_combine(
    hass: HomeAssistant, entry_id: str, state: tuple[str, str] | None, error: str
) -> None:
    """A missing hub, a missing entity, or a unit the input cannot use is an error."""
    if state is not None:
        hass.states.async_set("sensor.source", state[0], {"unit_of_measurement": state[1]})

    connection = _preview(hass, ["sensor.source"], entry_id)

    connection.send_result.assert_not_called()
    assert connection.send_error.call_args.args[:2] == (1, error)


def test_preview_is_for_admins(hass: HomeAssistant) -> None:
    """Only an admin may preview inputs, as only an admin can configure them."""
    connection = Mock(user=Mock(is_admin=False))

    with pytest.raises(Unauthorized):
        ws_input_preview(hass, connection, {"id": 1, "type": INPUT_PREVIEW})


SOURCE = {
    "attribute": ["items"],
    "time": "{{ value.at | as_datetime }}",
    "end": "{{ (value.at + 1800) | as_datetime }}",
    "value": "{{ value.watts }}",
    "unit": "W",
    "interpolation": "previous",
    "use_as": "base",
}


def _sources_preview(hass: HomeAssistant, attributes: dict[str, object], entry_id: str = "hub") -> Mock:
    """Run the series preview command as an admin and return the connection it answered on."""
    connection = Mock(user=Mock(is_admin=True))
    msg = {
        "id": 1,
        "type": SOURCES_PREVIEW,
        "entry_id": entry_id,
        "attributes": ATTRIBUTE_SOURCES_SCHEMA(attributes),
        "output_type": OutputType.POWER,
        "non_negative": True,
    }
    ws_sources_preview(hass, connection, msg)
    return connection


@pytest.mark.usefixtures("hub")
def test_sources_preview_describes_what_the_sensors_make(hass: HomeAssistant) -> None:
    """The answer has each sensor's values, when it is used, and the series they make in the field's unit."""
    first, second, third = TIMES
    hass.states.async_set("sensor.base", "9", {"items": [{"at": first, "watts": 1000}]})
    more = [{"at": first, "watts": 1, "from": "meter"}, {"at": second, "watts": 2000, "from": "model"}]
    hass.states.async_set("sensor.more", "9", {"items": more})

    connection = _sources_preview(hass, {"sensor.more": {**SOURCE, "use_as": "append"}, "sensor.base": SOURCE})

    report = connection.send_result.call_args.args[1]
    assert report["sources"]["sensor.more"]["used"] == [(second, third)]
    assert report["sources"]["sensor.more"]["count"] == 2
    assert report["pieces"] == [
        {"source": "sensor.base", "points": [(first, 1.0), (second, 1.0)], "published": True},
        {"source": "sensor.more", "points": [(second, 2.0), (third, 2.0)], "published": True},
    ]
    sections = [
        {"value": "meter", "start": first, "end": second},
        {"value": "model", "start": second, "end": third},
    ]
    assert report["kinds"] == {"sensor.base": [], "sensor.more": [{"name": "from", "sections": sections}]}


@pytest.mark.parametrize(
    ("entity_id", "changes", "key"),
    [
        pytest.param("sensor.base", {"attribute": ["other"]}, "source_empty", id="no_items"),
        pytest.param("sensor.base", {"value": "{{ value.missing }}"}, "source_template_failed", id="wrong_name"),
        pytest.param("sensor.base", {"value": "{{ value.watts"}, "source_template_failed", id="half_typed"),
        pytest.param("sensor.missing", {}, "source_unavailable", id="no_sensor"),
    ],
)
@pytest.mark.usefixtures("hub")
def test_sources_preview_says_what_is_wrong_with_a_sensor(
    hass: HomeAssistant, entity_id: str, changes: dict[str, object], key: str
) -> None:
    """A sensor that cannot be read is answered with why, with the text the field shows for it."""
    hass.states.async_set("sensor.base", "9", {"items": [{"at": TIMES[0], "watts": 1000}]})

    connection = _sources_preview(hass, {entity_id: {**SOURCE, **changes}})

    report = connection.send_result.call_args.args[1]
    error = report["sources"][entity_id]["error"]
    assert error["key"] == key
    # The element names the box from the template
    assert set(INPUT_STRINGS[f"error_{key}"]) <= {*error["placeholders"], "box"}
    assert report["pieces"] == []
    assert not any(report["kinds"].values())


@pytest.mark.parametrize(
    ("items", "error"),
    [
        pytest.param([{"at": TIMES[0], "watts": 1000}, {"at": TIMES[1], "watts": 2000}], None, id="with_a_list"),
        pytest.param([], "source_unavailable", id="with_an_empty_list"),
    ],
)
@pytest.mark.usefixtures("hub")
def test_sources_preview_reads_a_list_of_a_sensor_without_a_value(
    hass: HomeAssistant, items: list[dict[str, object]], error: str | None
) -> None:
    """A sensor whose own value is unknown is read when its list is there."""
    hass.states.async_set("sensor.base", "unknown", {"items": items})

    connection = _sources_preview(hass, {"sensor.base": SOURCE})

    report = connection.send_result.call_args.args[1]["sources"]["sensor.base"]
    assert report.get("error", {}).get("key") == error
    assert report["count"] == len(items)


def test_sources_preview_needs_a_hub(hass: HomeAssistant) -> None:
    """A missing hub has no series to describe."""
    connection = _sources_preview(hass, {"sensor.base": SOURCE}, "missing")

    assert connection.send_error.call_args.args[:2] == (1, "not_found")


def test_sources_preview_is_for_admins(hass: HomeAssistant) -> None:
    """Only an admin may preview a series, as only an admin can configure one."""
    connection = Mock(user=Mock(is_admin=False))

    with pytest.raises(Unauthorized):
        ws_sources_preview(hass, connection, {"id": 1, "type": SOURCES_PREVIEW})


PRICE_SOURCE = {
    "attribute": ["prices"],
    "time": "{{ value.start }}",
    "value": "{{ value.price * 1.21 }}",
    "unit": "€/kWh",
    "interpolation": "previous",
    "use_as": "base",
}


def test_source_sensors_are_the_ones_an_input_may_read(hass: HomeAssistant) -> None:
    """Only sensors that fit the input are sent."""
    prices = {"prices": [{"start": "2026-12-27T00:00:00+01:00", "price": 0.1}], "unit_of_measurement": "EUR/kWh"}
    hass.states.async_set("sensor.prices", "0.1", prices)
    hass.states.async_set("sensor.no_data", "unavailable", {"unit_of_measurement": "EUR/kWh"})
    hass.states.async_set("sensor.temperature", "20", {"unit_of_measurement": "°C"})
    hass.states.async_set("number.prices", "0.1", prices)
    connection = Mock(user=Mock(is_admin=True))

    ws_source_sensors(hass, connection, {"id": 1, "type": SOURCE_SENSORS, "output_type": OutputType.PRICE})

    connection.send_result.assert_called_once_with(1, ["sensor.prices", "sensor.no_data"])


def _source_settings(hass: HomeAssistant, before: Mapping[str, object] | None, entry_id: str = "hub") -> Mock:
    """Run the settings command for a price sensor as an admin and return the connection it answered on."""
    connection = Mock(user=Mock(is_admin=True))
    msg = {
        "id": 1,
        "type": SOURCE_SETTINGS,
        "entry_id": entry_id,
        "entity_id": "sensor.new",
        "output_type": OutputType.PRICE,
        **({} if before is None else {"before": ATTRIBUTE_SOURCES_SCHEMA({"sensor.new": before})}),
    }
    ws_source_settings(hass, connection, msg)
    return connection


@pytest.mark.parametrize(
    ("before", "keeps"),
    [
        pytest.param(None, False, id="nothing_yet"),
        pytest.param(PRICE_SOURCE, True, id="the_same_names"),
        pytest.param({**PRICE_SOURCE, "value": "{{ value.value * 1.21 }}"}, False, id="other_names"),
        pytest.param({**PRICE_SOURCE, "unit": "€/MWh"}, False, id="another_unit"),
    ],
)
@pytest.mark.usefixtures("hub")
def test_source_settings_are_found_and_kept_when_they_read_the_sensor(
    hass: HomeAssistant, before: Mapping[str, object] | None, keeps: bool
) -> None:
    """The answer has how to read the sensor, and whether the settings from before still do."""
    prices = [{"start": f"2026-12-26T{hour:02}:00:00+01:00", "price": hour / 100 + 0.1} for hour in range(24)]
    hass.states.async_set("sensor.new", "0.19", {"prices": prices, "unit_of_measurement": "EUR/kWh"})

    with freeze_time("2026-12-26T09:20:00+01:00"):
        connection = _source_settings(hass, before)

    found = {
        "attribute": "prices",
        "time": "start",
        "value": "price",
        "unit": "€/kWh",
        "interpolation": "previous",
        "more": [],
    }
    connection.send_result.assert_called_once_with(1, {"keeps": keeps, "found": found})


@pytest.mark.usefixtures("hub")
def test_source_settings_of_a_missing_sensor(hass: HomeAssistant) -> None:
    """A sensor that does not exist has nothing to read."""
    connection = _source_settings(hass, PRICE_SOURCE)

    connection.send_result.assert_called_once_with(1, {"keeps": False, "found": None})


def test_source_settings_need_a_hub(hass: HomeAssistant) -> None:
    """A missing hub has no input to find settings for."""
    connection = _source_settings(hass, None, "missing")

    assert connection.send_error.call_args.args[:2] == (1, "not_found")


def test_source_settings_are_for_admins(hass: HomeAssistant) -> None:
    """Only an admin may ask for settings, as only an admin can configure a source."""
    connection = Mock(user=Mock(is_admin=False))

    with pytest.raises(Unauthorized):
        ws_source_settings(hass, connection, {"id": 1, "type": SOURCE_SETTINGS})


@pytest.mark.usefixtures("hub")
async def test_preview_marks_each_local_midnight_within_the_horizon(hass: HomeAssistant) -> None:
    """The local midnights after the horizon starts and before it ends are listed, in Home Assistant's time zone."""
    await hass.config.async_set_time_zone("Australia/Sydney")
    start = datetime(2026, 1, 1, 22, tzinfo=ZoneInfo("Australia/Sydney")).timestamp()
    hub = hass.config_entries.async_get_entry("hub")
    assert hub is not None
    hub.runtime_data.horizon_manager.get_forecast_timestamps.return_value = (start, start + 2 * DAY)
    hass.states.async_set("sensor.house", "1", {"unit_of_measurement": "kW"})

    connection = _preview(hass, ["sensor.house"])

    days = connection.send_result.call_args.args[1]["days"]
    assert [datetime.fromtimestamp(day, ZoneInfo("Australia/Sydney")).isoformat() for day in days] == [
        "2026-01-02T00:00:00+11:00",
        "2026-01-03T00:00:00+11:00",
    ]


def _loaded_hub() -> dict[str, ElementConfigData]:
    """Return a battery at half charge and a grid on one bus, loaded for the two intervals."""
    bus = as_connection_target("Bus")
    battery = BatteryConfigData(
        element_type=ElementType.BATTERY,
        name="Battery",
        connection=bus,
        storage={"capacity": np.full(3, 10.0), "initial_charge_percentage": 0.5},
        limits={},
        power_limits={},
        pricing={"salvage_value": 0.0},
        efficiency={},
        advanced={"charge_limit_cost": 100.0},
    )
    grid = GridConfigData(
        element_type=ElementType.GRID,
        name="Grid",
        connection=bus,
        pricing={"price_source_target": np.full(2, 0.3), "price_target_source": np.full(2, 0.1)},
        power_limits={},
    )
    return {
        "Bus": {"element_type": ElementType.NODE, "name": "Bus", "role": {"is_source": False, "is_sink": False}},
        "Battery": battery,
        "Grid": grid,
    }


BUFFER_FORM: dict[str, object] = {
    "name": "Outage",
    "kind": "reserve",
    "participants": {"storage": ["Battery"]},
    "requirement": {"window": as_constant_value(1.0)},
    "pricing": {"shortfall_cost": as_constant_value(10.0)},
}


@pytest.fixture
def planned_hub(hub: MockConfigEntry) -> MockConfigEntry:
    """Give the hub a coordinator holding its loaded elements."""
    hub.runtime_data.horizon_manager.periods_seconds = [1800.0, 1800.0]
    hub.runtime_data.coordinator = Mock(loaded_configs=Mock(return_value=_loaded_hub()), relax_infeasible=False)
    return hub


async def _buffer_preview(
    hass: HomeAssistant, buffer: dict[str, object], entry_id: str = "hub", replaces: str | None = None
) -> Mock:
    """Run the buffer preview command as an admin and return the connection it answered on."""
    connection = Mock(user=Mock(is_admin=True))
    msg = {"id": 1, "type": BUFFER_PREVIEW, "entry_id": entry_id, "replaces": replaces, "buffer": buffer}
    ws_buffer_preview(hass, connection, msg)
    await hass.async_block_till_done(wait_background_tasks=True)
    return connection


@pytest.mark.usefixtures("planned_hub")
async def test_buffer_preview_plans_with_the_buffer_beside_the_plan_now(hass: HomeAssistant) -> None:
    """The preview has the buffer's line and its batteries' charge with the buffer and in the hub's plan now."""
    connection = await _buffer_preview(hass, BUFFER_FORM)

    result = connection.send_result.call_args.args[1]
    assert result["times"] == list(TIMES)
    assert result["kind"] == "reserve"
    assert result["storage"] == ["Battery"]
    assert len(result["buffer"]) == len(result["plan"]) == len(result["current"]) == len(TIMES)
    assert result["days"] == []


@pytest.mark.parametrize(
    ("entry_id", "buffer", "error"),
    [
        pytest.param("missing", BUFFER_FORM, "not_found", id="no_hub"),
        pytest.param("hub", {**BUFFER_FORM, "participants": {"storage": []}}, "invalid_format", id="no_battery"),
        pytest.param("hub", {**BUFFER_FORM, "participants": {"storage": ["Spare"]}}, "invalid_format", id="unknown"),
    ],
)
@pytest.mark.usefixtures("planned_hub")
async def test_buffer_preview_reports_what_it_cannot_plan(
    hass: HomeAssistant, entry_id: str, buffer: dict[str, object], error: str
) -> None:
    """A missing hub, or a buffer without what it needs to be planned, is an error."""
    connection = await _buffer_preview(hass, buffer, entry_id)

    connection.send_result.assert_not_called()
    assert connection.send_error.call_args.args[:2] == (1, error)


async def test_buffer_preview_needs_a_hub_that_has_planned(hass: HomeAssistant, hub: MockConfigEntry) -> None:
    """A hub still setting up, with no coordinator yet, has nothing to plan with."""
    hub.runtime_data.coordinator = None

    connection = await _buffer_preview(hass, BUFFER_FORM)

    connection.send_result.assert_not_called()
    assert connection.send_error.call_args.args[:2] == (1, "not_found")


@pytest.mark.parametrize(
    ("replaces", "elements", "planned_as"),
    [
        pytest.param("Outage", [], "Outage", id="reconfigured_buffer"),
        pytest.param(None, ["buffer preview"], "buffer preview 2", id="name_an_element_has"),
    ],
)
async def test_buffer_preview_plans_the_draft_under_its_own_name(
    hass: HomeAssistant, planned_hub: MockConfigEntry, replaces: str | None, elements: list[str], planned_as: str
) -> None:
    """A reconfigured buffer is planned in place of itself, and a new one under a name no element has."""
    configs = {**_loaded_hub(), **dict.fromkeys(elements, Mock())}
    planned_hub.runtime_data.coordinator.loaded_configs.return_value = configs

    with patch("custom_components.haeo.websocket.preview_buffer") as preview:
        await _buffer_preview(hass, BUFFER_FORM, replaces=replaces)

    assert preview.call_args.args[1]["name"] == planned_as


def test_buffer_preview_is_for_admins(hass: HomeAssistant) -> None:
    """Only an admin may preview a buffer, as only an admin can configure one."""
    connection = Mock(user=Mock(is_admin=False))

    with pytest.raises(Unauthorized):
        ws_buffer_preview(hass, connection, {"id": 1, "type": BUFFER_PREVIEW})


@pytest.mark.parametrize("path", ["/haeo-static/0123456789ab", None])
async def test_frontend_subscription_sends_the_path_bundles_are_served_from(
    hass: HomeAssistant, path: str | None
) -> None:
    """A page learns the path the bundles are served from now, or none when they are not served, with HAEO's prompt."""
    if path is not None:
        hass.data[FRONTEND_PATH] = path
    connection = Mock(subscriptions={})

    ws_subscribe_frontend(hass, connection, {"id": 1, "type": SUBSCRIBE_FRONTEND, "language": "en"})
    await hass.async_block_till_done(wait_background_tasks=True)

    connection.send_result.assert_called_once_with(1)
    assert connection.send_message.call_args.args[0] == {
        "id": 1,
        "type": "event",
        "event": {
            "path": path,
            "updated": "HAEO has been updated. Reload the page to use its new version.",
            "reload": "Reload",
        },
    }


@pytest.mark.usefixtures("hub")
def test_entity_previews_send_each_forecast_once(hass: HomeAssistant) -> None:
    """Each entity carrying a forecast comes with its preview, once for the whole hub; other entities are left out."""
    metadata = [
        EntityMetadata(entity_id="sensor.power", unit_of_measurement="kW"),
        EntityMetadata(entity_id="sensor.forecast", unit_of_measurement="kW", forecast=True, preview=(1.0, 2.0)),
        EntityMetadata(entity_id="calendar.trips", unit_of_measurement=None, forecast=True),
    ]
    connection = Mock(user=Mock(is_admin=True))

    with patch("custom_components.haeo.websocket.extract_entity_metadata", return_value=metadata):
        ws_entity_previews(hass, connection, {"id": 1, "type": ENTITY_PREVIEWS, "entry_id": "hub"})

    connection.send_result.assert_called_once_with(1, {"sensor.forecast": [1.0, 2.0], "calendar.trips": []})


def test_entity_previews_need_a_hub(hass: HomeAssistant) -> None:
    """A missing hub has no previews."""
    connection = Mock(user=Mock(is_admin=True))

    ws_entity_previews(hass, connection, {"id": 1, "type": ENTITY_PREVIEWS, "entry_id": "missing"})

    assert connection.send_error.call_args.args[:2] == (1, "not_found")
