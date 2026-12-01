"""The identity of the items of a stored list, such as policy rules and connection segments.

Each item has a name, which names its input entities, and a hidden identifier,
which keys them. An item keeps its identifier as it is renamed, moved, or
edited, so its entities stay with it. The editor gives an item its identifier
when it is added.
"""

from collections.abc import Mapping, Sequence
import secrets
from typing import Final, Literal

CONF_ITEM_ID: Final = "id"


def new_item_id() -> str:
    """Return a new identifier for a list item."""
    return secrets.token_hex(4)


def with_item_ids(items: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    """Return the items, giving each one without an identifier a new one."""
    return [{**item, CONF_ITEM_ID: item.get(CONF_ITEM_ID) or new_item_id()} for item in items]


def item_name_problem(items: Sequence[Mapping[str, object]]) -> Literal["required", "exists"] | None:
    """Return why the items' names cannot be saved: one without a name, or two sharing one."""
    names = [item.get("name") for item in items]
    if not all(names):
        return "required"
    if len(set(names)) != len(names):
        return "exists"
    return None


__all__ = ["CONF_ITEM_ID", "item_name_problem", "new_item_id", "with_item_ids"]
