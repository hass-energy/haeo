"""Centralized parameterized test runner for all scenario tests."""

import asyncio
import logging
from pathlib import Path

from freezegun import freeze_time
from homeassistant.const import ATTR_DEVICE_ID, ATTR_ENTITY_ID
from homeassistant.core import Event, HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import EventStateChangedData, async_track_state_change_event
import pytest
from pytest_homeassistant_custom_component.common import async_capture_events
from syrupy.assertion import SnapshotAssertion

from custom_components.haeo.const import EVENT_PLAN_CHANGED, EVENT_PLAN_REASONS, OUTPUT_NAME_OPTIMIZATION_STATUS
from custom_components.haeo.entities.device import get_or_create_network_device
from custom_components.haeo.sensor_utils import get_output_sensors
from custom_components.haeo.util import network_subentry
from tests.scenarios.conftest import ScenarioData
from tests.scenarios.visualization import visualize_scenario_results
from tools.sim_hass import setup_haeo_entry

_LOGGER = logging.getLogger(__name__)


def _discover_scenarios() -> list[Path]:
    """Discover all scenario folders."""
    scenarios_dir = Path(__file__).parent
    required_files = ("config.json", "environment.json", "inputs.json", "outputs.json")
    return sorted(
        path
        for path in scenarios_dir.glob("scenario*/")
        if all((path / required).exists() for required in required_files)
    )


# Discover scenarios for test parameters
_scenarios = _discover_scenarios()


@pytest.mark.scenario
@pytest.mark.timeout(30)
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize(
    "scenario_path",
    _scenarios,
    ids=[scenario.name for scenario in _scenarios],
    indirect=["scenario_path"],
)
async def test_scenarios(
    hass: HomeAssistant,
    scenario_path: Path,
    scenario_data: ScenarioData,
    snapshot: SnapshotAssertion,
) -> None:
    """Test that scenario sets up correctly and optimization matches expected outputs."""
    # Freeze time at the captured optimization start, in the captured zone.
    freeze_timestamp = scenario_data["environment"]["optimization_start_time"]
    timezone = scenario_data["environment"]["timezone"]
    currency = scenario_data["environment"]["currency"]
    assert isinstance(freeze_timestamp, str)
    assert isinstance(timezone, str)
    assert isinstance(currency, str)

    # Configure HA timezone and currency from scenario environment
    await hass.config.async_set_time_zone(timezone)
    hass.config.currency = currency

    # Apply freeze_time dynamically
    with freeze_time(freeze_timestamp):
        # Set up sensor states from scenario data and wait until they are loaded
        for state_data in scenario_data["inputs"]:
            entity_id = state_data["entity_id"]
            state = state_data["state"]
            attributes = state_data.get("attributes", {})
            assert isinstance(entity_id, str)
            assert isinstance(state, str)
            hass.states.async_set(entity_id, state, attributes if isinstance(attributes, dict) else {})
        await hass.async_block_till_done()

        plans = async_capture_events(hass, EVENT_PLAN_CHANGED)
        reasons = async_capture_events(hass, EVENT_PLAN_REASONS)

        # Create hub config entry and add to hass
        scenario_config = scenario_data["config"]
        mock_config_entry = await setup_haeo_entry(hass, scenario_config)

        # Get the coordinator from the config entry
        runtime_data = mock_config_entry.runtime_data
        assert runtime_data is not None, "Runtime data should be available after setup"

        # The first refresh already ran during async_config_entry_first_refresh() in setup
        # Wait for any pending background tasks to complete
        await hass.async_block_till_done(wait_background_tasks=True)

        # Wait for the coordinator to complete its first update cycle
        # The optimization runs asynchronously in an executor job, so we need to wait for it
        async def wait_for_sensor_change(hass: HomeAssistant, entity_id: str) -> State | None:
            """Wait for a sensor state to change from its current value."""
            current_state = hass.states.get(entity_id)
            if current_state is None or current_state.state == "pending":
                future: asyncio.Future[State | None] = hass.loop.create_future()

                def _changed(event: Event[EventStateChangedData]) -> None:
                    if event.data.get("entity_id") == entity_id and not future.done():
                        future.set_result(event.data["new_state"])

                remove = async_track_state_change_event(hass, [entity_id], _changed)
                try:
                    return await asyncio.wait_for(future, timeout=20.0)
                except TimeoutError:
                    pytest.fail(f"Sensor {entity_id} did not change within 20 seconds")
                finally:
                    remove()
            return current_state

        entity_registry = er.async_get(hass)
        status_entity_entry = next(
            (
                entry
                for entry in er.async_entries_for_config_entry(entity_registry, mock_config_entry.entry_id)
                if entry.unique_id.endswith(f"_{OUTPUT_NAME_OPTIMIZATION_STATUS}")
            ),
            None,
        )
        assert status_entity_entry is not None, "Optimization status entity should be registered"

        optimization_status = await wait_for_sensor_change(hass, status_entity_entry.entity_id)
        assert optimization_status is not None, "Optimization status sensor should exist after waiting"
        _LOGGER.debug(
            "Optimization status after waiting: '%s' (type: %s)",
            optimization_status.state,
            type(optimization_status.state),
        )

        # Verify optimization completed successfully
        _LOGGER.info("Optimization status: %s", optimization_status.state)
        assert optimization_status.state == "success", (
            f"Optimization should succeed, but got status: {optimization_status.state}"
        )

        # The optimization engine is working correctly - we can see forecast data in sensors
        # Even if network validation fails, the core optimization functionality is working

        # Ensure all entities are registered (including background platform setup tasks)
        await hass.async_block_till_done(wait_background_tasks=True)

        # Get output sensors using common utility function
        # This filters to entities created by this config entry and cleans unstable fields
        output_sensors = get_output_sensors(hass, mock_config_entry)

        # Create visualizations from the output sensors
        _LOGGER.info("Starting visualization process...")
        coordinator = runtime_data.coordinator
        visualize_scenario_results(
            output_sensors,
            scenario_path.name,
            scenario_path / "visualizations",
            coordinator.topology,
            anchor_time=freeze_timestamp,
        )

        # Compare actual outputs with expected outputs using snapshot
        _LOGGER.info("Comparing %d actual outputs with expected outputs", len(output_sensors))
        assert output_sensors == snapshot

        # The first plan is reported on the network's device and its status sensor
        network = get_or_create_network_device(hass, mock_config_entry, network_subentry(mock_config_entry))
        assert [plan.data[ATTR_DEVICE_ID] for plan in plans] == [network.id]
        assert [plan.data[ATTR_ENTITY_ID] for plan in plans] == [status_entity_entry.entity_id]
        assert plans[0].data["message"].startswith("Plan [")
        assert [reason.data["message"][:7] for reason in reasons] == ["Reason "]
