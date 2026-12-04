"""End-to-end tests for element subentry flows."""

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from importlib import import_module
from types import MappingProxyType

# The synthetic test adapter below must accept ElementAdapter's own Any-typed protocol
# methods (config: Any, **_kwargs: Any; core/adapters/registry.py) to satisfy that
# Protocol, and `_create_flow`/flow-driving helpers here call per-element step methods
# and monkeypatch async_create_entry, which a static flow base type cannot express.
from typing import Any, Literal, TypedDict  # noqa: TID251
from unittest.mock import Mock

from homeassistant.config_entries import ConfigSubentry, ConfigSubentryFlow, SubentryFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from conftest import ElementTestData
from custom_components.haeo.const import CONF_INTEGRATION_TYPE, DOMAIN, INTEGRATION_TYPE_HUB
from custom_components.haeo.core.adapters.registry import ELEMENT_TYPES
from custom_components.haeo.core.const import (
    CONF_ELEMENT_TYPE,
    CONF_HORIZON,
    CONF_NAME,
    HORIZON_PRESET_2_DAYS,
    ConnectivityLevel,
)
from custom_components.haeo.core.model import ModelElementConfig, ModelOutputName, OutputData
from custom_components.haeo.core.schema.elements import ElementType, connection, node
from custom_components.haeo.core.schema.horizon_value import as_horizon_preset_value
from custom_components.haeo.core.schema.sections import CONF_CONNECTION
from custom_components.haeo.elements import ElementOutputName, get_input_field_schema_info, get_input_fields
from custom_components.haeo.elements.input_fields import AnyInputFieldInfo
from custom_components.haeo.flows import HUB_SECTION_COMMON, get_element_flow_classes
from custom_components.haeo.flows.conftest import section_suggested_values
from custom_components.haeo.flows.connected_flow import connection_target_name

# Policy uses a multi-step menu-driven flow incompatible with the generic single-step tests
SINGLE_STEP_ELEMENT_TYPES: tuple[ElementType, ...] = tuple(et for et in ELEMENT_TYPES if et != ElementType.POLICY)

CONNECTED_ELEMENT_TYPES: tuple[ElementType, ...] = tuple(
    et
    for et in SINGLE_STEP_ELEMENT_TYPES
    if CONF_CONNECTION in import_module(f"custom_components.haeo.flows.tests.test_data.{et}").VALID_DATA[0]["config"]
)

NEVER_ENDPOINT_TYPE: ElementType = next(
    et for et, adapter in ELEMENT_TYPES.items() if adapter.connectivity == ConnectivityLevel.NEVER.value
)


def _first_required_input(element_type: ElementType) -> tuple[str, str] | None:
    """Return the section and name of the first input field a flow requires a value for."""
    input_fields = get_input_fields(element_type)
    schema_info = get_input_field_schema_info(element_type, input_fields)
    return next(
        (
            (section, field_name)
            for section, fields in input_fields.items()
            for field_name, field_info in fields.items()
            if field_info.force_required or not schema_info[section][field_name].is_optional
        ),
        None,
    )


REQUIRED_INPUTS: tuple[tuple[ElementType, str, str], ...] = tuple(
    (et, *required) for et in SINGLE_STEP_ELEMENT_TYPES if (required := _first_required_input(et)) is not None
)

ALL_ELEMENT_TYPES: tuple[ElementType, ...] = tuple(ELEMENT_TYPES)

TEST_ELEMENT_TYPE = "flow_test_element"


class FlowTestElementConfigSchema(TypedDict):
    """Schema representation for synthetic flow test elements."""

    element_type: Literal["flow_test_element"]
    name: str


class FlowTestElementConfigData(TypedDict):
    """Data representation for synthetic flow test elements."""

    element_type: Literal["flow_test_element"]
    name: str


def _create_flow(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
) -> Any:
    """Create a configured subentry flow instance for an element type."""
    flow_classes = get_element_flow_classes()
    flow_class = flow_classes[element_type]
    flow = flow_class()
    flow.hass = hass
    flow.handler = (hub_entry.entry_id, element_type)
    return flow


