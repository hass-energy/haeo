"""Test the hub settings form shared by the options flow and the reconfigure flow."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
import json
from pathlib import Path

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
import voluptuous as vol

from custom_components.haeo.const import (
    CONF_INTEGRATION_TYPE,
    CONF_RECORD_FORECASTS,
    DOMAIN,
    INTEGRATION_TYPE_HUB,
    OUTPUT_NAME_HORIZON,
)
from custom_components.haeo.core.const import (
    CONF_ADVANCED_MODE,
    CONF_DEBOUNCE_SECONDS,
    CONF_HORIZON,
    CONF_INPUT_HOLD_SECONDS,
    CONF_NAME,
    CONF_RELAX_INFEASIBLE,
    DEFAULT_DEBOUNCE_SECONDS,
    DEFAULT_INPUT_HOLD_SECONDS,
    HORIZON_PRESET_2_DAYS,
    HORIZON_PRESET_3_DAYS,
    HORIZON_PRESET_5_DAYS,
)
from custom_components.haeo.core.schema.entity_value import as_entity_value
from custom_components.haeo.core.schema.horizon_value import (
    HorizonValue,
    as_horizon_following_value,
    as_horizon_preset_value,
)
from custom_components.haeo.flows import HUB_SECTION_ADVANCED, HUB_SECTION_COMMON
from custom_components.haeo.migrations import MIGRATION_MINOR_VERSION

TRANSLATIONS = Path(__file__).parents[2] / "translations" / "en.json"

type FlowResultDict = dict[str, object]

HORIZON_ENTITY_ID = "sensor.horizon_source"

ADVANCED_INPUT = {
    CONF_DEBOUNCE_SECONDS: 5,
    CONF_INPUT_HOLD_SECONDS: 0,
    CONF_ADVANCED_MODE: True,
    CONF_RELAX_INFEASIBLE: True,
    CONF_RECORD_FORECASTS: True,
}


def _hub_entry(hass: HomeAssistant, horizon: HorizonValue) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_INTEGRATION_TYPE: INTEGRATION_TYPE_HUB,
            HUB_SECTION_COMMON: {CONF_NAME: "Test Hub", CONF_HORIZON: horizon},
            HUB_SECTION_ADVANCED: {CONF_DEBOUNCE_SECONDS: DEFAULT_DEBOUNCE_SECONDS},
        },
    )
    entry.add_to_hass(hass)
    # Marked loaded so saving the settings leaves reloading to the (absent) update listener
    entry.mock_state(hass, ConfigEntryState.LOADED)
    entry.runtime_data = None
    return entry


def _set_haeo_forecast_sensor(hass: HomeAssistant, entity_id: str = HORIZON_ENTITY_ID) -> None:
    """Set a sensor reporting a HAEO-format forecast usable as a horizon."""
    hass.states.async_set(
        entity_id,
        "0",
        {
            "unit_of_measurement": "kW",
            "forecast": [
                {"time": "2025-01-01T12:00:00+00:00", "value": 0},
                {"time": "2025-01-01T12:30:00+00:00", "value": 0},
            ],
        },
    )


def _section_schema(result: FlowResultDict, section: str) -> vol.Schema:
    data_schema = result["data_schema"]
    assert isinstance(data_schema, vol.Schema)
    section_map = {marker.schema: section for marker, section in data_schema.schema.items()}
    return section_map[section].schema


def _common_schema(result: FlowResultDict) -> vol.Schema:
    return _section_schema(result, HUB_SECTION_COMMON)


def _assert_rejected(result: FlowResultDict, error: str) -> None:
    """Check the form is shown again with the horizon field given the error to show, in words."""
    assert result["errors"] == {CONF_HORIZON: error}
    [(horizon_key, selector)] = _common_schema(result).schema.items()
    texts = json.loads(TRANSLATIONS.read_text())
    assert selector.config["rejected"] == {
        "value": horizon_key.description["suggested_value"],
        "error": texts["options"]["error"][error],
    }


def _flow_id(result: FlowResultDict) -> str:
    flow_id = result["flow_id"]
    assert isinstance(flow_id, str)
    return flow_id


@dataclass(frozen=True)
class HubSettingsFlow:
    """A flow that edits the hub settings: how to start it and how it finishes."""

    start: Callable[[HomeAssistant, MockConfigEntry], Awaitable[FlowResultDict]]
    configure: Callable[[HomeAssistant, str, dict[str, object]], Awaitable[FlowResultDict]]
    step_id: str
    finished: FlowResultType


async def _start_options(hass: HomeAssistant, entry: MockConfigEntry) -> FlowResultDict:
    return await hass.config_entries.options.async_init(entry.entry_id)  # type: ignore[return-value]  # HA returns ConfigFlowResult; tests index as dict[str, object]


async def _configure_options(hass: HomeAssistant, flow_id: str, user_input: dict[str, object]) -> FlowResultDict:
    return await hass.config_entries.options.async_configure(flow_id, user_input=user_input)  # type: ignore[return-value]  # HA returns ConfigFlowResult; tests index as dict[str, object]


async def _start_reconfigure(hass: HomeAssistant, entry: MockConfigEntry) -> FlowResultDict:
    return await entry.start_reconfigure_flow(hass)  # type: ignore[return-value]  # HA returns ConfigFlowResult; tests index as dict[str, object]


async def _configure_reconfigure(hass: HomeAssistant, flow_id: str, user_input: dict[str, object]) -> FlowResultDict:
    return await hass.config_entries.flow.async_configure(flow_id, user_input=user_input)  # type: ignore[return-value]  # HA returns ConfigFlowResult; tests index as dict[str, object]


OPTIONS_FLOW = HubSettingsFlow(_start_options, _configure_options, "init", FlowResultType.CREATE_ENTRY)
RECONFIGURE_FLOW = HubSettingsFlow(_start_reconfigure, _configure_reconfigure, "reconfigure", FlowResultType.ABORT)


@pytest.fixture(params=[OPTIONS_FLOW, RECONFIGURE_FLOW], ids=["options", "reconfigure"])
def settings_flow(request: pytest.FixtureRequest) -> HubSettingsFlow:
    """Each flow that edits the hub settings."""
    flow: HubSettingsFlow = request.param
    return flow


async def _submit(
    hass: HomeAssistant, flow: HubSettingsFlow, entry: MockConfigEntry, horizon: object
) -> FlowResultDict:
    result = await flow.start(hass, entry)
    return await flow.configure(
        hass,
        _flow_id(result),
        {HUB_SECTION_COMMON: {CONF_HORIZON: horizon}, HUB_SECTION_ADVANCED: ADVANCED_INPUT},
    )


@pytest.mark.parametrize(
    "horizon",
    [
        pytest.param(as_horizon_preset_value(HORIZON_PRESET_3_DAYS), id="preset"),
        pytest.param(as_horizon_following_value([], longest_days=14), id="follow"),
        pytest.param(as_entity_value([HORIZON_ENTITY_ID]), id="entity"),
    ],
)
async def test_hub_settings_default_to_current_horizon(
    hass: HomeAssistant, settings_flow: HubSettingsFlow, horizon: HorizonValue
) -> None:
    """The hub settings form defaults the horizon to the hub's current horizon."""
    entry = _hub_entry(hass, horizon)

    result = await settings_flow.start(hass, entry)

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == settings_flow.step_id
    schema_keys = {vol_key.schema: vol_key for vol_key in _common_schema(result).schema}
    assert schema_keys[CONF_HORIZON].default() == horizon


