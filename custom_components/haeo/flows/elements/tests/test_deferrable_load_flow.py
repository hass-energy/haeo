"""Tests for deferrable load element config flow."""

from unittest.mock import Mock

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from conftest import add_participant
from custom_components.haeo.core.const import CONF_NAME
from custom_components.haeo.core.schema import as_connection_target, as_constant_value, as_entity_value, as_none_value
from custom_components.haeo.core.schema.elements import node
from custom_components.haeo.core.schema.elements.deferrable_load import (
    CONF_DEFICIT_PRICE,
    CONF_MAX_POWER,
    CONF_OVERAGE_PRICE,
    CONF_WINDOW_CALENDAR,
    ELEMENT_TYPE,
    SECTION_POWER,
    SECTION_PRICING,
    SECTION_SCHEDULE,
)
from custom_components.haeo.core.schema.sections import CONF_CONNECTION
from custom_components.haeo.elements import get_input_fields
from custom_components.haeo.elements.input_fields import is_number_field_info
from custom_components.haeo.flows.conftest import create_flow


def _user_input(**overrides: object) -> dict[str, object]:
    """Build sectioned deferrable load user input."""
    data: dict[str, object] = {
        CONF_NAME: "Pool Pump",
        CONF_CONNECTION: as_connection_target("TestNode"),
        SECTION_SCHEDULE: {CONF_WINDOW_CALENDAR: as_entity_value(["calendar.pool_pump"])},
        SECTION_PRICING: {CONF_DEFICIT_PRICE: as_constant_value(10.0), CONF_OVERAGE_PRICE: as_constant_value(0.0)},
        SECTION_POWER: {CONF_MAX_POWER: as_constant_value(1.5)},
    }
    data.update(overrides)
    return data


async def test_user_step_creates_entry_with_calendar(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
) -> None:
    """Submitting stores the calendar and constants as submitted."""
    add_participant(hass, hub_entry, "TestNode", node.ELEMENT_TYPE)

    flow = create_flow(hass, hub_entry, ELEMENT_TYPE)
    flow.async_create_entry = Mock(return_value={"type": FlowResultType.CREATE_ENTRY, "title": "Pool Pump", "data": {}})

    result = await flow.async_step_user(user_input=_user_input())

    assert result.get("type") == FlowResultType.CREATE_ENTRY
    data = flow.async_create_entry.call_args.kwargs["data"]
    user_input = _user_input()
    assert {section: data[section] for section in (SECTION_SCHEDULE, SECTION_PRICING, SECTION_POWER)} == {
        section: user_input[section] for section in (SECTION_SCHEDULE, SECTION_PRICING, SECTION_POWER)
    }


async def test_missing_calendar_is_an_error(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
) -> None:
    """The run window calendar is required."""
    add_participant(hass, hub_entry, "TestNode", node.ELEMENT_TYPE)

    flow = create_flow(hass, hub_entry, ELEMENT_TYPE)

    result = await flow.async_step_user(user_input=_user_input(schedule={CONF_WINDOW_CALENDAR: as_none_value()}))

    assert result.get("type") == FlowResultType.FORM
    assert result.get("errors") == {SECTION_SCHEDULE: "required"}


@pytest.mark.parametrize("field", [CONF_DEFICIT_PRICE, CONF_OVERAGE_PRICE])
def test_penalty_prices_cannot_be_negative(field: str) -> None:
    """Penalty price inputs are bounded below by zero so the optimization stays bounded."""
    field_info = get_input_fields(ELEMENT_TYPE)[SECTION_PRICING][field]

    assert is_number_field_info(field_info)
    assert field_info.entity_description.native_min_value == 0.0
