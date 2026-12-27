"""Tests for finding what tells kinds of a sensor's items apart."""

from collections.abc import Mapping
from datetime import UTC
import re

import pytest

from custom_components.haeo.core.data.loader.attribute_sources import SourceReadError
from custom_components.haeo.core.data.loader.item_kinds import item_kinds
from custom_components.haeo.core.schema.entity_value import SourceAttributes

HOUR = 3600
SOURCE: SourceAttributes = {
    "attribute": ["today", "tomorrow"],
    "time": "{{ value.at }}",
    "value": "{{ value.price }}",
    "unit": "EUR/kWh",
    "interpolation": "previous",
    "use_as": "base",
}


def _render(template: str, item: object) -> str:
    """Render a template that names one key of an item, standing in for Home Assistant."""
    match = re.fullmatch(r"\{\{ value\.(\w+) \}\}", template)
    assert match is not None
    if not isinstance(item, Mapping) or match[1] not in item:
        raise SourceReadError(key="source_template_failed", error="no such name")
    return str(item[match[1]])


def _hour(hour: int) -> str:
    return f"2026-12-22T{hour:02}:00:00+00:00"


def _sections(items: list[dict[str, object]], source: SourceAttributes = SOURCE) -> dict[str, list[tuple[object, ...]]]:
    """Return each name's sections as their value and the hours they start and end."""
    kinds = item_kinds({"today": items}, source, _render, UTC)
    midnight = kinds[0]["sections"][0]["start"] // (24 * HOUR) * (24 * HOUR) if kinds else 0
    return {
        kind["name"]: [
            (section["value"], (section["start"] - midnight) / HOUR, (section["end"] - midnight) / HOUR)
            for section in kind["sections"]
        ]
        for kind in kinds
    }


def _items(name: str, *values: object) -> list[dict[str, object]]:
    return [{"at": _hour(hour), "price": 0.1, name: value} for hour, value in enumerate(values)]


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        pytest.param(["market", "market", "forecast"], [("market", 0, 2), ("forecast", 2, 3)], id="words"),
        pytest.param([True, False, False], [(True, 0, 1), (False, 1, 3)], id="yes_or_no"),
        pytest.param(["a", "b", "a"], [("a", 0, 1), ("b", 1, 2), ("a", 2, 3)], id="a_kind_that_comes_back"),
        pytest.param(["market", "market"], [("market", 0, 2)], id="one_kind"),
    ],
)
def test_each_stretch_of_a_kind_is_a_section(values: list[object], expected: list[tuple[object, ...]]) -> None:
    """Items of one kind that follow on from each other are one section."""
    assert _sections(_items("source", *values)) == {"source": expected}


@pytest.mark.parametrize(
    "values",
    [
        pytest.param([1, 1, 2], id="numbers"),
        pytest.param(["2026-12-22", "2026-12-23"], id="dates"),
        pytest.param(["0.1", "0.2"], id="numbers_as_text"),
        pytest.param(["", "market"], id="empty"),
        pytest.param(["market", None], id="missing"),
        pytest.param([["market"], ["forecast"]], id="lists"),
        pytest.param(["peak", "low"] * 4, id="changes_all_the_time"),
    ],
)
def test_other_names_tell_no_kinds_apart(values: list[object]) -> None:
    """A name that says something about each item, rather than of what kind it is, is left out."""
    assert _sections(_items("source", *values)) == {}


def test_sections_follow_the_time_of_the_items() -> None:
    """Sections are in time order whatever the order of the items, and end where their last item does."""
    items: list[dict[str, object]] = [
        {"at": _hour(5), "to": _hour(7), "price": 1, "type": "estimate"},
        {"at": _hour(1), "to": _hour(2), "price": 1, "type": "final"},
        # Of two items at one time, the first lasts no time
        {"at": _hour(3), "to": _hour(4), "price": 1, "type": "replaced"},
        {"at": _hour(3), "to": _hour(4), "price": 1, "type": "final"},
    ]

    assert _sections(items, {**SOURCE, "end": "{{ value.to }}"}) == {"type": [("final", 1, 4), ("estimate", 5, 7)]}


@pytest.mark.parametrize(
    "attributes",
    [
        pytest.param({}, id="no_items"),
        pytest.param({"today": [{"price": 1}]}, id="wrong_name"),
        pytest.param({"today": {_hour(0): 1, _hour(1): 2}}, id="table"),
    ],
)
def test_no_kinds_without_items_that_have_names(attributes: dict[str, object]) -> None:
    """Items that cannot be read, or have only a time and value, are of no kind."""
    source: SourceAttributes = {**SOURCE, "time": "{{ value.time }}", "value": "{{ value.value }}"}

    assert item_kinds(attributes, source, _render, UTC) == []


def test_no_kinds_among_items_that_are_not_mappings() -> None:
    """Items that are plain numbers have no names."""

    def render(template: str, item: object) -> str:
        return str(item) if "at" in template else "1"

    assert item_kinds({"today": [0, HOUR]}, SOURCE, render, UTC) == []
