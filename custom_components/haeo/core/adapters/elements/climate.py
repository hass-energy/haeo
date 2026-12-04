"""Climate system element adapter for model layer integration.

The unit is a junction fed through a limited connection. Each zone is an
unbounded store of heat measured from its current temperature, joined to the
unit by a heating connection (gaining the heating COP) and a cooling connection
(extracting the cooling COP), and to an outdoor node by conduction. Walls are
conduction between zones.

A zone's fresh-air intake is a level limit to or from the outdoors. The
plan chooses the heat it moves, any amount up to what fully open would move,
which leaves the opening out of the optimization. The direction it moves heat
is chosen before: cooling where the outdoor forecast is below the zone's
minimum temperature, heating where it is above its maximum, and neither
elsewhere, so the intake never pins how warm the zone is against the outdoors.
"""

from collections.abc import Mapping
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray

from custom_components.haeo.core.adapters import BusKind
from custom_components.haeo.core.adapters.output_utils import connection_power, expect_output_data
from custom_components.haeo.core.const import ConnectivityLevel
from custom_components.haeo.core.model import ModelElementConfig, ModelOutputName, ModelOutputValue
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.model.elements import (
    MODEL_ELEMENT_TYPE_BATTERY,
    MODEL_ELEMENT_TYPE_CONNECTION,
    MODEL_ELEMENT_TYPE_NODE,
    BatteryElementConfig,
)
from custom_components.haeo.core.model.elements.battery import BATTERY_ENERGY_STORED
from custom_components.haeo.core.model.elements.connection import CONNECTION_POWER
from custom_components.haeo.core.model.elements.segments import SegmentSpec
from custom_components.haeo.core.model.output_data import OutputData
from custom_components.haeo.core.schema import extract_connection_target
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.buffer import BufferRole
from custom_components.haeo.core.schema.elements.climate import (
    CONF_COMFORT_COST,
    CONF_COOLING_COP,
    CONF_HEATING_COP,
    CONF_MAX_POWER,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_WALLS,
    CONF_ZONES,
    ELEMENT_TYPE,
    SECTION_OUTDOOR,
    SECTION_UNIT,
    ClimateConfigData,
    ZoneData,
)
from custom_components.haeo.core.schema.item_id import ItemDeviceName, item_device_name
from custom_components.haeo.core.schema.sections import CONF_CONNECTION

type ClimateOutputName = Literal["climate_power", "climate_zone_temperature", "climate_zone_heat"]

CLIMATE_OUTPUT_NAMES: Final[frozenset[ClimateOutputName]] = frozenset(
    (
        CLIMATE_POWER := "climate_power",
        CLIMATE_ZONE_TEMPERATURE := "climate_zone_temperature",
        CLIMATE_ZONE_HEAT := "climate_zone_heat",
    )
)

type ClimateDeviceName = Literal[ElementType.CLIMATE, "climate_zone"] | ItemDeviceName

# The system's own device, and the kind of the device each zone has
CLIMATE_DEVICE_CLIMATE: Final = ElementType.CLIMATE
CLIMATE_DEVICE_ZONE: Final = "climate_zone"

CLIMATE_DEVICE_NAMES: Final[frozenset[str]] = frozenset((CLIMATE_DEVICE_CLIMATE, CLIMATE_DEVICE_ZONE))


def _zone(name: str, zone: ZoneData) -> str:
    """Return the model name of a zone's store of heat, keyed by the zone's identifier so it survives renames."""
    return f"{name}:{zone['id']}"


def _per_period(value: NDArray[np.float64] | float, n_periods: int) -> NDArray[np.float64]:
    """Return a value as one number per period."""
    return np.broadcast_to(np.asarray(value, dtype=float), (n_periods,)).copy()


def _intake_conductance(
    open_conductance: NDArray[np.float64] | float, available: NDArray[np.bool_]
) -> NDArray[np.float64]:
    """Return the intake's conductance in the periods it can move heat its way, and zero in the rest."""
    return np.where(available, open_conductance, 0.0)


