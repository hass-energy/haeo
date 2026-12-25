"""Tests for combining series that know where they have no value."""

from collections.abc import Callable
from itertools import pairwise

import pytest

from custom_components.haeo.core.data.util.series_segments import (
    Segment,
    Segments,
    append,
    average,
    fill_gaps,
    holes,
    overlaps,
    published_until,
    segment_points,
)


def _steps(*blocks: tuple[float, float, float]) -> list[Segment]:
    """Return segments that each hold one value."""
    return [Segment(start, end, value, value) for start, end, value in blocks]


def _value_at(segments: Segments, time: float) -> float | None:
    """Return a series's value within a segment, or None where it has none, read independently of the rules."""
    for start, end, start_value, end_value, _ in segments:
        if start <= time < end:
            return start_value + (end_value - start_value) * (time - start) / (end - start)
    return None


def _first(ours: float | None, theirs: float | None) -> float | None:
    return theirs if ours is None else ours


def _mean(ours: float | None, theirs: float | None) -> float | None:
    if ours is None or theirs is None:
        return _first(ours, theirs)
    return (ours + theirs) / 2


HOURS = _steps((0, 60, 1), (60, 120, 2), (120, 180, 3))
QUARTERS = _steps(*((start, start + 15, start / 10) for start in range(0, 180, 15)))
# Starts late, has a hole from 60 to 90, and ends before the others
HOLED = _steps((30, 60, 5), (90, 100, 7))
RAMPS = [Segment(0, 60, 0, 6), Segment(60, 120, 6, 0), Segment(120, 240, 0, 12)]
LATER = _steps((200, 260, 9))

PAIRS = [
    pytest.param(HOURS, QUARTERS, id="hours_with_quarters"),
    pytest.param(QUARTERS, HOURS, id="quarters_with_hours"),
    pytest.param(HOLED, HOURS, id="base_with_a_hole"),
    pytest.param(HOURS, HOLED, id="other_with_a_hole"),
    pytest.param(HOLED, RAMPS, id="steps_with_ramps"),
    pytest.param(RAMPS, HOLED, id="ramps_with_steps"),
    pytest.param(HOURS, LATER, id="other_starts_after_the_base"),
    pytest.param(LATER, HOURS, id="other_ends_before_the_base"),
    pytest.param(HOURS, HOURS, id="the_same_times"),
]


@pytest.mark.parametrize(
    ("rule", "expected"), [pytest.param(fill_gaps, _first, id="fill_gaps"), pytest.param(average, _mean, id="average")]
)
@pytest.mark.parametrize(("base", "other"), PAIRS)
def test_rules_that_combine_every_time(
    rule: Callable[[Segments, Segments], Segments],
    expected: Callable[[float | None, float | None], float | None],
    base: Segments,
    other: Segments,
) -> None:
    """At every minute the combined series has the value the rule gives for the two values there."""
    combined = rule(base, other)

    assert all(before.end <= after.start for before, after in pairwise(combined))
    for minute in range(270):
        time = minute + 0.5
        assert _value_at(combined, time) == pytest.approx(expected(_value_at(base, time), _value_at(other, time)))


@pytest.mark.parametrize(("base", "other"), PAIRS)
def test_append_only_uses_the_other_after_the_base_ends(base: Segments, other: Segments) -> None:
    """The base counts until its end, holes included, and the other series counts from there."""
    combined = append(base, other)
    end = base[-1].end

    for minute in range(270):
        time = minute + 0.5
        assert _value_at(combined, time) == pytest.approx(_value_at(base if time < end else other, time))


def test_append_takes_over_within_a_period() -> None:
    """A period already running where the base ends keeps its value from there."""
    assert append(_steps((0, 30, 1)), HOURS) == _steps((0, 30, 1), (30, 60, 1), (60, 120, 2), (120, 180, 3))


def test_append_with_nothing_to_add() -> None:
    """A series that ends no later than the base adds nothing."""
    assert append(HOURS, HOLED) == HOURS


def test_rules_apply_to_the_result_so_far() -> None:
    """Each further series combines with what the ones before it made."""
    assert append(append(_steps((0, 10, 1)), _steps((0, 20, 2))), _steps((0, 30, 3))) == _steps(
        (0, 10, 1), (10, 20, 2), (20, 30, 3)
    )


def test_holes_and_overlaps() -> None:
    """A hole is a time without a value within a series, and an overlap a time at which both have one."""
    assert holes(HOURS) == []
    assert holes(HOLED) == [(60, 90)]
    assert [(ours.start, ours.end) for ours, _ in overlaps(HOLED, HOURS)] == [(30, 60), (90, 100)]
    assert overlaps(HOURS, LATER) == []


def test_points_step_only_where_the_value_does() -> None:
    """A step is two points at one time, and a value that carries on is one."""
    assert segment_points(RAMPS) == [(0, 0), (60, 6), (120, 0), (240, 12)]
    assert segment_points(_steps((0, 10, 1), (10, 20, 2))) == [(0, 1), (10, 1), (10, 2), (20, 2)]


def _estimated(segments: Segments) -> list[Segment]:
    return [segment._replace(published=False) for segment in segments]


def _published_at(segments: Segments, time: float) -> bool | None:
    """Return whether a series is published at a time, or None where it has no value."""
    return next((segment.published for segment in segments if segment.start <= time < segment.end), None)


@pytest.mark.parametrize("published_base", [True, False])
@pytest.mark.parametrize(("base", "other"), PAIRS)
def test_rules_keep_which_values_are_published(base: Segments, other: Segments, *, published_base: bool) -> None:
    """A value stays published or estimated as in its own series, and an average is estimated when either value is."""
    marked = (base, _estimated(other)) if published_base else (_estimated(base), other)

    for minute in range(270):
        time = minute + 0.5
        ours, theirs = (_published_at(series, time) for series in marked)
        first = theirs if ours is None else ours
        both = None not in (ours, theirs)
        assert _published_at(fill_gaps(*marked), time) == first
        assert _published_at(average(*marked), time) == (False if both else first)
        assert _published_at(append(*marked), time) == (ours if time < base[-1].end else theirs)


@pytest.mark.parametrize(
    ("segments", "now", "expected"),
    [
        pytest.param(HOURS, 30, 180, id="all_published"),
        pytest.param([*HOURS, *_estimated(LATER)], 30, 180, id="estimated_after_a_hole"),
        pytest.param(append(HOURS, _estimated(RAMPS)), 30, 180, id="then_estimated"),
        pytest.param(append(HOURS, _estimated(RAMPS)), 180, None, id="now_estimated"),
        pytest.param(append(_estimated(_steps((0, 60, 1))), HOURS), 30, None, id="published_only_later"),
        pytest.param(_steps((0, 60, 1), (120, 180, 2)), 30, 60, id="until_a_hole"),
        pytest.param(_steps((0, 60, 1), (120, 180, 2)), 90, 180, id="within_a_minute_of_the_next_value"),
        pytest.param(LATER, 0, None, id="no_value_now"),
        pytest.param(_steps((0, 3599, 1), (3600, 7200, 2)), 0, 7200, id="ends_a_second_early"),
        pytest.param(HOURS, 180, None, id="ended"),
    ],
)
def test_published_until(segments: Segments, now: float, expected: float | None) -> None:
    """A series is published from now until its first estimated value or time without a value."""
    assert published_until(segments, now) == expected
