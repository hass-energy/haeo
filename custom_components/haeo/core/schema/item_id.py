"""Stable identifiers for the items of a stored list, such as policy rules and connection segments.

An item keeps its identifier as it is renamed, moved, or edited, so whatever is
keyed by it, such as its input entities, stays with it.
"""

from collections.abc import Mapping, Sequence
import secrets
from typing import Final

CONF_ITEM_ID: Final = "id"


def new_item_id() -> str:
    """Return a new identifier for a list item."""
    return secrets.token_hex(4)


def with_item_ids(items: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    """Return the items, giving each one without an identifier a new one."""
    return [{**item, CONF_ITEM_ID: item.get(CONF_ITEM_ID) or new_item_id()} for item in items]


__all__ = ["CONF_ITEM_ID", "new_item_id", "with_item_ids"]