def _add_participant_subentry(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    name: str,
    element_type: ElementType = node.ELEMENT_TYPE,
) -> ConfigSubentry:
    """Ensure a participant subentry exists for connection endpoints."""

    for subentry in hub_entry.subentries.values():
        if subentry.data.get(CONF_NAME) == name:
            return subentry

    participant_data = MappingProxyType({CONF_ELEMENT_TYPE: element_type, CONF_NAME: name})
    subentry = ConfigSubentry(
        data=participant_data,
        subentry_type=element_type,
        title=name,
        unique_id=None,
    )
    hass.config_entries.async_add_subentry(hub_entry, subentry)
    return subentry


def _prepare_flow_context(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    config: Mapping[str, object],
) -> None:
    """Add the nodes a connection's endpoints name, so its form offers them."""

    if element_type == connection.ELEMENT_TYPE:
        endpoints = config.get(connection.SECTION_ENDPOINTS, {})
        if isinstance(endpoints, dict):
            for key in (connection.CONF_SOURCE, connection.CONF_TARGET):
                endpoint = connection_target_name(endpoints.get(key))
                if endpoint:
                    _add_participant_subentry(hass, hub_entry, endpoint)


def _inputs(element_type: ElementType, data: Mapping[str, Any]) -> dict[str, dict[str, object]]:
    """Return the input values in element data, by section."""
    return {
        section_key: {field_name: value for field_name, value in data[section_key].items() if field_name in fields}
        for section_key, fields in get_input_fields(element_type).items()
        if data.get(section_key)
    }


def _shown_inputs(
    form: SubentryFlowResult, element_type: ElementType, data: Mapping[str, Any]
) -> dict[str, dict[str, object]]:
    """Return the value a shown form opens each input in element data with, by section."""
    return {
        section_key: {
            field_name: value
            for field_name, value in section_suggested_values(form, section_key).items()
            if field_name in values
        }
        for section_key, values in _inputs(element_type, data).items()
    }


def _get_element_name(config: Mapping[str, object], element_type: ElementType) -> str:
    """Return the element name from a config dict."""
    return str(config.get(CONF_NAME, element_type.title()))


def _make_subentry(element_type: ElementType, config: Mapping[str, object]) -> ConfigSubentry:
    """Create an immutable config subentry for the provided element data."""

    data = {CONF_ELEMENT_TYPE: element_type, **deepcopy(config)}
    return ConfigSubentry(
        data=MappingProxyType(data),
        subentry_type=element_type,
        title=_get_element_name(data, element_type),
        unique_id=None,
    )


@dataclass(slots=True)
class FlowTestElementFactory:
    """Factory generating synthetic element configurations for flow tests."""

    element_type: str = TEST_ELEMENT_TYPE

    def create_config(self, *, name: str) -> dict[str, object]:
        """Return a minimal configuration for a synthetic element."""

        return {CONF_NAME: name}

    def create_subentry(self, *, name: str) -> ConfigSubentry:
        """Return a config subentry for the synthetic element."""
        return _make_subentry(
            self.element_type,  # type: ignore[arg-type]  # synthetic id is not in ElementType; cannot register without monkeypatch
            self.create_config(name=name),
        )

    def element_type_for_flow(self) -> ElementType:
        """Return the synthetic element type for flow construction."""

        return self.element_type  # type: ignore[return-value]  # synthetic id is not in ElementType enum


class FlowTestSubentryFlowHandler(ConfigSubentryFlow):
    """Mock flow handler for synthetic test element."""

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,  # noqa: ARG002 (required by ConfigSubentryFlow interface)
    ) -> SubentryFlowResult:
        """Handle user step for mock element."""
        return self.async_create_entry(title="Test", data={})

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,  # noqa: ARG002 (required by ConfigSubentryFlow interface)
    ) -> SubentryFlowResult:
        """Handle reconfigure step for mock element."""
        return self.async_update_and_abort(self._get_entry(), self._get_reconfigure_subentry(), data={})


