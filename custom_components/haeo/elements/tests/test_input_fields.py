"""Tests for input field localization."""

from custom_components.haeo.core.schema.elements.grid import CONF_PRICE_SOURCE_TARGET, CONF_PRICE_TARGET_SOURCE, SECTION_PRICING
from custom_components.haeo.core.schema.elements.grid import ELEMENT_TYPE as GRID_TYPE
from custom_components.haeo.core.schema.elements.buffer import (
    CONF_LEVEL,
    CONF_SHORTFALL_COST,
    SECTION_REQUIREMENT,
)
from custom_components.haeo.core.schema.elements.buffer import ELEMENT_TYPE as BUFFER_TYPE
from custom_components.haeo.core.schema.elements.buffer import SECTION_PRICING as BUFFER_SECTION_PRICING
import pytest

from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.ev import CONF_CONNECTED, SECTION_CHARGING
from custom_components.haeo.core.schema.elements.ev import ELEMENT_TYPE as EV_TYPE
from custom_components.haeo.core.schema.elements.solar import ELEMENT_TYPE as SOLAR_TYPE
from custom_components.haeo.elements import get_input_fields, iter_input_field_paths
from custom_components.haeo.elements.input_fields import (
    is_number_field_info,
    is_switch_field_info,
    list_item_key,
    list_item_placeholders,
    localize_input_field,
    localize_input_fields,
)


def test_localize_input_fields_replaces_currency_placeholder() -> None:
    """Monetary units take the currency symbol and every other field is returned unchanged."""
    fields = get_input_fields(BUFFER_TYPE)

    localized = localize_input_fields(fields, "€")

    cost = localized[BUFFER_SECTION_PRICING][CONF_SHORTFALL_COST]
    assert is_number_field_info(cost)
    assert cost.entity_description.native_unit_of_measurement == "€/kWh/h"
    assert localized[SECTION_REQUIREMENT][CONF_LEVEL] is fields[SECTION_REQUIREMENT][CONF_LEVEL]


def test_localize_input_field_leaves_switch_fields_unchanged() -> None:
    """Switch fields have no unit and pass through as the same object."""
    switch_field = next(info for section in get_input_fields(SOLAR_TYPE).values() for info in section.values() if is_switch_field_info(info))

    assert localize_input_field(switch_field, "€") is switch_field


def test_localize_input_fields_shows_prices_per_kwh() -> None:
    """Price inputs show a per-kWh unit in the currency symbol."""
    localized = localize_input_fields(get_input_fields(GRID_TYPE), "£")

    for field_name in (CONF_PRICE_SOURCE_TARGET, CONF_PRICE_TARGET_SOURCE):
        price = localized[SECTION_PRICING][field_name]
        assert is_number_field_info(price)
        assert price.entity_description.native_unit_of_measurement == "£/kWh"


def test_ev_plugged_in_is_a_switch() -> None:
    """Whether an EV is plugged in is an on/off reading for now, so it shows as a switch."""
    connected = get_input_fields(EV_TYPE)[SECTION_CHARGING][CONF_CONNECTED]

    assert is_switch_field_info(connected)
    assert not connected.time_series


@pytest.mark.parametrize("element_type", [EV_TYPE, ElementType.DEFERRABLE_LOAD])
def test_availability_inputs_are_switches(element_type: ElementType) -> None:
    """Each availability input is on or off in each period, so it shows as a switch."""
    availability = [info for _path, info in iter_input_field_paths(get_input_fields(element_type)) if info.output_type is OutputType.AVAILABILITY]

    assert availability
    assert all(is_switch_field_info(info) for info in availability)


def test_list_item_key_and_name_come_from_the_item_a_path_leads_to() -> None:
    """A list item field is keyed by its item's identifier and named by its item's name."""
    data = {"rules": [{"id": "a", "name": "Wear"}, {"id": "b", "name": "Export"}]}

    assert list_item_key(data, ("rules", "1", "price")) == "rules.b.price"
    assert list_item_placeholders(data, ("rules", "1", "price")) == {"item_name": "Export"}
    assert list_item_placeholders(data, ("pricing", "price")) == {}


@pytest.mark.parametrize("data", [{"rules": "not a list"}, {"rules": ["not an item"]}])
def test_a_path_to_no_list_item_is_an_error(data: dict[str, object]) -> None:
    """A list item field's path must lead to a list item."""
    with pytest.raises(TypeError):
        list_item_key(data, ("rules", "0", "price"))
