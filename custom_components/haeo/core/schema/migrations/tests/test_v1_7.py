"""Tests for the pure v1.7 migration of connections into segments."""

from collections.abc import Mapping
from unittest.mock import ANY

import pytest

from custom_components.haeo.core.const import CONF_ELEMENT_TYPE, CONF_NAME
from custom_components.haeo.core.schema import as_connection_target, as_constant_value, as_entity_value, as_none_value
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.connection import (
    CONF_EFFICIENCY,
    CONF_MAX_POWER,
    CONF_PRICE,
    CONF_SEGMENT_TYPE,
    CONF_SEGMENTS,
    SECTION_ENDPOINTS,
)
from custom_components.haeo.core.schema.elements.policy import CONF_RULES
from custom_components.haeo.core.schema.item_id import CONF_ITEM_ID
from custom_components.haeo.core.schema.migrations.v1_7 import migrate_element_config
from custom_components.haeo.core.schema.sections import (
    CONF_EFFICIENCY_SOURCE_TARGET,
    CONF_MAX_POWER_SOURCE_TARGET,
    CONF_PRICE_SOURCE_TARGET,
    SECTION_EFFICIENCY,
    SECTION_POWER_LIMITS,
    SECTION_PRICING,
)

ENDPOINTS = {"source": as_connection_target("Inverter"), "target": as_connection_target("Switchboard")}
LIMIT = as_constant_value(10.0)
PRICE = as_entity_value(["sensor.price"])
EFFICIENCY = as_constant_value(95.0)


def _segment(name: str, segment_type: str, field: str, value: object) -> dict[str, object]:
    """Return a migrated segment, whose identifier is new."""
    return {CONF_ITEM_ID: ANY, CONF_NAME: name, CONF_SEGMENT_TYPE: segment_type, field: value}


def _connection(**sections: Mapping[str, object]) -> dict[str, object]:
    return {CONF_ELEMENT_TYPE: ElementType.CONNECTION, CONF_NAME: "Link", SECTION_ENDPOINTS: ENDPOINTS, **sections}


@pytest.mark.parametrize(
    ("config", "segments"),
    [
        pytest.param(
            _connection(
                **{
                    SECTION_EFFICIENCY: {CONF_EFFICIENCY_SOURCE_TARGET: EFFICIENCY},
                    SECTION_PRICING: {CONF_PRICE_SOURCE_TARGET: PRICE},
                    SECTION_POWER_LIMITS: {CONF_MAX_POWER_SOURCE_TARGET: LIMIT},
                }
            ),
            [
                _segment("Limit", "power_limit", CONF_MAX_POWER, LIMIT),
                _segment("Price", "pricing", CONF_PRICE, PRICE),
                _segment("Efficiency", "efficiency", CONF_EFFICIENCY, EFFICIENCY),
            ],
            id="all_in_the_order_they_applied",
        ),
        pytest.param(
            _connection(
                **{
                    SECTION_POWER_LIMITS: {CONF_MAX_POWER_SOURCE_TARGET: as_none_value()},
                    SECTION_PRICING: {},
                    SECTION_EFFICIENCY: {CONF_EFFICIENCY_SOURCE_TARGET: EFFICIENCY},
                }
            ),
            [_segment("Efficiency", "efficiency", CONF_EFFICIENCY, EFFICIENCY)],
            id="none_and_missing_skipped",
        ),
        pytest.param(_connection(), [], id="no_sections"),
    ],
)
def test_connection_sections_become_segments(config: dict[str, object], segments: list[dict[str, object]]) -> None:
    """A connection's limit, price and efficiency become segments in that order, and the sections go.

    Each segment is named for its type and gets an identifier of its own.
    """
    assert migrate_element_config(config) == {
        CONF_ELEMENT_TYPE: ElementType.CONNECTION,
        CONF_NAME: "Link",
        SECTION_ENDPOINTS: ENDPOINTS,
        CONF_SEGMENTS: segments,
    }
    migrated = migrate_element_config(config)
    assert migrated is not None
    migrated_segments = migrated[CONF_SEGMENTS]
    assert isinstance(migrated_segments, list)
    assert len({segment[CONF_ITEM_ID] for segment in migrated_segments}) == len(migrated_segments)


@pytest.mark.parametrize(
    "config",
    [
        pytest.param({**_connection(), CONF_SEGMENTS: []}, id="already_migrated"),
        pytest.param({CONF_ELEMENT_TYPE: ElementType.GRID, SECTION_PRICING: {}}, id="other_element"),
        pytest.param({CONF_ELEMENT_TYPE: ElementType.POLICY, CONF_RULES: [{CONF_ITEM_ID: "a"}]}, id="identified_rules"),
    ],
)
def test_config_needing_no_change_is_left_alone(config: dict[str, object]) -> None:
    """A connection that already has segments, a policy whose rules all have identifiers, or another element is left."""
    assert migrate_element_config(config) is None


def test_each_policy_rule_without_an_identifier_gets_one() -> None:
    """A policy's rules keep the identifiers they have, and the others get new ones."""
    migrated = migrate_element_config(
        {
            CONF_ELEMENT_TYPE: ElementType.POLICY,
            CONF_RULES: [{CONF_NAME: "Kept", CONF_ITEM_ID: "a"}, {CONF_NAME: "New"}],
        }
    )

    assert migrated == {
        CONF_ELEMENT_TYPE: ElementType.POLICY,
        CONF_RULES: [{CONF_NAME: "Kept", CONF_ITEM_ID: "a"}, {CONF_NAME: "New", CONF_ITEM_ID: ANY}],
    }
