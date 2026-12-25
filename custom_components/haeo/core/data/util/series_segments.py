"""Series as segments, which know where they have a value and where they have none.

A series of points cannot say that nothing is known between two of them, and
so cannot tell where another series should take over. A segment runs from
one time to another, its value going in a straight line between the two.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from itertools import pairwise
from typing import Final, NamedTuple

from custom_components.haeo.core.schema.entity_value import USE_APPEND, USE_AVERAGE, USE_FILL_GAPS

from . import ForecastSeries

# Times less than a minute apart are one: sources state a period's end as 11:59:59 as well as 12:00:00
SAME_TIME: Final = 60


class Segment(NamedTuple):
    """A stretch of a series, whose value goes in a straight line from its start to its end.

    Its value is ``published``, or estimated.
    """

    start: float
    end: float
    start_value: float
    end_value: float
    published: bool = True

    def between(self, start: float, end: float) -> "Segment":
        """Return the part of the segment between two times within it."""
        return Segment(start, end, self._value_at(start), self._value_at(end), self.published)

    def _value_at(self, time: float) -> float:
        if self.start_value == self.end_value:
            return self.start_value
        share = (time - self.start) / (self.end - self.start)
        return self.start_value + share * (self.end_value - self.start_value)


type Segments = Sequence[Segment]
"""Segments in time order that do not overlap."""


def append(base: Segments, other: Segments) -> Segments:
    """Return the base, then the other series from where the base ends."""
    end = base[-1].end
    return [*base, *(segment.between(max(segment.start, end), segment.end) for segment in other if segment.end > end)]


def fill_gaps(base: Segments, other: Segments) -> Segments:
    """Return the base, with the other series wherever the base has no value."""
    return _combine(base, other, lambda ours, _theirs: ours)


def average(base: Segments, other: Segments) -> Segments:
    """Return the average of the two series where both have a value, and the one that has a value elsewhere.

    An average with an estimated value is estimated.
    """
    return _combine(
        base,
        other,
        lambda ours, theirs: Segment(
            ours.start,
            ours.end,
            (ours.start_value + theirs.start_value) / 2,
            (ours.end_value + theirs.end_value) / 2,
            ours.published and theirs.published,
        ),
    )


RULES: Final[Mapping[str, Callable[[Segments, Segments], Segments]]] = {
    USE_APPEND: append,
    USE_FILL_GAPS: fill_gaps,
    USE_AVERAGE: average,
}
"""What to do with a source that is not the base, by its ``use_as``."""


def overlaps(base: Segments, other: Segments) -> list[tuple[Segment, Segment]]:
    """Return both series' segments over each stretch where the two have a value."""
    return [(ours, theirs) for ours, theirs in _side_by_side(base, other) if ours is not None and theirs is not None]


def holes(segments: Segments) -> list[tuple[float, float]]:
    """Return when a series has no value between its start and its end."""
    return [(before.end, after.start) for before, after in pairwise(segments) if before.end < after.start]


def published_until(segments: Segments, now: float) -> float | None:
    """Return until when a series is published from now on, or None when its value now is not.

    An estimated value ends that, and so does a time without a value.
    """
    until: float | None = None
    for segment in segments:
        if segment.end > now:
            if not segment.published or segment.start - (now if until is None else until) >= SAME_TIME:
                break
            until = segment.end
    return until


def segment_points(segments: Segments) -> ForecastSeries:
    """Return the points of a series, two at one time where its value steps."""
    points: list[tuple[float, float]] = []
    for segment in segments:
        points.extend(
            point
            for point in ((segment.start, segment.start_value), (segment.end, segment.end_value))
            if not points or point != points[-1]
        )
    return points


def _combine(base: Segments, other: Segments, both: Callable[[Segment, Segment], Segment]) -> Segments:
    """Return the one series that has a value, or what ``both`` makes of the two where both have."""
    combined: list[Segment] = []
    for ours, theirs in _side_by_side(base, other):
        if ours is not None and theirs is not None:
            combined.append(both(ours, theirs))
        elif (only := ours or theirs) is not None:
            combined.append(only)
    return combined


def _side_by_side(base: Segments, other: Segments) -> Iterable[tuple[Segment | None, Segment | None]]:
    """Yield both series between every two times either has one, with None where a series has no value."""
    times = sorted({time for segment in (*base, *other) for time in (segment.start, segment.end)})
    stretches = list(pairwise(times))
    return zip(_over(base, stretches), _over(other, stretches), strict=True)


def _over(segments: Segments, stretches: Iterable[tuple[float, float]]) -> Iterable[Segment | None]:
    """Yield a series over each stretch, none of which reaches past the end of a segment."""
    remaining = iter(segments)
    segment = next(remaining, None)
    for start, end in stretches:
        while segment is not None and segment.end <= start:
            segment = next(remaining, None)
        yield segment.between(start, end) if segment is not None and segment.start <= start else None


__all__ = [
    "RULES",
    "SAME_TIME",
    "Segment",
    "Segments",
    "append",
    "average",
    "fill_gaps",
    "holes",
    "overlaps",
    "published_until",
    "segment_points",
]