@pytest.mark.parametrize(
    "horizon",
    [
        pytest.param(as_horizon_preset_value(HORIZON_PRESET_3_DAYS), id="preset"),
        pytest.param(as_horizon_following_value([], longest_days=14), id="follow"),
        pytest.param(as_entity_value([HORIZON_ENTITY_ID]), id="entity"),
    ],
)
async def test_hub_settings_save_horizon_and_advanced_settings(
    hass: HomeAssistant, settings_flow: HubSettingsFlow, horizon: HorizonValue
) -> None:
    """Saving the hub settings stores the chosen horizon and the advanced settings."""
    _set_haeo_forecast_sensor(hass)
    entry = _hub_entry(hass, as_horizon_preset_value(HORIZON_PRESET_5_DAYS))

    result = await _submit(hass, settings_flow, entry, horizon)

    assert result["type"] == settings_flow.finished
    assert entry.data[HUB_SECTION_COMMON] == {CONF_NAME: "Test Hub", CONF_HORIZON: horizon}
    assert entry.data[HUB_SECTION_ADVANCED] == {
        CONF_DEBOUNCE_SECONDS: 5,
        CONF_INPUT_HOLD_SECONDS: 0,
        CONF_ADVANCED_MODE: True,
        CONF_RELAX_INFEASIBLE: True,
    }
    assert entry.data[CONF_RECORD_FORECASTS] is True


