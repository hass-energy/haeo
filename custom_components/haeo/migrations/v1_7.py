"""Migration for config entry version 1.7.

Moves every connection's power limit, price, and efficiency into its ordered
list of segments, and gives every segment and policy rule an identifier,
through the pure transformation in the core schema migrations. Each input
entity is then keyed by its item's identifier rather than its position: a
connection field's entity keeps its entity ID and history as its segment's
entity, the entity of a field left unset, which becomes no segment, is
removed, and a rule's entities follow the rule.
"""

from __future__ import annotations

from collections.abc import Mapping
import re

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.haeo.core.const import CONF_ELEMENT_TYPE
from custom_components.haeo.core.schema.elements import ElementType
from custom_components.haeo.core.schema.elements.connection import CONF_SEGMENTS
from custom_components.haeo.core.schema.elements.policy import CONF_RULES
from custom_components.haeo.core.schema.item_id import CONF_ITEM_ID
from custom_components.haeo.core.schema.migrations import v1_7
from custom_components.haeo.core.schema.migrations.v1_7 import MINOR_VERSION
from custom_components.haeo.unique_id import element_unique_id, parse_element_unique_id

__all__ = ["MINOR_VERSION", "async_migrate_entry"]

# The key of a rule's input entity while rules were keyed by position
_RULE_KEY = re.compile(rf"^{CONF_RULES}\.(\d+)\.(.+)$")


def _entity_keys(config: Mapping[str, object], migrated: Mapping[str, object]) -> dict[str, str | None]:
    """Return each old input entity key of a migrated element's config with its new key, or None to remove it."""
    keys: dict[str, str | None] = {}
    if config[CONF_ELEMENT_TYPE] == ElementType.CONNECTION and CONF_SEGMENTS not in config:
        for section, field, _segment_type, _segment_field in v1_7.SEGMENTS_FROM_SECTIONS:
            keys[field] = keys[f"{section}.{field}"] = None
        segments = migrated[CONF_SEGMENTS]
        segment_list = segments if isinstance(segments, list) else []
        for (section, field, segment_field), segment in zip(v1_7.segment_sources(config), segment_list, strict=True):
            keys[field] = keys[f"{section}.{field}"] = f"{CONF_SEGMENTS}.{segment[CONF_ITEM_ID]}.{segment_field}"
    return keys


def _rule_ids(migrated: Mapping[str, object]) -> list[str]:
    """Return the identifier of each rule of a migrated policy, by position."""
    rules = migrated.get(CONF_RULES)
    return [str(rule[CONF_ITEM_ID]) for rule in rules] if isinstance(rules, list) else []


def _new_key(key: str, keys: Mapping[str, str | None], rule_ids: list[str]) -> str | None:
    """Return an input entity's new key, None to remove it, or the key unchanged."""
    if key in keys:
        return keys[key]
    if (match := _RULE_KEY.match(key)) is not None and int(match.group(1)) < len(rule_ids):
        return f"{CONF_RULES}.{rule_ids[int(match.group(1))]}.{match.group(2)}"
    return key


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Give connections their segments, and key segment and rule entities by identifier."""
    rekeyed: dict[str, tuple[dict[str, str | None], list[str]]] = {}
    for subentry in list(entry.subentries.values()):
        config = {CONF_ELEMENT_TYPE: subentry.subentry_type, **subentry.data}
        migrated = v1_7.migrate_element_config(config)
        if migrated is None:
            continue
        rekeyed[subentry.subentry_id] = (_entity_keys(config, migrated), _rule_ids(migrated))
        hass.config_entries.async_update_subentry(entry, subentry, data=migrated)

    registry = er.async_get(hass)
    for entity_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        parsed = parse_element_unique_id(entry.entry_id, entity_entry.unique_id)
        if parsed is None or parsed.subentry_id not in rekeyed:
            continue
        new_key = _new_key(parsed.key, *rekeyed[parsed.subentry_id])
        if new_key is None:
            registry.async_remove(entity_entry.entity_id)
        elif new_key != parsed.key:
            new_unique_id = element_unique_id(entry.entry_id, parsed.subentry_id, new_key)
            registry.async_update_entity(entity_entry.entity_id, new_unique_id=new_unique_id)

    hass.config_entries.async_update_entry(entry, minor_version=MINOR_VERSION)
    return True
