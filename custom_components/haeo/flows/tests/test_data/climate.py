"""Test data and validation for climate system flow configuration."""

from custom_components.haeo.core.const import CONF_NAME
from custom_components.haeo.core.schema import as_connection_target, as_constant_value, as_entity_value
from custom_components.haeo.core.schema.elements.climate import (
    CONF_COMFORT_COST,
    CONF_COOLING_COP,
    CONF_HEATING_COP,
    CONF_MAX_POWER,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_WALLS,
    CONF_ZONES,
    SECTION_OUTDOOR,
    SECTION_UNIT,
)
from custom_components.haeo.core.schema.sections import CONF_CONNECTION
from custom_components.haeo.flows.elements.climate import CONF_LAYOUT

ZONES = [
    {
        "id": "lounge",
        CONF_NAME: "Lounge",
        "temperature": as_entity_value(["sensor.lounge_temperature"]),
        "heat_capacity": as_constant_value(2.0),
        "heat_loss": as_constant_value(0.15),
        "max_output": as_constant_value(3.5),
        "min_temperature": as_constant_value(20.0),
        "max_temperature": as_constant_value(25.0),
        "fresh_air": {"type": "none"},
    },
    {
        "id": "bedroom",
        CONF_NAME: "Bedroom",
        "temperature": as_entity_value(["sensor.bedroom_temperature"]),
        "heat_capacity": as_constant_value(1.5),
        "heat_loss": as_constant_value(0.1),
        "max_output": as_constant_value(2.5),
        "min_temperature": as_constant_value(19.0),
        "max_temperature": as_constant_value(24.0),
        "fresh_air": as_constant_value(0.2),
    },
]

WALLS = [
    {"id": "wall", CONF_NAME: "Lounge - Bedroom", "zones": ["lounge", "bedroom"], "conductance": as_constant_value(0.3)}
]

UNIT = {
    CONF_MAX_POWER: as_constant_value(2.5),
    CONF_HEATING_COP: as_constant_value(350.0),
    CONF_COOLING_COP: as_constant_value(300.0),
}

OUTDOOR = {
    CONF_OUTDOOR_TEMPERATURE: as_entity_value(["sensor.outdoor_temperature"]),
    CONF_COMFORT_COST: as_constant_value(1.0),
}

# Each config is what the system's subentry stores, and each user input what its form submits for it
VALID_DATA = [
    {
        "description": "Two zones sharing a wall",
        "config": {
            CONF_NAME: "Air conditioner",
            CONF_CONNECTION: as_connection_target("main_bus"),
            SECTION_UNIT: UNIT,
            SECTION_OUTDOOR: OUTDOOR,
            CONF_ZONES: ZONES,
            CONF_WALLS: WALLS,
        },
        "user_input": {
            CONF_NAME: "Air conditioner",
            CONF_CONNECTION: as_connection_target("main_bus"),
            SECTION_UNIT: UNIT,
            SECTION_OUTDOOR: OUTDOOR,
            CONF_LAYOUT: {CONF_ZONES: ZONES, CONF_WALLS: WALLS},
        },
    },
]

INVALID_DATA: list[dict[str, object]] = []
