"""Tests for the optimization status sensor."""

from datetime import UTC, datetime
from types import MappingProxyType
from unittest.mock import Mock, patch

from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import ATTR_DEVICE_ID, ATTR_ENTITY_ID
from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntry
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events

from custom_components.haeo.const import (
    DOMAIN,
    ELEMENT_TYPE_NETWORK,
    EVENT_PLAN_CHANGED,
    EVENT_PLAN_REASONS,
    OUTPUT_NAME_OPTIMIZATION_STATUS,
)
from custom_components.haeo.coordinator import PlanReport
from custom_components.haeo.entities.haeo_status import HaeoStatusSensor

COMPLETED_AT = datetime(2024, 1, 1, 12, 0, tzinfo=UTC)
TOPOLOGY = {"nodes": [], "edges": [], "groups": {}}


def _status_sensor(
    *,
    status: str,
    data: object,
    error: str | None,
    plan_report: PlanReport | None = None,
    entry_id: str = "entry",
    input_sources: frozenset[str] = frozenset(),
) -> HaeoStatusSensor:
    coordinator = Mock()
    coordinator.take_plan_report.return_value = plan_report
    coordinator.config_entry.entry_id = entry_id
    coordinator.input_source_entity_ids = input_sources
    coordinator.optimization_status = status
    coordinator.data = data
    coordinator.optimization_error = error
    coordinator.topology = TOPOLOGY
    network = ConfigSubentry(
        data=MappingProxyType({}), subentry_type=ELEMENT_TYPE_NETWORK, title="System", unique_id=None
    )
    sensor = HaeoStatusSensor(
        coordinator, device_entry=Mock(spec=DeviceEntry, id="device"), network_subentry=network, unique_id="id"
    )
    sensor.entity_id = "sensor.optimizer_optimization_status"
    sensor.async_write_ha_state = Mock()
    return sensor


@pytest.mark.parametrize(
    ("status", "data", "error", "expected_extra"),
    [
        pytest.param("pending", None, None, {}, id="pending"),
        pytest.param(
            "success",
            Mock(completed_at=COMPLETED_AT),
            None,
            {"last_run": "2024-01-01T12:00:00+00:00"},
            id="success",
        ),
        pytest.param(
            "degraded",
            Mock(completed_at=COMPLETED_AT),
            None,
            {"last_run": "2024-01-01T12:00:00+00:00"},
            id="degraded",
        ),
        pytest.param(
            "failed",
            Mock(completed_at=COMPLETED_AT),
            "Unbounded",
            {"last_run": "2024-01-01T12:00:00+00:00", "error": "Unbounded"},
            id="failed_after_a_success",
        ),
        pytest.param("failed", None, "Unbounded", {"error": "Unbounded"}, id="failed_first_run"),
    ],
)
def test_status_sensor_reports_optimization_status(
    status: str, data: object, error: str | None, expected_extra: dict[str, str]
) -> None:
    """The sensor stays available and shows the status, the last successful run, and any error."""
    sensor = _status_sensor(status=status, data=data, error=error)
    sensor._handle_coordinator_update()

    assert sensor.available
    assert sensor.native_value == status
    assert sensor.options == ["degraded", "failed", "pending", "success"]
    assert sensor.extra_state_attributes == {
        "element_name": "System",
        "element_type": ELEMENT_TYPE_NETWORK,
        "output_name": OUTPUT_NAME_OPTIMIZATION_STATUS,
        "field_type": "status",
        "source_role": "output",
        "advanced": False,
        "topology": TOPOLOGY,
        **expected_extra,
    }


_PLAN = {"message": "Plan [12:00-12:30] Grid: idle"}


async def test_status_sensor_reports_a_changed_plan_on_itself(hass: HomeAssistant) -> None:
    """A plan that decided differently is reported once, on the sensor and its device, for the action that asked."""
    action = Context()
    sensor = _status_sensor(status="success", data=None, error=None, plan_report=PlanReport(_PLAN, action))
    sensor.hass = hass
    events = async_capture_events(hass, EVENT_PLAN_CHANGED)

    sensor._report_plan()
    await hass.async_block_till_done()

    assert [(event.data, event.context) for event in events] == [
        (
            {
                ATTR_ENTITY_ID: "sensor.optimizer_optimization_status",
                ATTR_DEVICE_ID: "device",
                "message": "Plan [12:00-12:30] Grid: idle",
            },
            action,
        )
    ]


async def test_status_sensor_reports_reasons_before_their_plan(hass: HomeAssistant) -> None:
    """The reasons fire before the plan: newest first, the logbook shows the plan above its reasons."""
    action = Context()
    reasons = {"message": "Reason [12:00-12:30] Grid: Max import power 2.0 kW"}
    report = PlanReport(_PLAN, action, reasons)
    sensor = _status_sensor(status="success", data=None, error=None, plan_report=report)
    sensor.hass = hass
    fired: list[Event] = []

    @callback
    def record(event: Event) -> None:
        fired.append(event)

    for event_type in (EVENT_PLAN_REASONS, EVENT_PLAN_CHANGED):
        hass.bus.async_listen(event_type, record)

    sensor._report_plan()
    await hass.async_block_till_done()

    assert [(event.event_type, event.data["message"], event.context) for event in fired] == [
        (EVENT_PLAN_REASONS, "Reason [12:00-12:30] Grid: Max import power 2.0 kW", action),
        (EVENT_PLAN_CHANGED, "Plan [12:00-12:30] Grid: idle", action),
    ]
    assert fired[0].time_fired_timestamp < fired[1].time_fired_timestamp


async def test_status_sensor_reports_the_latest_input_change_as_the_cause(hass: HomeAssistant) -> None:
    """Without an action, the cause is the latest change to an input source or a HAEO entity that is not an output."""
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    own_input = registry.async_get_or_create("number", DOMAIN, "input", config_entry=entry).entity_id
    own_output = registry.async_get_or_create("sensor", DOMAIN, "output", config_entry=entry).entity_id
    changes = {name: Context() for name in ("price", "own_input", "own_output")}
    hass.states.async_set("sensor.price", "0.3", context=changes["price"], timestamp=1.0)
    hass.states.async_set(own_input, "5", {"source_role": "limit"}, context=changes["own_input"], timestamp=2.0)
    hass.states.async_set(own_output, "1", {"source_role": "output"}, context=changes["own_output"], timestamp=3.0)
    sensor = _status_sensor(
        status="success",
        data=None,
        error=None,
        plan_report=PlanReport(_PLAN, None),
        entry_id=entry.entry_id,
        input_sources=frozenset({"sensor.price"}),
    )
    sensor.hass = hass
    events = async_capture_events(hass, EVENT_PLAN_CHANGED)

    sensor._report_plan()
    hass.states.async_set("sensor.price", "0.4", context=(later := Context()), timestamp=4.0)
    sensor._report_plan()
    await hass.async_block_till_done()

    assert [event.context for event in events] == [changes["own_input"], later]


async def test_status_sensor_reports_a_plan_explained_before_or_after_it_is_added(hass: HomeAssistant) -> None:
    """A plan that waited for the sensor is reported once it is added, and later ones when they are explained."""
    sensor = _status_sensor(status="success", data=None, error=None, plan_report=PlanReport(_PLAN, Context()))
    sensor.hass = hass
    events = async_capture_events(hass, EVENT_PLAN_CHANGED)

    with patch.object(sensor.coordinator, "async_add_plan_listener") as add_listener:
        await sensor.async_added_to_hass()
    waited = len(events)
    (explained,) = add_listener.call_args.args
    explained()

    assert waited == 1
    assert len(events) == 2
