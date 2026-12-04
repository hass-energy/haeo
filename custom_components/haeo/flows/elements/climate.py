"""Climate system element configuration flows."""

from collections.abc import Mapping, Sequence
from typing import ClassVar, Final

import voluptuous as vol

from custom_components.haeo.core.schema.elements.climate import (
    CONF_COMFORT_COST,
    CONF_CONDUCTANCE,
    CONF_COOLING_COP,
    CONF_HEATING_COP,
    CONF_MAX_POWER,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_WALL_ZONES,
    CONF_WALLS,
    CONF_ZONES,
    ELEMENT_TYPE,
    REQUIRED_ZONE_FIELDS,
    SECTION_OUTDOOR,
    SECTION_UNIT,
    ZONE_FIELDS,
)
from custom_components.haeo.core.schema.item_id import item_name_problem
from custom_components.haeo.elements import get_list_item_fields
from custom_components.haeo.flows.climate_zones_selector import ClimateZonesSelector
from custom_components.haeo.flows.connected_flow import ConnectedElementSubentryFlow
from custom_components.haeo.flows.element_flow import build_inclusion_map, keep_stored_entities
from custom_components.haeo.flows.field_schema import (
    SectionDefinition,
    SelectorContext,
    as_mapping,
    build_input_selector,
    has_input_value,
)
from custom_components.haeo.flows.sectioned_flow import FieldEntries

# The form field holding the zones and the walls between them
CONF_LAYOUT: Final = "layout"


def _items(data: Mapping[str, object] | None, key: str) -> list[Mapping[str, object]]:
    """Return the items a config stores under a list key, or none."""
    items = (data or {}).get(key)
    return [as_mapping(item) for item in items] if isinstance(items, list) else []


class ClimateSubentryFlowHandler(ConnectedElementSubentryFlow):
    """Handle climate system configuration flows.

    The unit's settings are sections of inputs, and its zones and the walls
    between them are one field below them.
    """

    element_type = ELEMENT_TYPE

    sections: ClassVar[tuple[SectionDefinition, ...]] = (
        SectionDefinition(
            key=SECTION_UNIT, fields=(CONF_MAX_POWER, CONF_HEATING_COP, CONF_COOLING_COP), collapsed=False
        ),
        SectionDefinition(key=SECTION_OUTDOOR, fields=(CONF_OUTDOOR_TEMPERATURE, CONF_COMFORT_COST), collapsed=False),
    )

    def _trailing_entries(self, subentry_data: Mapping[str, object] | None, context: SelectorContext) -> FieldEntries:
        """Return the zones and walls, each zone field and wall edited with an input element.

        The entities the stored zones and walls name stay offered.
        """
        zone_fields = get_list_item_fields(ELEMENT_TYPE, CONF_ZONES)
        zone_entities = keep_stored_entities(
            build_inclusion_map(zone_fields, context.entity_metadata), _items(subentry_data, CONF_ZONES)
        )
        wall_fields = get_list_item_fields(ELEMENT_TYPE, CONF_WALLS)
        wall_entities = keep_stored_entities(
            build_inclusion_map(wall_fields, context.entity_metadata), _items(subentry_data, CONF_WALLS)
        )
        return {
            CONF_LAYOUT: (
                vol.Required(CONF_LAYOUT),
                ClimateZonesSelector(
                    {
                        "zone_fields": {
                            field: build_input_selector(
                                zone_fields[field],
                                kinds=("entity", "constant")
                                if field in REQUIRED_ZONE_FIELDS
                                else ("entity", "constant", "none"),
                                entities=zone_entities.get(field),
                                context=context,
                            ).config
                            for field in ZONE_FIELDS
                        },
                        "required_zone_fields": list(REQUIRED_ZONE_FIELDS),
                        "wall": build_input_selector(
                            wall_fields[CONF_CONDUCTANCE],
                            kinds=("entity", "constant"),
                            entities=wall_entities.get(CONF_CONDUCTANCE),
                            context=context,
                        ).config,
                    }
                ),
            )
        }

    def _top_level_defaults(self, subentry_data: Mapping[str, object] | None) -> dict[str, object]:
        """Return the connection, and the stored zones and walls, or none for a new system."""
        return {
            **super()._top_level_defaults(subentry_data),
            CONF_LAYOUT: {
                CONF_ZONES: _items(subentry_data, CONF_ZONES),
                CONF_WALLS: _items(subentry_data, CONF_WALLS),
            },
        }

    def _validate_fields(self, user_input: Mapping[str, object], errors: dict[str, str]) -> None:
        """Require a zone, names of their own, a value for every field a zone needs, and walls between two zones."""
        super()._validate_fields(user_input, errors)
        layout = as_mapping(user_input.get(CONF_LAYOUT))
        zones = _items(layout, CONF_ZONES)
        walls = _items(layout, CONF_WALLS)
        if not zones:
            errors[CONF_LAYOUT] = "zone_required"
        elif item_name_problem([*zones, *walls]) is not None:
            errors[CONF_LAYOUT] = "zone_name_problem"
        elif any(not has_input_value(zone.get(field)) for zone in zones for field in REQUIRED_ZONE_FIELDS):
            errors[CONF_LAYOUT] = "zone_value_required"
        elif any(not has_input_value(wall.get(CONF_CONDUCTANCE)) for wall in walls):
            errors[CONF_LAYOUT] = "wall_value_required"
        elif len({frozenset(_wall_zones(wall)) for wall in walls}) != len(walls):
            errors[CONF_LAYOUT] = "wall_exists"

    def _config_fields(
        self, user_input: Mapping[str, object], sections: Mapping[str, Mapping[str, object]]
    ) -> dict[str, object]:
        """Return the connection, and the zones and walls as the selector reports them."""
        layout = as_mapping(user_input.get(CONF_LAYOUT))
        return {
            **super()._config_fields(user_input, sections),
            CONF_ZONES: list(_items(layout, CONF_ZONES)),
            CONF_WALLS: list(_items(layout, CONF_WALLS)),
        }


def _wall_zones(wall: Mapping[str, object]) -> Sequence[object]:
    """Return the zones a wall joins."""
    zones = wall.get(CONF_WALL_ZONES)
    return zones if isinstance(zones, list) else []
