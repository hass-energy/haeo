"""Connection element schema definitions.

A connection carries power from its source to its target through an ordered
list of segments. Each segment applies one thing to the power passing through
it, in the order listed: a limit, a price, an efficiency, or a flow set by the
temperatures of its endpoints. A connection with no segments passes power
through unchanged.
"""

from typing import Annotated, Final, Literal, NotRequired, TypedDict

import numpy as np
from numpy.typing import NDArray

from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema import ConnectionTarget, ConstantValue, EntityValue
from custom_components.haeo.core.schema.elements.element_type import ElementType
from custom_components.haeo.core.schema.field_hints import FieldHint, ListFieldHints
from custom_components.haeo.core.schema.sections import CommonConfig, CommonData

ELEMENT_TYPE = ElementType.CONNECTION

SECTION_ENDPOINTS: Final = "endpoints"

CONF_SOURCE: Final = "source"
CONF_TARGET: Final = "target"
CONF_SEGMENTS: Final = "segments"
CONF_SEGMENT_TYPE: Final = "segment_type"

CONF_MAX_POWER: Final = "max_power"
CONF_PRICE: Final = "price"
CONF_EFFICIENCY: Final = "efficiency"
CONF_EXTRACTION: Final = "extraction"
CONF_CONDUCTANCE: Final = "conductance"
CONF_MAX_CONDUCTANCE: Final = "max_conductance"

type SegmentType = Literal["power_limit", "pricing", "efficiency", "extraction", "conduction", "level_limit"]

# The one input each kind of segment takes, by segment type
SEGMENT_FIELDS: Final[dict[SegmentType, str]] = {
    "power_limit": CONF_MAX_POWER,
    "pricing": CONF_PRICE,
    "efficiency": CONF_EFFICIENCY,
    "extraction": CONF_EXTRACTION,
    "conduction": CONF_CONDUCTANCE,
    "level_limit": CONF_MAX_CONDUCTANCE,
}


class EndpointsConfig(TypedDict):
    """Endpoint configuration for source/target pairs."""

    source: ConnectionTarget
    target: ConnectionTarget


class EndpointsData(TypedDict):
    """Loaded endpoint values."""

    source: ConnectionTarget
    target: ConnectionTarget


class PowerLimitSegmentConfig(TypedDict):
    """A segment limiting the power passing through it."""

    id: str
    name: str
    segment_type: Literal["power_limit"]
    max_power: EntityValue | ConstantValue


class PricingSegmentConfig(TypedDict):
    """A segment charging a price on the power passing through it."""

    id: str
    name: str
    segment_type: Literal["pricing"]
    price: EntityValue | ConstantValue


class EfficiencySegmentConfig(TypedDict):
    """A segment losing a share of the power passing through it."""

    id: str
    name: str
    segment_type: Literal["efficiency"]
    efficiency: EntityValue | ConstantValue


class ExtractionSegmentConfig(TypedDict):
    """A segment taking from the target its efficiency times the power passing through, as a cooler removes heat."""

    id: str
    name: str
    segment_type: Literal["extraction"]
    extraction: EntityValue | ConstantValue


class ConductionSegmentConfig(TypedDict):
    """A segment fixing the flow at its conductance times the temperature difference of the endpoints."""

    id: str
    name: str
    segment_type: Literal["conduction"]
    conductance: EntityValue | ConstantValue


class LevelLimitSegmentConfig(TypedDict):
    """A segment capping the flow at its conductance times the temperature difference of the endpoints."""

    id: str
    name: str
    segment_type: Literal["level_limit"]
    max_conductance: EntityValue | ConstantValue


type SegmentConfig = (
    PowerLimitSegmentConfig
    | PricingSegmentConfig
    | EfficiencySegmentConfig
    | ExtractionSegmentConfig
    | ConductionSegmentConfig
    | LevelLimitSegmentConfig
)