@pytest.fixture
def flow_test_element_factory(monkeypatch: pytest.MonkeyPatch) -> FlowTestElementFactory:
    """Register and return a synthetic element factory for flow testing."""

    class FlowTestAdapter:
        """Mock adapter for synthetic test element."""

        element_type: str = TEST_ELEMENT_TYPE
        flow_class: type = FlowTestSubentryFlowHandler
        advanced: bool = False
        connectivity: str = ConnectivityLevel.ALWAYS.value

        def available(self, config: object, **_kwargs: object) -> bool:
            _ = config  # Unused but required by protocol
            return True

        def inputs(self, config: object) -> dict[str, AnyInputFieldInfo]:
            _ = config
            return {}

        def model_elements(self, config: Any) -> list[ModelElementConfig]:  # noqa: ARG002 (required by adapter protocol)
            return []

        def outputs(
            self,
            name: str,  # noqa: ARG002 (required by adapter protocol)
            model_outputs: Mapping[str, Mapping[ModelOutputName, OutputData]],  # noqa: ARG002 (required by adapter protocol)
            **_kwargs: Any,
        ) -> Mapping[str, Mapping[ElementOutputName, OutputData]]:
            return {}

    entry = FlowTestAdapter()
    monkeypatch.setitem(
        ELEMENT_TYPES,
        TEST_ELEMENT_TYPE,  # type: ignore[arg-type]  # synthetic id is not in ElementType; registry key type cannot be extended in tests
        entry,
    )
    return FlowTestElementFactory()


