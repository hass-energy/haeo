"""The identity of the items of a stored list, such as policy rules and connection segments.

Each item has a name, which names its input entities, and a hidden identifier,
which keys them. An item keeps its identifier as it is renamed, moved, or
edited, so its entities stay with it. The editor gives an item its identifier
when it is added.

An item can also have a device of its own, such as a zone of a climate system.
The device's name is its kind and the item's identifier, so the device stays
with the item as it is renamed or moved and goes when the item is removed.
"""

from collections.abc import Mapping, Sequence
import secrets
from typing import Final, Literal, NewType

CONF_ITEM_ID: Final = "id"

# The name of a device that stands for one list item: its kind, a dot, and the item's identifier
ItemDeviceName = NewType("ItemDeviceName", str)

ITEM_DEVICE_SEPARATOR: Final = "."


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


def item_device_name(kind: str, item_id: str) -> ItemDeviceName:
    """Return the name of the device of kind ``kind`` that stands for the item ``item_id``."""
    return ItemDeviceName(f"{kind}{ITEM_DEVICE_SEPARATOR}{item_id}")


def split_item_device_name(device_name: str) -> tuple[str, str] | None:
    """Return the kind and item identifier of an item's device, or None for any other device."""
    kind, separator, item_id = device_name.partition(ITEM_DEVICE_SEPARATOR)
    return (kind, item_id) if separator and item_id else None


def find_list_item(data: Mapping[str, object], item_id: str) -> Mapping[str, object] | None:
    """Return the item of any of a config's lists whose identifier is ``item_id``, or None."""
    for value in data.values():
        if isinstance(value, list | tuple):
            for item in value:
                if isinstance(item, Mapping) and item.get(CONF_ITEM_ID) == item_id:
                    return item
    return None


__all__ = [
    "CONF_ITEM_ID",
    "ITEM_DEVICE_SEPARATOR",
    "ItemDeviceName",
    "find_list_item",
    "item_device_name",
    "item_name_problem",
    "new_item_id",
    "split_item_device_name",
    "with_item_ids",
]
