"""Climate system element schema definitions.

A climate system is one heat pump or air conditioner serving one or more
zones, such as the rooms of a ducted or multi-split system. The unit draws
power from its connection and heats or cools each zone through that zone's
indoor unit. Each zone stores heat, loses it to the outdoors, and exchanges it
with the zones it shares a wall with.
"""

from typing import Annotated, Final, Literal, NotRequired, TypedDict

import numpy as np
from numpy.typing import NDArray

from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema import ConstantValue, EntityValue, NoneValue
from custom_components.haeo.core.schema.elements.element_type import ElementType
from custom_components.haeo.core.schema.field_hints import FieldHint, ListFieldHints, SectionHints
from custom_components.haeo.core.schema.sections import ConnectedCommonConfig, ConnectedCommonData

ELEMENT_TYPE = ElementType.CLIMATE

SECTION_UNIT: Final = "unit"
SECTION_OUTDOOR: Final = "outdoor"

CONF_MAX_POWER: Final = "max_power"
CONF_HEATING_COP: Final = "heating_cop"
CONF_COOLING_COP: Final = "cooling_cop"

CONF_OUTDOOR_TEMPERATURE: Final = "outdoor_temperature"
CONF_COMFORT_COST: Final = "comfort_cost"

CONF_ZONES: Final = "zones"
CONF_WALLS: Final = "walls"

# A zone's inputs
CONF_TEMPERATURE: Final = "temperature"
CONF_HEAT_CAPACITY: Final = "heat_capacity"
CONF_MIN_TEMPERATURE: Final = "min_temperature"
CONF_MAX_TEMPERATURE: Final = "max_temperature"
CONF_HEAT_LOSS: Final = "heat_loss"
CONF_MAX_OUTPUT: Final = "max_output"
CONF_FRESH_AIR: Final = "fresh_air"

# A wall's zones, by their identifiers, and its input
CONF_WALL_ZONES: Final = "zones"
CONF_CONDUCTANCE: Final = "conductance"

# The fields every zone has, in the order its card shows them
ZONE_FIELDS: Final = (
    CONF_TEMPERATURE,
    CONF_MIN_TEMPERATURE,
    CONF_MAX_TEMPERATURE,
    CONF_HEAT_CAPACITY,
    CONF_HEAT_LOSS,
    CONF_MAX_OUTPUT,
    CONF_FRESH_AIR,
)

# The zone fields a zone needs a value for
REQUIRED_ZONE_FIELDS: Final = (CONF_TEMPERATURE, CONF_HEAT_CAPACITY, CONF_HEAT_LOSS, CONF_MAX_OUTPUT)


class UnitConfig(TypedDict):
    """The outdoor unit: the power it may draw, and the heat it moves per kW when heating and when cooling."""

    max_power: EntityValue | ConstantValue
    heating_cop: NotRequired[EntityValue | ConstantValue | NoneValue]
    cooling_cop: NotRequired[EntityValue | ConstantValue | NoneValue]


class UnitData(TypedDict):
    """Loaded unit values."""

    max_power: NDArray[np.float64] | float
    heating_cop: NotRequired[NDArray[np.float64] | float]
    cooling_cop: NotRequired[NDArray[np.float64] | float]


class OutdoorConfig(TypedDict):
    """The outdoor temperature, and the cost of a zone leaving its comfort band."""

    outdoor_temperature: EntityValue | ConstantValue
    comfort_cost: EntityValue | ConstantValue


class OutdoorData(TypedDict):
    """Loaded outdoor values."""

    outdoor_temperature: NDArray[np.float64] | float
    comfort_cost: NDArray[np.float64] | float


class ZoneConfig(TypedDict):
    """A zone the system heats and cools, such as a room."""

    id: str
    name: str
    temperature: EntityValue | ConstantValue
    heat_capacity: EntityValue | ConstantValue
    heat_loss: EntityValue | ConstantValue
    max_output: EntityValue | ConstantValue
    min_temperature: NotRequired[EntityValue | ConstantValue | NoneValue]
    max_temperature: NotRequired[EntityValue | ConstantValue | NoneValue]
    fresh_air: NotRequired[EntityValue | ConstantValue | NoneValue]