@pytest.fixture
def hub_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Create a configured hub entry for flow testing."""

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_INTEGRATION_TYPE: INTEGRATION_TYPE_HUB,
            HUB_SECTION_COMMON: {CONF_NAME: "Test Hub", CONF_HORIZON: as_horizon_preset_value(HORIZON_PRESET_2_DAYS)},
        },
        entry_id="test_hub_id",
    )
    entry.add_to_hass(hass)
    return entry


@pytest.mark.parametrize("element_type", SINGLE_STEP_ELEMENT_TYPES)
async def test_element_flow_user_step_success(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """Validate the happy path for adding each element type."""

    flow = _create_flow(hass, hub_entry, element_type)
    cases = element_test_data[element_type]
    assert cases.valid, f"No valid test data for {element_type}"
    user_input = deepcopy(cases.valid[0].submission)

    _prepare_flow_context(hass, hub_entry, element_type, cases.valid[0].config)

    flow.async_create_entry = Mock(
        return_value={
            "type": FlowResultType.CREATE_ENTRY,
            "title": _get_element_name(user_input, element_type),
            "data": {},
        }
    )

    result = await flow.async_step_user(user_input=None)
    assert result.get("type") == FlowResultType.FORM
    assert result.get("step_id") == "user"
    assert not result.get("errors")

    # Single-step flow: submit values directly
    result = await flow.async_step_user(user_input=user_input)

    assert result.get("errors") is None
    assert result.get("type") == FlowResultType.CREATE_ENTRY

    created_kwargs = flow.async_create_entry.call_args.kwargs
    assert created_kwargs["data"][CONF_ELEMENT_TYPE] == element_type
    assert _get_element_name(created_kwargs["data"], element_type) == _get_element_name(user_input, element_type)


@pytest.mark.parametrize("element_type", SINGLE_STEP_ELEMENT_TYPES)
async def test_element_flow_user_step_missing_name(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """Ensure missing names are rejected for all element types."""

    flow = _create_flow(hass, hub_entry, element_type)
    base_input = deepcopy(element_test_data[element_type].valid[0].submission)
    base_input[CONF_NAME] = ""

    _prepare_flow_context(hass, hub_entry, element_type, element_test_data[element_type].valid[0].config)

    result = await flow.async_step_user(user_input=base_input)
    assert result.get("type") == FlowResultType.FORM
    assert result.get("errors") == {CONF_NAME: "missing_name"}


@pytest.mark.parametrize("element_type", CONNECTED_ELEMENT_TYPES)
async def test_element_flow_rejects_endpoint_that_is_never_connected(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """Connecting to an element that is never a connection endpoint is rejected."""
    endpoint = _add_participant_subentry(hass, hub_entry, "Endpoint", NEVER_ENDPOINT_TYPE)
    user_input = deepcopy(element_test_data[element_type].valid[0].submission)
    user_input[CONF_CONNECTION] = endpoint.title

    flow = _create_flow(hass, hub_entry, element_type)
    result = await flow.async_step_user(user_input=user_input)

    assert result.get("type") == FlowResultType.FORM
    assert result.get("errors") == {CONF_CONNECTION: "invalid_endpoint"}


@pytest.mark.parametrize(("element_type", "section", "field_name"), REQUIRED_INPUTS)
async def test_element_flow_requires_a_value_for_required_inputs(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    section: str,
    field_name: str,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """Leaving a required input without a value reports an error on its section."""
    user_input = deepcopy(element_test_data[element_type].valid[0].submission)
    _prepare_flow_context(hass, hub_entry, element_type, user_input)
    user_input[section] = {**user_input[section], field_name: None}

    flow = _create_flow(hass, hub_entry, element_type)
    result = await flow.async_step_user(user_input=user_input)

    assert result.get("type") == FlowResultType.FORM
    assert result.get("errors") == {section: "required"}


@pytest.mark.parametrize("element_type", SINGLE_STEP_ELEMENT_TYPES)
async def test_element_flow_user_step_duplicate_name(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """A duplicate name re-shows the form with the submitted inputs."""

    existing_config = deepcopy(element_test_data[element_type].valid[0].config)

    _prepare_flow_context(hass, hub_entry, element_type, existing_config)

    existing_subentry = _make_subentry(element_type, existing_config)
    hass.config_entries.async_add_subentry(hub_entry, existing_subentry)

    flow = _create_flow(hass, hub_entry, element_type)

    result = await flow.async_step_user(user_input=deepcopy(element_test_data[element_type].valid[0].submission))
    assert result.get("type") == FlowResultType.FORM
    assert result.get("errors") == {CONF_NAME: "name_exists"}
    assert _shown_inputs(result, element_type, existing_config) == _inputs(element_type, existing_config)


@pytest.mark.parametrize("element_type", SINGLE_STEP_ELEMENT_TYPES)
async def test_element_flow_reconfigure_success(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """Reconfiguring opens the form with the stored inputs, and submitting them unchanged succeeds."""
    existing_config = deepcopy(element_test_data[element_type].valid[0].config)

    _prepare_flow_context(hass, hub_entry, element_type, existing_config)

    existing_subentry = _make_subentry(element_type, existing_config)
    hass.config_entries.async_add_subentry(hub_entry, existing_subentry)

    flow = _create_flow(hass, hub_entry, element_type)
    flow.context = {"subentry_id": existing_subentry.subentry_id}
    flow._get_reconfigure_subentry = Mock(return_value=existing_subentry)
    flow.async_update_and_abort = Mock(return_value={"type": FlowResultType.ABORT, "reason": "reconfigure_successful"})

    result = await flow.async_step_reconfigure(user_input=None)
    assert result.get("type") == FlowResultType.FORM
    # Some flows reuse "user" step_id for reconfigure, others use "reconfigure"
    assert result.get("step_id") in ("reconfigure", "user")
    assert _shown_inputs(result, element_type, existing_config) == _inputs(element_type, existing_config)

    reconfigure_input = deepcopy(element_test_data[element_type].valid[0].submission)

    # Single-step flow: submit values directly
    result = await flow.async_step_reconfigure(user_input=reconfigure_input)

    assert result.get("type") == FlowResultType.ABORT
    assert result.get("reason") == "reconfigure_successful"

    update_kwargs = flow.async_update_and_abort.call_args.kwargs
    assert update_kwargs["data"][CONF_ELEMENT_TYPE] == element_type


@pytest.mark.parametrize("element_type", SINGLE_STEP_ELEMENT_TYPES)
async def test_element_flow_reconfigure_rename(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """Verify reconfigure handles renaming across element types."""
    existing_config = deepcopy(element_test_data[element_type].valid[0].config)

    _prepare_flow_context(hass, hub_entry, element_type, existing_config)

    existing_subentry = _make_subentry(element_type, existing_config)
    hass.config_entries.async_add_subentry(hub_entry, existing_subentry)

    flow = _create_flow(hass, hub_entry, element_type)
    flow.context = {"subentry_id": existing_subentry.subentry_id}
    flow._get_reconfigure_subentry = Mock(return_value=existing_subentry)
    flow.async_update_and_abort = Mock(return_value={"type": FlowResultType.ABORT, "reason": "reconfigure_successful"})

    renamed_input = deepcopy(element_test_data[element_type].valid[0].submission)
    original_name = renamed_input[CONF_NAME]
    renamed_input[CONF_NAME] = f"{original_name} Updated"

    # Single-step flow: submit values directly
    result = await flow.async_step_reconfigure(user_input=renamed_input)

    assert result.get("type") == FlowResultType.ABORT
    assert result.get("reason") == "reconfigure_successful"

    update_kwargs = flow.async_update_and_abort.call_args.kwargs
    assert update_kwargs["title"] == renamed_input[CONF_NAME]


@pytest.mark.parametrize("element_type", SINGLE_STEP_ELEMENT_TYPES)
async def test_element_flow_reconfigure_missing_name(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """Ensure empty names are rejected during reconfigure flows."""

    existing_config = deepcopy(element_test_data[element_type].valid[0].config)

    _prepare_flow_context(hass, hub_entry, element_type, existing_config)

    existing_subentry = _make_subentry(element_type, existing_config)
    hass.config_entries.async_add_subentry(hub_entry, existing_subentry)

    flow = _create_flow(hass, hub_entry, element_type)
    flow.context = {"subentry_id": existing_subentry.subentry_id}
    flow._get_reconfigure_subentry = Mock(return_value=existing_subentry)

    invalid_input = deepcopy(element_test_data[element_type].valid[0].submission)
    invalid_input[CONF_NAME] = ""

    result = await flow.async_step_reconfigure(user_input=invalid_input)
    assert result.get("type") == FlowResultType.FORM
    assert result.get("errors") == {CONF_NAME: "missing_name"}


@pytest.mark.parametrize("element_type", SINGLE_STEP_ELEMENT_TYPES)
async def test_element_flow_reconfigure_duplicate_name(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    element_type: ElementType,
    element_test_data: dict[ElementType, ElementTestData],
) -> None:
    """Ensure reconfigure prevents renaming to an existing element."""

    primary_config = deepcopy(element_test_data[element_type].valid[0].config)
    secondary_case = element_test_data[element_type].valid[min(1, len(element_test_data[element_type].valid) - 1)]
    secondary_config = deepcopy(secondary_case.config)
    secondary_config[CONF_NAME] = f"{primary_config[CONF_NAME]} Secondary"

    _prepare_flow_context(hass, hub_entry, element_type, primary_config)
    _prepare_flow_context(hass, hub_entry, element_type, secondary_config)

    primary_subentry = _make_subentry(element_type, primary_config)
    hass.config_entries.async_add_subentry(hub_entry, primary_subentry)

    secondary_subentry = _make_subentry(element_type, secondary_config)
    hass.config_entries.async_add_subentry(hub_entry, secondary_subentry)

    flow = _create_flow(hass, hub_entry, element_type)
    flow.context = {"subentry_id": secondary_subentry.subentry_id}
    flow._get_reconfigure_subentry = Mock(return_value=secondary_subentry)

    duplicate_input = deepcopy(secondary_case.submission)
    duplicate_input[CONF_NAME] = primary_config[CONF_NAME]

    result = await flow.async_step_reconfigure(user_input=duplicate_input)
    assert result.get("type") == FlowResultType.FORM
    assert result.get("errors") == {CONF_NAME: "name_exists"}