class PowerLimitSegmentData(TypedDict):
    """A limit segment with its input loaded."""

    segment_type: Literal["power_limit"]
    max_power: NotRequired[NDArray[np.float64] | float]


class PricingSegmentData(TypedDict):
    """A price segment with its input loaded."""

    segment_type: Literal["pricing"]
    price: NotRequired[NDArray[np.float64] | float]


class EfficiencySegmentData(TypedDict):
    """An efficiency segment with its input loaded."""

    segment_type: Literal["efficiency"]
    efficiency: NotRequired[NDArray[np.float64] | float]


class ExtractionSegmentData(TypedDict):
    """An extraction segment with its input loaded."""

    segment_type: Literal["extraction"]
    extraction: NotRequired[NDArray[np.float64] | float]


class ConductionSegmentData(TypedDict):
    """A conduction segment with its input loaded."""

    segment_type: Literal["conduction"]
    conductance: NotRequired[NDArray[np.float64] | float]


class LevelLimitSegmentData(TypedDict):
    """A level limit segment with its input loaded."""

    segment_type: Literal["level_limit"]
    max_conductance: NotRequired[NDArray[np.float64] | float]


type SegmentData = (
    PowerLimitSegmentData
    | PricingSegmentData
    | EfficiencySegmentData
    | ExtractionSegmentData
    | ConductionSegmentData
    | LevelLimitSegmentData
)


class ConnectionConfigSchema(CommonConfig):
    """Connection element configuration as stored in Home Assistant."""

    element_type: Literal[ElementType.CONNECTION]
    endpoints: EndpointsConfig
    segments: Annotated[
        list[SegmentConfig],
        ListFieldHints(
            fields={
                CONF_MAX_POWER: FieldHint(output_type=OutputType.POWER_LIMIT, time_series=True),
                CONF_PRICE: FieldHint(output_type=OutputType.PRICE, direction="-", time_series=True),
                CONF_EFFICIENCY: FieldHint(output_type=OutputType.EFFICIENCY, time_series=True, max_value=1000.0),
                CONF_EXTRACTION: FieldHint(output_type=OutputType.EFFICIENCY, time_series=True, max_value=1000.0),
                CONF_CONDUCTANCE: FieldHint(output_type=OutputType.CONDUCTANCE, time_series=True),
                CONF_MAX_CONDUCTANCE: FieldHint(output_type=OutputType.CONDUCTANCE, time_series=True),
            },
            kind_key=CONF_SEGMENT_TYPE,
            kind_fields={kind: (field,) for kind, field in SEGMENT_FIELDS.items()},
        ),
    ]


class ConnectionConfigData(CommonData):
    """Connection element configuration with loaded values."""

    element_type: Literal[ElementType.CONNECTION]
    endpoints: EndpointsData
    segments: list[SegmentData]


__all__ = [
    "CONF_CONDUCTANCE",
    "CONF_EFFICIENCY",
    "CONF_EXTRACTION",
    "CONF_MAX_CONDUCTANCE",
    "CONF_MAX_POWER",
    "CONF_PRICE",
    "CONF_SEGMENTS",
    "CONF_SEGMENT_TYPE",
    "CONF_SOURCE",
    "CONF_TARGET",
    "ELEMENT_TYPE",
    "SECTION_ENDPOINTS",
    "SEGMENT_FIELDS",
    "ConductionSegmentConfig",
    "ConductionSegmentData",
    "ConnectionConfigData",
    "ConnectionConfigSchema",
    "EfficiencySegmentConfig",
    "EfficiencySegmentData",
    "EndpointsConfig",
    "EndpointsData",
    "ExtractionSegmentConfig",
    "ExtractionSegmentData",
    "LevelLimitSegmentConfig",
    "LevelLimitSegmentData",
    "PowerLimitSegmentConfig",
    "PowerLimitSegmentData",
    "PricingSegmentConfig",
    "PricingSegmentData",
    "SegmentConfig",
    "SegmentData",
    "SegmentType",
]
