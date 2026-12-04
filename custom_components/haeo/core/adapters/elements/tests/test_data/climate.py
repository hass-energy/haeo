"""Adapter mapping cases for the climate system element."""

import numpy as np

from custom_components.haeo.core.adapters.elements.climate import (
    CLIMATE_DEVICE_CLIMATE,
    CLIMATE_DEVICE_ZONE,
    CLIMATE_POWER,
    CLIMATE_ZONE_HEAT,
    CLIMATE_ZONE_TEMPERATURE,
)
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.model.elements import (
    MODEL_ELEMENT_TYPE_BATTERY,
    MODEL_ELEMENT_TYPE_CONNECTION,
    MODEL_ELEMENT_TYPE_NODE,
    battery,
    connection,
)
from custom_components.haeo.core.model.output_data import OutputData
from custom_components.haeo.core.schema import as_connection_target
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.climate import ClimateConfigData, ZoneData
from custom_components.haeo.core.schema.item_id import item_device_name

from . import CreateCase, OutputsCase

LOUNGE = ZoneData(
    id="lounge",
    name="Lounge",
    temperature=21.0,
    heat_capacity=2.0,
    heat_loss=0.15,
    max_output=np.array([3.0, 3.0]),
    min_temperature=np.array([20.0, 20.0, 20.0]),
    max_temperature=np.array([25.0, 25.0, 25.0]),
    fresh_air=np.array([0.2, 0.2]),
)

# The lounge with its fresh-air intake closed
SEALED_LOUNGE = ZoneData(
    id="lounge",
    name="Lounge",
    temperature=21.0,
    heat_capacity=2.0,
    heat_loss=0.15,
    max_output=np.array([3.0, 3.0]),
    min_temperature=np.array([20.0, 20.0, 20.0]),
    max_temperature=np.array([25.0, 25.0, 25.0]),
    fresh_air=np.array([0.0, 0.0]),
)

BEDROOM = ZoneData(id="bedroom", name="Bedroom", temperature=19.0, heat_capacity=1.0, heat_loss=0.1, max_output=3.0)


def _system(*zones: ZoneData, heating_cop: float | None = 3.0, cooling_cop: float | None = 2.0) -> ClimateConfigData:
    unit: dict[str, object] = {"max_power": np.array([2.5, 2.5])}
    if heating_cop is not None:
        unit["heating_cop"] = np.array([heating_cop, heating_cop])
    if cooling_cop is not None:
        unit["cooling_cop"] = np.array([cooling_cop, cooling_cop])
    return ClimateConfigData(
        element_type=ElementType.CLIMATE,
        name="AC",
        connection=as_connection_target("network"),
        unit=unit,  # type: ignore[typeddict-item]  # built up from the COPs each case sets
        outdoor={"outdoor_temperature": np.array([15.0, 27.0]), "comfort_cost": 1.0},
        zones=list(zones),
        walls=[{"id": "wall", "name": "Lounge - Bedroom", "zones": ["lounge", "bedroom"], "conductance": 0.3}]
        if len(zones) > 1
        else [],
    )


UNIT_ELEMENTS: list[dict[str, object]] = [
    {"element_type": MODEL_ELEMENT_TYPE_NODE, "name": "AC", "is_source": False, "is_sink": False},
    {
        "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
        "name": "AC:supply",
        "source": "network",
        "target": "AC",
        "segments": {"power_limit": {"segment_type": "power_limit", "max_power": [2.5, 2.5]}},
    },
    {
        "element_type": MODEL_ELEMENT_TYPE_NODE,
        "name": "AC:outdoor",
        "is_source": True,
        "is_sink": True,
        "level": [15.0, 27.0],
    },
]


def _loss(zone: str, conductance: float) -> dict[str, object]:
    return {
        "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
        "name": f"AC:{zone}:loss",
        "source": f"AC:{zone}",
        "target": "AC:outdoor",
        "segments": {"conduction": {"segment_type": "conduction", "conductance": conductance}},
    }


def _indoor_unit(zone: str, kind: str, max_power: list[float], efficiency: list[float]) -> dict[str, object]:
    return {
        "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
        "name": f"AC:{zone}:{kind}",
        "source": "AC",
        "target": f"AC:{zone}",
        "segments": {
            "power_limit": {"segment_type": "power_limit", "max_power": max_power},
            "efficiency": {"segment_type": "efficiency", "efficiency": efficiency},
        },
    }


