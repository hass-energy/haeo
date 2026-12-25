"""Schema values for entity-based inputs."""

from collections.abc import Mapping, Sequence
from typing import Final, Literal, NotRequired, TypedDict, TypeGuard

VALUE_TYPE_ENTITY = "entity"

type SourceUse = Literal["base", "append", "fill_gaps", "average"]

USE_BASE: Final = "base"
USE_APPEND: Final = "append"
USE_FILL_GAPS: Final = "fill_gaps"
USE_AVERAGE: Final = "average"


class SourceAttributes(TypedDict):
    """How one sensor's attributes are read as a series, and how it combines with the input's other sensors.

    ``time``, ``end``, and ``value`` are Home Assistant templates, rendered
    for each item of the lists in ``attribute``. ``unit`` is the unit of what
    ``value`` gives, and ``interpolation`` how it varies between two times.
    ``published`` is a template too, which gives whether an item's value is
    published rather than estimated; without it every value is published.
    """

    attribute: Sequence[str]
    time: str
    end: NotRequired[str]
    value: str
    unit: str
    interpolation: str
    use_as: SourceUse
    published: NotRequired[str]


class EntityValue(TypedDict):
    """Schema value representing entity-based inputs.

    An on/off input reading entities whose states are words, such as a
    charger reporting ``Charging`` or ``Idle``, lists which states mean on
    and which mean off.

    An input whose series is made from its sensors' attributes says for
    each sensor how to read them.
    """

    type: Literal["entity"]
    value: Sequence[str]
    on_states: NotRequired[Sequence[str]]
    off_states: NotRequired[Sequence[str]]
    attributes: NotRequired[Mapping[str, SourceAttributes]]


def as_entity_value(
    value: list[str],
    *,
    on_states: Sequence[str] = (),
    off_states: Sequence[str] = (),
    attributes: Mapping[str, SourceAttributes] | None = None,
) -> EntityValue:
    """Create an entity schema value from entity IDs, with how to read their states or attributes when given."""
    entity_value: EntityValue = {"type": VALUE_TYPE_ENTITY, "value": value}
    if on_states:
        entity_value["on_states"] = list(on_states)
    if off_states:
        entity_value["off_states"] = list(off_states)
    if attributes:
        entity_value["attributes"] = dict(attributes)
    return entity_value


def is_entity_value(value: object) -> TypeGuard[EntityValue]:
    """Return True if value is an entity schema value.

    Accepts any sequence for the value field because HA's
    config entry deep-freeze converts lists to tuples.
    """
    if not isinstance(value, Mapping):
        return False
    if value.get("type") != VALUE_TYPE_ENTITY:
        return False
    entity_list = value.get("value")
    return (
        isinstance(entity_list, Sequence)
        and not isinstance(entity_list, str)
        and all(isinstance(item, str) for item in entity_list)
    )


__all__ = [
    "USE_APPEND",
    "USE_AVERAGE",
    "USE_BASE",
    "USE_FILL_GAPS",
    "EntityValue",
    "SourceAttributes",
    "SourceUse",
    "as_entity_value",
    "is_entity_value",
]
