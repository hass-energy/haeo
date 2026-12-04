"""Connection element adapter for model layer integration."""

from collections import Counter
from collections.abc import Mapping
from typing import Final, Literal

from custom_components.haeo.core.adapters import BusKind
from custom_components.haeo.core.adapters.output_utils import expect_output_data
from custom_components.haeo.core.const import ConnectivityLevel
from custom_components.haeo.core.model import ModelElementConfig, ModelOutputName, ModelOutputValue
from custom_components.haeo.core.model.elements import MODEL_ELEMENT_TYPE_CONNECTION
from custom_components.haeo.core.model.elements.connection import CONNECTION_POWER
from custom_components.haeo.core.model.elements.segments import SegmentSpec
from custom_components.haeo.core.model.output_data import OutputData
from custom_components.haeo.core.schema import extract_connection_target
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.buffer import BufferRole
from custom_components.haeo.core.schema.elements.connection import (
    CONF_SEGMENTS,
    ELEMENT_TYPE,
    SECTION_ENDPOINTS,
    ConnectionConfigData,
    SegmentData,
)

type ConnectionOutputName = Literal["connection_power"]

CONNECTION_OUTPUT_NAMES: Final[frozenset[ConnectionOutputName]] = frozenset((CONNECTION_POWER,))

type ConnectionDeviceName = Literal[ElementType.CONNECTION]

CONNECTION_DEVICE_NAMES: Final[frozenset[ConnectionDeviceName]] = frozenset(
    (CONNECTION_DEVICE_CONNECTION := ElementType.CONNECTION,),
)


def _segment_spec(segment: SegmentData) -> SegmentSpec:
    """Return the model's specification of a configured segment, whose input has the model's field name."""
    match segment["segment_type"]:
        case "power_limit":
            return {"segment_type": "power_limit", "max_power": segment.get("max_power")}
        case "pricing":
            return {"segment_type": "pricing", "price": segment.get("price")}
        case "efficiency":
            return {"segment_type": "efficiency", "efficiency": segment.get("efficiency")}
        case "extraction":
            # The target loses the efficiency times the power, so both ends lose energy
            extraction = segment.get("extraction")
            return {"segment_type": "efficiency", "efficiency": None if extraction is None else -extraction}
        case "conduction":
            return {"segment_type": "conduction", "conductance": segment.get("conductance", 0.0)}
        case "level_limit":
            return {"segment_type": "level_limit", "conductance": segment.get("max_conductance", 0.0)}


def _segment_names(segments: list[SegmentData]) -> list[str]:
    """Name each segment by its type, numbering a type from its second segment on."""
    seen: Counter[str] = Counter()
    names: list[str] = []
    for segment in segments:
        seen[segment["segment_type"]] += 1
        count = seen[segment["segment_type"]]
        names.append(segment["segment_type"] if count == 1 else f"{segment['segment_type']}_{count}")
    return names


class ConnectionAdapter:
    """Adapter for Connection elements."""

    element_type: str = ELEMENT_TYPE
    advanced: bool = True
    connectivity: ConnectivityLevel = ConnectivityLevel.NEVER
    can_source: bool = False
    can_sink: bool = False
    switchboard: bool = False
    side: BusKind | None = None
    device_names: frozenset[ConnectionDeviceName] = CONNECTION_DEVICE_NAMES
    buffer_roles: frozenset[BufferRole] = frozenset()

    def model_elements(self, config: ConnectionConfigData) -> list[ModelElementConfig]:
        """Return model element parameters for Connection configuration."""
        return [
            {
                "element_type": MODEL_ELEMENT_TYPE_CONNECTION,
                "name": config["name"],
                "source": extract_connection_target(config[SECTION_ENDPOINTS]["source"]),
                "target": extract_connection_target(config[SECTION_ENDPOINTS]["target"]),
                # Power passes through the segments in the order they are listed. The
                # connection power sensor measures the power entering its last limit.
                "segments": dict(
                    zip(_segment_names(config[CONF_SEGMENTS]), map(_segment_spec, config[CONF_SEGMENTS]), strict=True)
                ),
            },
        ]

    def outputs(
        self,
        name: str,
        model_outputs: Mapping[str, Mapping[ModelOutputName, ModelOutputValue]],
        **_kwargs: object,
    ) -> Mapping[ConnectionDeviceName, Mapping[ConnectionOutputName, OutputData]]:
        """Map model outputs to connection-specific output names."""
        conn = model_outputs[name]
        return {
            CONNECTION_DEVICE_CONNECTION: {
                CONNECTION_POWER: expect_output_data(conn[CONNECTION_POWER]),
            }
        }


adapter = ConnectionAdapter()
