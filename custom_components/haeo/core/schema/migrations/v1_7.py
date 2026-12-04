"""Pure config transformation logic for the v1.7 migration.

A connection's power limit, price, and efficiency move from fixed sections
into its ordered list of segments, in the order they always applied: the
limit, then the price, then the efficiency. One left unset gives no segment.
Each segment is named after its type. Every segment and policy rule gets the
identifier that keys its input entities from then on.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from custom_components.haeo.core.const import CONF_ELEMENT_TYPE, CONF_NAME
from custom_components.haeo.core.schema import is_none_value
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.connection import (
    CONF_EFFICIENCY,
    CONF_MAX_POWER,
    CONF_PRICE,
    CONF_SEGMENT_TYPE,
    CONF_SEGMENTS,
)
from custom_components.haeo.core.schema.elements.policy import CONF_RULES
from custom_components.haeo.core.schema.item_id import CONF_ITEM_ID, with_item_ids
from custom_components.haeo.core.schema.migrations import section_dict
from custom_components.haeo.core.schema.sections import (
    CONF_EFFICIENCY_SOURCE_TARGET,
    CONF_MAX_POWER_SOURCE_TARGET,
    CONF_PRICE_SOURCE_TARGET,
    SECTION_EFFICIENCY,
    SECTION_POWER_LIMITS,
    SECTION_PRICING,
)

# The config entry minor version these migrations bring an entry to
MINOR_VERSION: Final = 7

# Each former section, its field, and the segment it becomes, in the order they applied
SEGMENTS_FROM_SECTIONS: Final = (
    (SECTION_POWER_LIMITS, CONF_MAX_POWER_SOURCE_TARGET, "power_limit", CONF_MAX_POWER),
    (SECTION_PRICING, CONF_PRICE_SOURCE_TARGET, "pricing", CONF_PRICE),
    (SECTION_EFFICIENCY, CONF_EFFICIENCY_SOURCE_TARGET, "efficiency", CONF_EFFICIENCY),
)


# The name a segment made from a section takes, as the path editor names a new segment of its type
SEGMENT_NAMES: Final = {"power_limit": "Limit", "pricing": "Price", "efficiency": "Efficiency"}


def segment_sources(config: Mapping[str, object]) -> list[tuple[str, str, str]]:
    """Return, for each segment a connection's sections become, the section and field it came from and its field."""
    return [
        (section, field, segment_field)
        for section, field, _segment_type, segment_field in SEGMENTS_FROM_SECTIONS
        if (value := section_dict(config, section).get(field)) is not None and not is_none_value(value)
    ]


def migrate_element_config(config: Mapping[str, object]) -> dict[str, object] | None:
    """Return a connection with its sections as segments, or a policy with identified rules.

    Returns None when the config needs no change.
    """
    match config.get(CONF_ELEMENT_TYPE):
        case ElementType.CONNECTION if CONF_SEGMENTS not in config:
            segments = [
                {CONF_NAME: SEGMENT_NAMES[segment_type], CONF_SEGMENT_TYPE: segment_type, segment_field: value}
                for section, field, segment_type, segment_field in SEGMENTS_FROM_SECTIONS
                if (value := section_dict(config, section).get(field)) is not None and not is_none_value(value)
            ]
            sections = {section for section, *_ in SEGMENTS_FROM_SECTIONS}
            kept = {key: value for key, value in config.items() if key not in sections}
            return {**kept, CONF_SEGMENTS: with_item_ids(segments)}
        case ElementType.POLICY if any(CONF_ITEM_ID not in rule for rule in _rules(config)):
            return {**config, CONF_RULES: with_item_ids(_rules(config))}
        case _:
            return None


def _rules(config: Mapping[str, object]) -> list[Mapping[str, object]]:
    rules = config.get(CONF_RULES)
    return [rule for rule in rules if isinstance(rule, Mapping)] if isinstance(rules, list) else []