CREATE_CASES: list[CreateCase] = [
    {
        "description": "A zone with fresh air cools from outdoors while it is below its band and heats while above",
        "data": _system(LOUNGE),
        "model": [
            *UNIT_ELEMENTS,
            {
                "element_type": MODEL_ELEMENT_TYPE_BATTERY,
                "name": "AC:lounge",
                "capacity": None,
                "initial_charge": 0.0,
                "charge_limit_cost": 1.0,
                "level_offset": 21.0,
                "energy_per_level": 2.0,
                "min_charge": [-2.0, -2.0, -2.0],
                "max_charge": [8.0, 8.0, 8.0],
            },
            _indoor_unit("lounge", "heat", [1.0, 1.0], [3.0, 3.0]),
            _indoor_unit("lounge", "cool", [1.5, 1.5], [-2.0, -2.0]),
            _loss("lounge", 0.15),
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": "AC:lounge:intake_out",
                "source": "AC:lounge",
                "target": "AC:outdoor",
                "segments": {"level_limit": {"segment_type": "level_limit", "conductance": [0.2, 0.0]}},
            },
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": "AC:lounge:intake_in",
                "source": "AC:outdoor",
                "target": "AC:lounge",
                "segments": {"level_limit": {"segment_type": "level_limit", "conductance": [0.0, 0.2]}},
            },
        ],
    },
    {
        "description": "A heat-only system joins two zones through the wall they share",
        "data": _system(SEALED_LOUNGE, BEDROOM, cooling_cop=None),
        "model": [
            *UNIT_ELEMENTS,
            {
                "element_type": MODEL_ELEMENT_TYPE_BATTERY,
                "name": "AC:lounge",
                "capacity": None,
                "initial_charge": 0.0,
                "charge_limit_cost": 1.0,
                "level_offset": 21.0,
                "energy_per_level": 2.0,
                "min_charge": [-2.0, -2.0, -2.0],
                "max_charge": [8.0, 8.0, 8.0],
            },
            _indoor_unit("lounge", "heat", [1.0, 1.0], [3.0, 3.0]),
            _loss("lounge", 0.15),
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": "AC:lounge:intake_out",
                "source": "AC:lounge",
                "target": "AC:outdoor",
                "segments": {"level_limit": {"segment_type": "level_limit", "conductance": [0.0, 0.0]}},
            },
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": "AC:lounge:intake_in",
                "source": "AC:outdoor",
                "target": "AC:lounge",
                "segments": {"level_limit": {"segment_type": "level_limit", "conductance": [0.0, 0.0]}},
            },
            {
                "element_type": MODEL_ELEMENT_TYPE_BATTERY,
                "name": "AC:bedroom",
                "capacity": None,
                "initial_charge": 0.0,
                "charge_limit_cost": 1.0,
                "level_offset": 19.0,
                "energy_per_level": 1.0,
            },
            _indoor_unit("bedroom", "heat", [1.0, 1.0], [3.0, 3.0]),
            _loss("bedroom", 0.1),
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": "AC:wall",
                "source": "AC:lounge",
                "target": "AC:bedroom",
                "segments": {"conduction": {"segment_type": "conduction", "conductance": 0.3}},
            },
        ],
    },
]


OUTPUTS_CASES: list[OutputsCase] = [
    {
        "description": "Each zone reports its temperature and the heat the unit gives it, heating less cooling",
        "data": _system(BEDROOM),
        "model_outputs": {
            "AC:supply": {
                connection.CONNECTION_POWER: OutputData(
                    type=OutputType.POWER_FLOW, unit="kW", values=(1.0, 0.5), direction="+"
                ),
            },
            "AC:bedroom": {
                battery.BATTERY_ENERGY_STORED: OutputData(type=OutputType.ENERGY, unit="kWh", values=(0.0, 2.0, 1.0)),
            },
            "AC:bedroom:heat": {
                connection.CONNECTION_POWER: OutputData(
                    type=OutputType.POWER_FLOW, unit="kW", values=(1.0, 0.0), direction="+"
                ),
            },
            "AC:bedroom:cool": {
                connection.CONNECTION_POWER: OutputData(
                    type=OutputType.POWER_FLOW, unit="kW", values=(0.0, 0.5), direction="+"
                ),
            },
        },
        "periods": np.array([1.0, 1.0]),
        "outputs": {
            CLIMATE_DEVICE_CLIMATE: {
                CLIMATE_POWER: OutputData(type=OutputType.POWER, unit="kW", values=(1.0, 0.5), direction="-"),
            },
            item_device_name(CLIMATE_DEVICE_ZONE, "bedroom"): {
                CLIMATE_ZONE_TEMPERATURE: OutputData(type=OutputType.TEMPERATURE, unit="°C", values=(19.0, 21.0, 20.0)),
                CLIMATE_ZONE_HEAT: OutputData(type=OutputType.POWER, unit="kW", values=(3.0, -1.0)),
            },
        },
    },
]
