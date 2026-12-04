"""The selector behind a climate system's zones and the walls between them.

Home Assistant renders a selector of type ``haeo_climate_zones`` as the
``ha-selector-haeo_climate_zones`` element from HAEO's selector bundle. The
element shows each zone as a card holding its inputs, each with the input
element, and the walls as a grid of the zones against each other: a wall two
zones share is a cell holding its conductance, and an empty cell adds one.
"""

from collections.abc import Iterator, Mapping
from typing import TypedDict

from homeassistant.helpers.selector import Selector
import voluptuous as vol

from custom_components.haeo.core.const import CONF_NAME
from custom_components.haeo.core.schema import SchemaValue
from custom_components.haeo.core.schema.elements.climate import (
    CONF_CONDUCTANCE,
    CONF_WALL_ZONES,
    CONF_WALLS,
    CONF_ZONES,
    ZONE_FIELDS,
)
from custom_components.haeo.core.schema.item_id import CONF_ITEM_ID
from custom_components.haeo.flows.input_selector import InputSelector, InputSelectorConfig

CLIMATE_ZONES_SELECTOR_TYPE = "haeo_climate_zones"

# Translation key of the element's labels, under selector.<key>.options
CLIMATE_ZONES_TRANSLATION_KEY = "climate_zones"

# The element's text: each zone field's label, the walls heading, and accessible labels,
# with the placeholders the element fills in
CLIMATE_ZONES_STRINGS: dict[str, tuple[str, ...]] = {
    **dict.fromkeys(ZONE_FIELDS, ()),
    "add_wall": ("zone", "other"),
    "add_zone": (),
    "new_zone": (),
    "remove_wall": ("wall",),
    "remove_zone": ("zone",),
    "wall_conductance": ("wall",),
    "walls": (),
    "zone_name": ("zone",),
}


class ClimateZonesSelectorConfig(TypedDict):
    """What the zones element offers: each zone field's input, which of them a zone needs, and a wall's input."""

    zone_fields: dict[str, InputSelectorConfig]
    required_zone_fields: list[str]
    wall: InputSelectorConfig


class ClimateZoneValue(TypedDict):
    """A zone as the element reports it and HAEO stores it, with one value for each zone field."""

    id: str
    name: str
    temperature: SchemaValue
    heat_capacity: SchemaValue
    heat_loss: SchemaValue
    max_output: SchemaValue
    min_temperature: SchemaValue
    max_temperature: SchemaValue
    fresh_air: SchemaValue


class ClimateWallValue(TypedDict):
    """A wall as the element reports it and HAEO stores it: the two zones it joins, by identifier."""

    id: str
    name: str
    zones: list[str]
    conductance: SchemaValue


class ClimateZones(TypedDict):
    """A climate system's zones and walls, as the element reports them and HAEO stores them."""

    zones: list[ClimateZoneValue]
    walls: list[ClimateWallValue]


_NONE: SchemaValue = {"type": "none"}


class ClimateZonesSelector(Selector[ClimateZonesSelectorConfig]):
    """Select a climate system's zones and the walls they share."""

    selector_type = CLIMATE_ZONES_SELECTOR_TYPE

    CONFIG_SCHEMA = vol.Schema(
        {
            vol.Required("zone_fields"): {vol.In(list(ZONE_FIELDS)): dict},
            vol.Required("required_zone_fields"): [vol.In(list(ZONE_FIELDS))],
            vol.Required("wall"): dict,
        }
    )

    def __call__(self, data: object) -> ClimateZones:
        """Validate each zone's inputs and each wall's zones and input; names are the flow's to check."""
        if not isinstance(data, Mapping):
            msg = "Expected zones and walls"
            raise vol.Invalid(msg)
        zones_data = data.get(CONF_ZONES)
        walls_data = data.get(CONF_WALLS, [])
        if not isinstance(zones_data, list) or not isinstance(walls_data, list):
            msg = "Expected a list of zones and a list of walls"
            raise vol.Invalid(msg)
        zones = [self._zone(zone) for zone in zones_data]
        zone_ids = [zone["id"] for zone in zones]
        return {CONF_ZONES: zones, CONF_WALLS: [self._wall(wall, zone_ids) for wall in walls_data]}

    def _zone(self, zone: object) -> ClimateZoneValue:
        """Validate a zone's identifier, name, and every zone field's value."""
        if not isinstance(zone, Mapping):
            msg = "Expected a zone"
            raise vol.Invalid(msg)
        fields = self.config["zone_fields"]
        values = {field: InputSelector(fields[field])(zone.get(field, _NONE)) for field in ZONE_FIELDS}
        return {
            "id": _item_id(zone),
            "name": str(zone.get(CONF_NAME, "")).strip(),
            "temperature": values["temperature"],
            "heat_capacity": values["heat_capacity"],
            "heat_loss": values["heat_loss"],
            "max_output": values["max_output"],
            "min_temperature": values["min_temperature"],
            "max_temperature": values["max_temperature"],
            "fresh_air": values["fresh_air"],
        }

    def _wall(self, wall: object, zone_ids: list[str]) -> ClimateWallValue:
        """Validate a wall's identifier, name, the two different zones it joins, and its conductance."""
        if not isinstance(wall, Mapping):
            msg = "Expected a wall"
            raise vol.Invalid(msg)
        joined = wall.get(CONF_WALL_ZONES)
        if not isinstance(joined, list) or len(joined) != 2 or joined[0] == joined[1]:  # noqa: PLR2004
            msg = "A wall joins two different zones"
            raise vol.Invalid(msg)
        return {
            "id": _item_id(wall),
            "name": str(wall.get(CONF_NAME, "")).strip(),
            "zones": [vol.In(zone_ids)(zone_id) for zone_id in joined],
            "conductance": InputSelector(self.config["wall"])(wall.get(CONF_CONDUCTANCE, _NONE)),
        }

    @staticmethod
    def translation_strings() -> Iterator[tuple[tuple[str, ...], tuple[str, ...]]]:
        """Yield the path of every label the element gives its controls, with the placeholders it fills in."""
        for key, placeholders in CLIMATE_ZONES_STRINGS.items():
            yield ("selector", CLIMATE_ZONES_TRANSLATION_KEY, "options", key), placeholders


def _item_id(item: Mapping[str, object]) -> str:
    """Return an item's identifier, which the element gives it when it is added."""
    return vol.All(str, vol.Length(min=1))(item.get(CONF_ITEM_ID))


__all__ = [
    "CLIMATE_ZONES_SELECTOR_TYPE",
    "CLIMATE_ZONES_STRINGS",
    "CLIMATE_ZONES_TRANSLATION_KEY",
    "ClimateWallValue",
    "ClimateZoneValue",
    "ClimateZones",
    "ClimateZonesSelector",
    "ClimateZonesSelectorConfig",
]