class ZoneData(TypedDict):
    """A zone with its inputs loaded."""

    id: str
    name: str
    temperature: float
    heat_capacity: float
    heat_loss: float
    max_output: NDArray[np.float64] | float
    min_temperature: NotRequired[NDArray[np.float64]]
    max_temperature: NotRequired[NDArray[np.float64]]
    fresh_air: NotRequired[NDArray[np.float64] | float]


class WallConfig(TypedDict):
    """A wall two zones share, through which heat passes from the warmer to the cooler."""

    id: str
    name: str
    zones: list[str]
    conductance: EntityValue | ConstantValue


class WallData(TypedDict):
    """A wall with its input loaded."""

    id: str
    name: str
    zones: list[str]
    conductance: NDArray[np.float64] | float


class ClimateConfigSchema(ConnectedCommonConfig):
    """Climate system element configuration as stored in Home Assistant."""

    element_type: Literal[ElementType.CLIMATE]
    unit: Annotated[
        UnitConfig,
        SectionHints(
            {
                CONF_MAX_POWER: FieldHint(output_type=OutputType.POWER_LIMIT, direction="-", time_series=True),
                CONF_HEATING_COP: FieldHint(output_type=OutputType.EFFICIENCY, time_series=True, max_value=1000.0),
                CONF_COOLING_COP: FieldHint(output_type=OutputType.EFFICIENCY, time_series=True, max_value=1000.0),
            }
        ),
    ]
    outdoor: Annotated[
        OutdoorConfig,
        SectionHints(
            {
                CONF_OUTDOOR_TEMPERATURE: FieldHint(output_type=OutputType.TEMPERATURE, time_series=True),
                CONF_COMFORT_COST: FieldHint(
                    output_type=OutputType.PRICE_RATE,
                    direction="-",
                    time_series=True,
                    min_value=0.0,
                    default_mode="value",
                    default_value=1.0,
                ),
            }
        ),
    ]
    zones: Annotated[
        list[ZoneConfig],
        ListFieldHints(
            fields={
                CONF_TEMPERATURE: FieldHint(output_type=OutputType.TEMPERATURE),
                CONF_MIN_TEMPERATURE: FieldHint(output_type=OutputType.TEMPERATURE, time_series=True, boundaries=True),
                CONF_MAX_TEMPERATURE: FieldHint(output_type=OutputType.TEMPERATURE, time_series=True, boundaries=True),
                CONF_HEAT_CAPACITY: FieldHint(output_type=OutputType.HEAT_CAPACITY),
                CONF_HEAT_LOSS: FieldHint(output_type=OutputType.CONDUCTANCE),
                CONF_MAX_OUTPUT: FieldHint(output_type=OutputType.POWER_LIMIT, time_series=True),
                CONF_FRESH_AIR: FieldHint(output_type=OutputType.CONDUCTANCE, time_series=True),
            },
        ),
    ]
    walls: Annotated[
        list[WallConfig],
        ListFieldHints(fields={CONF_CONDUCTANCE: FieldHint(output_type=OutputType.CONDUCTANCE, time_series=True)}),
    ]


class ClimateConfigData(ConnectedCommonData):
    """Climate system element configuration with loaded values."""

    element_type: Literal[ElementType.CLIMATE]
    unit: UnitData
    outdoor: OutdoorData
    zones: list[ZoneData]
    walls: list[WallData]


__all__ = [
    "CONF_COMFORT_COST",
    "CONF_CONDUCTANCE",
    "CONF_COOLING_COP",
    "CONF_FRESH_AIR",
    "CONF_HEATING_COP",
    "CONF_HEAT_CAPACITY",
    "CONF_HEAT_LOSS",
    "CONF_MAX_OUTPUT",
    "CONF_MAX_POWER",
    "CONF_MAX_TEMPERATURE",
    "CONF_MIN_TEMPERATURE",
    "CONF_OUTDOOR_TEMPERATURE",
    "CONF_TEMPERATURE",
    "CONF_WALLS",
    "CONF_WALL_ZONES",
    "CONF_ZONES",
    "ELEMENT_TYPE",
    "REQUIRED_ZONE_FIELDS",
    "SECTION_OUTDOOR",
    "SECTION_UNIT",
    "ZONE_FIELDS",
    "ClimateConfigData",
    "ClimateConfigSchema",
    "OutdoorConfig",
    "OutdoorData",
    "UnitConfig",
    "UnitData",
    "WallConfig",
    "WallData",
    "ZoneConfig",
    "ZoneData",
]
