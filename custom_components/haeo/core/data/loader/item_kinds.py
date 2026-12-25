"""Find the names that tell kinds of a sensor's items apart, and when each kind counts.

A price list can have final prices followed by predicted ones, with a name on
each item that says which it is. The input's form shows these as sections of
a timeline, for the user to mark.
"""

from collections.abc import Mapping, Sequence
from datetime import tzinfo
from itertools import groupby
from typing import Final, TypedDict, TypeGuard

from custom_components.haeo.core.schema.entity_value import SourceAttributes

from .attribute_sources import Render, SourceReadError, held_until, read_items, source_attributes

# A name that changes more often says something about each item, such as its tariff
_MAX_SECTIONS: Final = 6


class KindSection(TypedDict):
    """A stretch of time in which a sensor's items are all of one kind."""

    value: str | bool
    start: float
    end: float


class ItemKinds(TypedDict):
    """A name every item has, and the sections its values split the time in."""

    name: str
    sections: list[KindSection]


def item_kinds(
    state_attributes: Mapping[str, object], source: SourceAttributes, render: Render, time_zone: tzinfo
) -> list[ItemKinds]:
    """Return the names that can tell kinds of a sensor's items apart, in the order an item has them.

    There are none while the items cannot be read.
    """
    try:
        read = read_items(state_attributes, source_attributes(source), render, time_zone)
    except SourceReadError:
        return []
    items = [item for item, _ in read if isinstance(item, Mapping)]
    if len(items) != len(read):
        return []
    periods = [
        (start, until)
        for (_, (start, *_)), until in zip(
            read, held_until([(start, end, value, True) for _, (start, end, value, *_) in read]), strict=True
        )
    ]
    kinds: list[ItemKinds] = [
        {"name": name, "sections": _sections(values, periods)}
        for name in items[0]
        if _are_kinds(values := [item.get(name) for item in items])
    ]
    return [kind for kind in kinds if len(kind["sections"]) <= _MAX_SECTIONS]


def _are_kinds(values: Sequence[object]) -> TypeGuard[Sequence[str | bool]]:
    """Return whether every value is a word or yes or no, rather than a number, a time, or missing."""
    return all(isinstance(value, bool) or (isinstance(value, str) and value[:1].isalpha()) for value in values)


def _sections(values: Sequence[str | bool], periods: Sequence[tuple[float, float]]) -> list[KindSection]:
    """Return the stretches of time in which the value stays the same."""
    lasting = [(value, start, end) for value, (start, end) in zip(values, periods, strict=True) if end > start]
    sections: list[KindSection] = []
    for value, group in groupby(lasting, key=lambda item: item[0]):
        run = list(group)
        sections.append({"value": value, "start": run[0][1], "end": run[-1][2]})
    return sections


__all__ = ["ItemKinds", "KindSection", "item_kinds"]