class ClimateAdapter:
    """Adapter for climate system elements."""

    element_type: str = ELEMENT_TYPE
    advanced: bool = False
    connectivity: ConnectivityLevel = ConnectivityLevel.NEVER
    can_source: bool = False
    can_sink: bool = True
    switchboard: bool = False
    side: BusKind | None = "ac"
    device_names: frozenset[str] = CLIMATE_DEVICE_NAMES
    buffer_roles: frozenset[BufferRole] = frozenset()

    def model_elements(self, config: ClimateConfigData) -> list[ModelElementConfig]:
        """Return the unit, its supply, the outdoors, each zone with its connections, and each wall."""
        name = config["name"]
        unit = config[SECTION_UNIT]
        outdoor = config[SECTION_OUTDOOR]
        heating_cop = unit.get(CONF_HEATING_COP)
        cooling_cop = unit.get(CONF_COOLING_COP)
        outdoor_name = f"{name}:outdoor"
        elements: list[ModelElementConfig] = [
            {"element_type": MODEL_ELEMENT_TYPE_NODE, "name": name, "is_source": False, "is_sink": False},
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": f"{name}:supply",
                "source": extract_connection_target(config[CONF_CONNECTION]),
                "target": name,
                "segments": {"power_limit": {"segment_type": "power_limit", "max_power": unit[CONF_MAX_POWER]}},
            },
            {
                "element_type": MODEL_ELEMENT_TYPE_NODE,
                "name": outdoor_name,
                "is_source": True,
                "is_sink": True,
                "level": outdoor[CONF_OUTDOOR_TEMPERATURE],
            },
        ]
        for zone in config[CONF_ZONES]:
            zone_name = _zone(name, zone)
            elements.append(self._store(zone, zone_name, outdoor[CONF_COMFORT_COST]))
            # The indoor unit's output is heat, so its limit on the power drawn is that output over the COP
            for kind, cop, efficiency in (
                ("heat", heating_cop, heating_cop),
                ("cool", cooling_cop, None if cooling_cop is None else -cooling_cop),
            ):
                if cop is None or efficiency is None:
                    continue
                segments: dict[str, SegmentSpec] = {
                    "power_limit": {"segment_type": "power_limit", "max_power": zone["max_output"] / cop},
                    "efficiency": {"segment_type": "efficiency", "efficiency": efficiency},
                }
                elements.append(
                    {
                        "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                        "name": f"{zone_name}:{kind}",
                        "source": name,
                        "target": zone_name,
                        "segments": segments,
                    }
                )
            elements.append(
                {
                    "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                    "name": f"{zone_name}:loss",
                    "source": zone_name,
                    "target": outdoor_name,
                    "segments": {"conduction": {"segment_type": "conduction", "conductance": zone["heat_loss"]}},
                }
            )
            elements.extend(self._intake(zone, zone_name, outdoor_name, outdoor[CONF_OUTDOOR_TEMPERATURE]))
        zone_names = {zone["id"]: _zone(name, zone) for zone in config[CONF_ZONES]}
        elements.extend(
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": f"{name}:{wall['id']}",
                "source": zone_names[wall["zones"][0]],
                "target": zone_names[wall["zones"][1]],
                "segments": {"conduction": {"segment_type": "conduction", "conductance": wall["conductance"]}},
            }
            for wall in config[CONF_WALLS]
        )
        return elements

    @staticmethod
    def _store(zone: ZoneData, zone_name: str, comfort_cost: NDArray[np.float64] | float) -> BatteryElementConfig:
        """Return a zone's store of heat: unbounded, measured from its temperature now, held in its band at a price."""
        heat_capacity = zone["heat_capacity"]
        temperature = zone["temperature"]
        store: BatteryElementConfig = {
            "element_type": MODEL_ELEMENT_TYPE_BATTERY,
            "name": zone_name,
            "capacity": None,
            "initial_charge": 0.0,
            "charge_limit_cost": comfort_cost,
            "level_offset": temperature,
            "energy_per_level": heat_capacity,
        }
        if (min_temperature := zone.get("min_temperature")) is not None:
            store["min_charge"] = (min_temperature - temperature) * heat_capacity
        if (max_temperature := zone.get("max_temperature")) is not None:
            store["max_charge"] = (max_temperature - temperature) * heat_capacity
        return store

    @staticmethod
    def _intake(
        zone: ZoneData, zone_name: str, outdoor_name: str, outdoor_temperature: NDArray[np.float64] | float
    ) -> list[ModelElementConfig]:
        """Return a zone's fresh-air intake: cooling while outdoors is below its band, heating while above."""
        if (open_conductance := zone.get("fresh_air")) is None:
            return []
        # A band edge holds at each period's end, which is where the intake's flow reads the zone
        outdoor = np.asarray(outdoor_temperature, dtype=float)
        min_temperature = zone.get("min_temperature")
        max_temperature = zone.get("max_temperature")
        cooling = np.zeros_like(outdoor, dtype=bool) if min_temperature is None else outdoor < min_temperature[1:]
        heating = np.zeros_like(outdoor, dtype=bool) if max_temperature is None else outdoor > max_temperature[1:]
        return [
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": f"{zone_name}:intake_out",
                "source": zone_name,
                "target": outdoor_name,
                "segments": {
                    "level_limit": {
                        "segment_type": "level_limit",
                        "conductance": _intake_conductance(open_conductance, cooling),
                    }
                },
            },
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": f"{zone_name}:intake_in",
                "source": outdoor_name,
                "target": zone_name,
                "segments": {
                    "level_limit": {
                        "segment_type": "level_limit",
                        "conductance": _intake_conductance(open_conductance, heating),
                    }
                },
            },
        ]

    def outputs(
        self,
        name: str,
        model_outputs: Mapping[str, Mapping[ModelOutputName, ModelOutputValue]],
        *,
        config: ClimateConfigData,
        **_kwargs: object,
    ) -> Mapping[ClimateDeviceName, Mapping[ClimateOutputName, OutputData]]:
        """Report the power the unit draws, and each zone's temperature and the heat the unit gives it."""
        supply = expect_output_data(model_outputs[f"{name}:supply"][CONNECTION_POWER])
        n_periods = len(supply.values)
        unit = config[SECTION_UNIT]
        result: dict[ClimateDeviceName, Mapping[ClimateOutputName, OutputData]] = {
            CLIMATE_DEVICE_CLIMATE: {
                CLIMATE_POWER: OutputData(type=OutputType.POWER, unit="kW", values=supply.values, direction="-")
            }
        }
        for zone in config[CONF_ZONES]:
            zone_name = _zone(name, zone)
            energy = expect_output_data(model_outputs[zone_name][BATTERY_ENERGY_STORED])
            temperatures = zone["temperature"] + np.asarray(energy.values, dtype=float) / zone["heat_capacity"]
            heat = np.zeros(n_periods)
            for kind, cop, sign in (
                ("heat", unit.get(CONF_HEATING_COP), 1.0),
                ("cool", unit.get(CONF_COOLING_COP), -1.0),
            ):
                if cop is not None:
                    power = connection_power(model_outputs.get(f"{zone_name}:{kind}"), n_periods)
                    heat += sign * np.asarray(power.values, dtype=float) * _per_period(cop, n_periods)
            result[item_device_name(CLIMATE_DEVICE_ZONE, zone["id"])] = {
                CLIMATE_ZONE_TEMPERATURE: OutputData(
                    type=OutputType.TEMPERATURE, unit="°C", values=tuple(temperatures.tolist())
                ),
                CLIMATE_ZONE_HEAT: OutputData(type=OutputType.POWER, unit="kW", values=tuple(heat.tolist())),
            }
        return result


adapter = ClimateAdapter()