@pytest.mark.parametrize(
    ("advanced", "expected_default"),
    [
        pytest.param({CONF_DEBOUNCE_SECONDS: DEFAULT_DEBOUNCE_SECONDS}, DEFAULT_INPUT_HOLD_SECONDS, id="unset"),
        pytest.param({CONF_INPUT_HOLD_SECONDS: 120}, 120, id="set"),
    ],
)
async def test_hub_settings_default_to_current_input_hold(
    hass: HomeAssistant, settings_flow: HubSettingsFlow, advanced: dict[str, object], expected_default: int
) -> None:
    """The hub settings form defaults the input hold to the hub's setting, or to the default for a hub without one."""
    entry = _hub_entry(hass, as_horizon_preset_value(HORIZON_PRESET_3_DAYS))
    hass.config_entries.async_update_entry(entry, data={**entry.data, HUB_SECTION_ADVANCED: advanced})

    result = await settings_flow.start(hass, entry)

    schema_keys = {vol_key.schema: vol_key for vol_key in _section_schema(result, HUB_SECTION_ADVANCED).schema}
    assert schema_keys[CONF_INPUT_HOLD_SECONDS].default() == expected_default


async def test_hub_settings_need_a_horizon_sensor(hass: HomeAssistant, settings_flow: HubSettingsFlow) -> None:
    """Choosing the forecast sensor without picking one shows the form again, as it was filled in."""
    entry = _hub_entry(hass, as_horizon_preset_value(HORIZON_PRESET_5_DAYS))

    result = await _submit(hass, settings_flow, entry, as_entity_value([]))

    _assert_rejected(result, "horizon_missing")
    [horizon_key] = _common_schema(result).schema
    assert horizon_key.description == {"suggested_value": as_entity_value([])}


async def test_hub_settings_need_an_end_or_a_limit(hass: HomeAssistant, settings_flow: HubSettingsFlow) -> None:
    """A plan that follows nothing and has no limit shows the form again with an error."""
    entry = _hub_entry(hass, as_horizon_preset_value(HORIZON_PRESET_5_DAYS))

    result = await _submit(hass, settings_flow, entry, as_horizon_following_value([], longest_days=None))

    _assert_rejected(result, "horizon_endless")


async def test_hub_settings_reject_invalid_horizon_entity(hass: HomeAssistant, settings_flow: HubSettingsFlow) -> None:
    """A horizon entity without a HAEO forecast shows the form again and keeps the old horizon."""
    hass.states.async_set(HORIZON_ENTITY_ID, "12")
    entry = _hub_entry(hass, as_horizon_preset_value(HORIZON_PRESET_5_DAYS))

    result = await _submit(hass, settings_flow, entry, as_entity_value([HORIZON_ENTITY_ID]))

    assert result["type"] == FlowResultType.FORM
    _assert_rejected(result, "horizon_entity_invalid")
    assert entry.data[HUB_SECTION_COMMON][CONF_HORIZON] == as_horizon_preset_value(HORIZON_PRESET_5_DAYS)


