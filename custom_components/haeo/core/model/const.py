"""Constants for HAEO energy modeling."""

from enum import StrEnum, auto
from typing import Final


class OutputType(StrEnum):
    """Output type categories for sensors and input fields.

    These values categorize model outputs and input fields by physical meaning,
    enabling automatic unit specification lookup for entity filtering.

    Power types:
        POWER: Active power (kW)
        POWER_FLOW: Directional power flow between elements (kW)
        POWER_LIMIT: Maximum power constraints (kW)

    Energy types:
        ENERGY: Energy quantity (kWh)

    Percentage types:
        SOC: State of charge ratio (0-1, displayed as %)
        EFFICIENCY: Efficiency ratio (0-1, displayed as %)

    Monetary types:
        PRICE: Price per energy unit ($/kWh, €/kWh, etc.)
        PRICE_RATE: Price rate per energy unit per hour ($/kWh/h) for holding costs
        COST: Total cost in currency units

    Other types:
        STATUS: Boolean or categorical status
        AVAILABILITY: Binary availability schedule (0-1)
        DISTANCE: Distance quantity (km)
        ENERGY_PER_DISTANCE: Energy consumption per distance (kWh/km)
        DURATION: Time duration
        SHORTFALL: Energy a soft target falls short of or overshoots (kWh)

    Shadow price types, the dual of a constraint in each period ($/kWh):
        LIMIT_SHADOW_PRICE: A limit that, when reached, shaped the plan
        FORECAST_SHADOW_PRICE: A forecast an element follows, reached by design
        FLOW_SHADOW_PRICE: A charge or discharge flow held at zero
        ENERGY_SHADOW_PRICE: The value of one more kWh at a point of the network

    """

    POWER = auto()
    POWER_FLOW = auto()
    POWER_LIMIT = auto()
    ENERGY = auto()
    PRICE = auto()
    PRICE_RATE = auto()
    STATE_OF_CHARGE = auto()
    EFFICIENCY = auto()
    COST = auto()
    STATUS = auto()
    AVAILABILITY = auto()
    DISTANCE = auto()
    ENERGY_PER_DISTANCE = auto()
    DURATION = auto()
    SHORTFALL = auto()
    LIMIT_SHADOW_PRICE = auto()
    FORECAST_SHADOW_PRICE = auto()
    FLOW_SHADOW_PRICE = auto()
    ENERGY_SHADOW_PRICE = auto()


# Output types whose values are on or off in each period, which inputs show as switches
ON_OFF_OUTPUT_TYPES: Final = frozenset({OutputType.STATUS, OutputType.AVAILABILITY})

# Output types that hold the duals of constraints
SHADOW_PRICE_TYPES: Final = frozenset(
    {
        OutputType.LIMIT_SHADOW_PRICE,
        OutputType.FORECAST_SHADOW_PRICE,
        OutputType.FLOW_SHADOW_PRICE,
        OutputType.ENERGY_SHADOW_PRICE,
    }
)
