"""Tests for HAEO's websocket commands."""

import asyncio
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from unittest.mock import Mock, PropertyMock, patch
from zoneinfo import ZoneInfo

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
from custom_components.haeo.websocket import (
    BUFFER_PREVIEW,
    ENTITY_PREVIEWS,
    FRONTEND_PATH,
    INPUT_PREVIEW,
    SUBSCRIBE_FRONTEND,
    WINDOW_PREVIEW,
    ws_buffer_preview,
    ws_entity_previews,
    ws_input_preview,
    ws_subscribe_frontend,
    ws_window_preview,
)

TIMES = (1_000_000.0, 1_001_800.0, 1_003_600.0)
DAY = 86_400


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


def _event(start: float, end: float, summary: str) -> dict[str, object]:
    """Return a calendar event as injected into a calendar's state."""
    return {
        "start": datetime.fromtimestamp(start, UTC).isoformat(),
        "end": datetime.fromtimestamp(end, UTC).isoformat(),
        "summary": summary,
        "location": None,
        "description": None,
    }


def _set_pump(hass: HomeAssistant, meter_unit: str = "kWh") -> None:
    """Add a calendar with a window open at the horizon start, one without an amount, and one after the horizon.

    The meter's totals say it rose 1.5 since the open window began.
    """
    hass.states.async_set(
        "calendar.pool_pump",
        "on",
        {
            "haeo_events": [
                _event(TIMES[2] + 600, TIMES[2] + 1200, "Pump 9 kWh"),
                _event(TIMES[0] - 600, TIMES[0] + 1800, "Pump 2 kWh"),
                _event(TIMES[0] + 2000, TIMES[0] + 3000, "Pump"),
            ]
        },
    )
    hass.states.async_set(
        "sensor.pump_energy",
        "11.5",
        {
            "unit_of_measurement": meter_unit,
            "state_class": "total_increasing",
            "haeo_meter_totals": [[TIMES[0] - 900, 10.0], [TIMES[0], 11.5]],
        },
    )


async def _window_preview(hass: HomeAssistant, meter_ids: list[str], entry_id: str = "hub") -> Mock:
    """Run the window preview command as an admin and return the connection it answered on."""
    connection = Mock(user=Mock(is_admin=True))
    msg = {
        "id": 1,
        "type": WINDOW_PREVIEW,
        "entry_id": entry_id,
        "entity_ids": ["calendar.pool_pump"],
        "output_type": OutputType.ENERGY,
        "meter_ids": meter_ids,
    }
    ws_window_preview(hass, connection, msg)
    await hass.async_block_till_done(wait_background_tasks=True)
    return connection


@pytest.mark.usefixtures("hub")
async def test_window_preview_reads_each_event_on_the_horizon_and_what_the_meters_counted(hass: HomeAssistant) -> None:
    """Events on the horizon come in order with their values, with the meters' rise since the open window began."""
    _set_pump(hass)

    connection = await _window_preview(hass, ["sensor.pump_energy"])

    connection.send_result.assert_called_once_with(
        1,
        {
            "start": TIMES[0],
            "end": TIMES[-1],
            "events": [
                {
                    "start": TIMES[0] - 600,
                    "end": TIMES[0] + 1800,
                    "summary": "Pump 2 kWh",
                    "value": 2.0,
                    "text": "Pump 2 kWh",
                },
                {"start": TIMES[0] + 2000, "end": TIMES[0] + 3000, "summary": "Pump", "value": None, "text": None},
            ],
            "done": 1.5,
            "days": [],
        },
    )


@pytest.mark.parametrize(
    ("meter_ids", "meter_unit"),
    [
        pytest.param([], "kWh", id="no_meters"),
        pytest.param(["sensor.pump_energy"], "kW", id="meter_not_in_energy"),
    ],
)
@pytest.mark.usefixtures("hub")
async def test_window_preview_counts_nothing_without_meters_it_can_read(
    hass: HomeAssistant, meter_ids: list[str], meter_unit: str
) -> None:
    """Without meters, or with a meter in a unit the field cannot use, the windows come without a count."""
    _set_pump(hass, meter_unit)

    connection = await _window_preview(hass, meter_ids)

    result = connection.send_result.call_args.args[1]
    assert result["done"] is None
    assert len(result["events"]) == 2


async def _never(*_args: object) -> None:
    """Wait forever, as a backend that never answers does."""
    await asyncio.Event().wait()


@pytest.mark.usefixtures("hub")
async def test_window_preview_reports_calendars_that_do_not_answer(hass: HomeAssistant) -> None:
    """A calendar that does not answer in time is an error rather than an empty calendar."""
    with (
        patch("custom_components.haeo.websocket.async_fetch_calendar_events", _never),
        patch("custom_components.haeo.websocket.WINDOW_PREVIEW_TIMEOUT", 0.01),
    ):
        connection = await _window_preview(hass, [])

    connection.send_result.assert_not_called()
    assert connection.send_error.call_args.args[:2] == (1, "not_found")


@pytest.mark.usefixtures("hub")
async def test_window_preview_reports_calendars_whose_events_cannot_be_read(hass: HomeAssistant) -> None:
    """A calendar with no events to read, as when its integration is not loaded, is an error, as its inputs see it."""
    hass.states.async_set("calendar.pool_pump", "off")

    connection = await _window_preview(hass, [])

    connection.send_result.assert_not_called()
    assert connection.send_error.call_args.args[:2] == (1, "not_found")


@pytest.mark.parametrize(
    "unread",
    [
        pytest.param(patch("custom_components.haeo.websocket.MeterHistory.async_load", _never), id="too_slow"),
        pytest.param(
            patch(
                "custom_components.haeo.websocket.MeterHistory.recorded", new_callable=PropertyMock, return_value=False
            ),
            id="read_failed",
        ),
    ],
)
@pytest.mark.usefixtures("hub")
async def test_window_preview_keeps_the_windows_when_the_meters_recorded_totals_are_not_read(
    hass: HomeAssistant, unread: AbstractContextManager[object]
) -> None:
    """Meters whose recorded totals are not read count nothing, and the windows still come."""
    _set_pump(hass)

    with unread, patch("custom_components.haeo.websocket.WINDOW_PREVIEW_TIMEOUT", 0.01):
        connection = await _window_preview(hass, ["sensor.pump_energy"])

    result = connection.send_result.call_args.args[1]
    assert result["done"] is None
    assert len(result["events"]) == 2


async def test_window_preview_needs_a_loaded_hub(hass: HomeAssistant) -> None:
    """A missing hub has no horizon to preview."""
    connection = await _window_preview(hass, [], entry_id="missing")

    assert connection.send_error.call_args.args[:2] == (1, "not_found")


def test_window_preview_is_for_admins(hass: HomeAssistant) -> None:
    """Only an admin may preview a calendar field, as only an admin can configure one."""
    connection = Mock(user=Mock(is_admin=False))

    with pytest.raises(Unauthorized):
        ws_window_preview(hass, connection, {"id": 1, "type": WINDOW_PREVIEW})