@pytest.mark.parametrize("unique_key", [OUTPUT_NAME_HORIZON, "battery_power"], ids=["horizon_sensor", "output_sensor"])
async def test_hub_settings_reject_this_hubs_sensors(
    hass: HomeAssistant, settings_flow: HubSettingsFlow, unique_key: str
) -> None:
    """A sensor belonging to the hub cannot set its horizon, because it is computed on that horizon."""
    entry = _hub_entry(hass, as_horizon_preset_value(HORIZON_PRESET_5_DAYS))
    own_sensor = (
        er.async_get(hass)
        .async_get_or_create("sensor", DOMAIN, f"{entry.entry_id}_{unique_key}", config_entry=entry)
        .entity_id
    )
    _set_haeo_forecast_sensor(hass, own_sensor)

    result = await _submit(hass, settings_flow, entry, as_entity_value([own_sensor]))

    assert result["type"] == FlowResultType.FORM
    _assert_rejected(result, "horizon_entity_from_this_hub")


async def test_hub_settings_accept_another_hubs_horizon_sensor(
    hass: HomeAssistant, settings_flow: HubSettingsFlow
) -> None:
    """Another hub's horizon sensor, whose forecast points carry only times, can set the horizon."""
    entry = _hub_entry(hass, as_horizon_preset_value(HORIZON_PRESET_5_DAYS))
    hass.states.async_set(
        HORIZON_ENTITY_ID,
        "2025-01-01T12:00:00+00:00",
        {"forecast": [{"time": "2025-01-01T12:00:00+00:00"}, {"time": "2025-01-01T13:00:00+00:00"}]},
    )

    result = await _submit(hass, settings_flow, entry, as_entity_value([HORIZON_ENTITY_ID]))

    assert result["type"] == settings_flow.finished
    assert entry.data[HUB_SECTION_COMMON][CONF_HORIZON] == as_entity_value([HORIZON_ENTITY_ID])


async def test_reconfigure_flow_finishes_with_reconfigure_successful(hass: HomeAssistant) -> None:
    """The reconfigure flow aborts with the reconfigure_successful reason once the settings are saved."""
    entry = _hub_entry(hass, as_horizon_preset_value(HORIZON_PRESET_5_DAYS))
    result = await _submit(hass, RECONFIGURE_FLOW, entry, as_horizon_preset_value(HORIZON_PRESET_3_DAYS))

    assert result["reason"] == "reconfigure_successful"


@pytest.mark.parametrize(
    ("initial_horizon", "set_up", "initial_state"),
    [
        pytest.param(as_horizon_preset_value(HORIZON_PRESET_2_DAYS), True, ConfigEntryState.LOADED, id="loaded"),
        pytest.param(as_entity_value([HORIZON_ENTITY_ID]), True, ConfigEntryState.SETUP_RETRY, id="setup_failed"),
        pytest.param(
            as_horizon_preset_value(HORIZON_PRESET_2_DAYS), False, ConfigEntryState.NOT_LOADED, id="not_loaded"
        ),
    ],
)
async def test_reconfigure_reloads_the_hub_once_with_the_new_settings(
    hass: HomeAssistant,
    monkeypatch: pytest.MonkeyPatch,
    initial_horizon: HorizonValue,
    set_up: bool,
    initial_state: ConfigEntryState,
) -> None:
    """Reconfiguring reloads the hub exactly once, whether or not it had set up, and the new horizon is live."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        minor_version=MIGRATION_MINOR_VERSION,
        data={
            CONF_INTEGRATION_TYPE: INTEGRATION_TYPE_HUB,
            HUB_SECTION_COMMON: {CONF_NAME: "Test Hub", CONF_HORIZON: initial_horizon},
            HUB_SECTION_ADVANCED: {},
        },
    )
    entry.add_to_hass(hass)
    if set_up:
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is initial_state

    reloads: list[str] = []
    reload = hass.config_entries.async_reload

    async def counting_reload(entry_id: str) -> bool:
        reloads.append(entry_id)
        return await reload(entry_id)

    monkeypatch.setattr(hass.config_entries, "async_reload", counting_reload)

    result = await _submit(hass, RECONFIGURE_FLOW, entry, as_horizon_preset_value(HORIZON_PRESET_3_DAYS))
    await hass.async_block_till_done()

    assert result["reason"] == "reconfigure_successful"
    assert reloads == [entry.entry_id]
    assert entry.state is ConfigEntryState.LOADED
    timestamps = entry.runtime_data.horizon_manager.get_forecast_timestamps()
    assert timestamps[-1] - timestamps[0] > 2 * 24 * 3600
