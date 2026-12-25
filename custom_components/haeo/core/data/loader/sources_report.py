"""Describe the series an input makes from its sensors' attributes: what each sensor gives, and what looks wrong.

The input's form shows this while it is filled in. It reads the sensors
exactly as the loader does, so what it describes is what the optimizer gets.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from itertools import groupby
from typing import Final, Literal, NotRequired, TypedDict

from custom_components.haeo.core.data.util.input_values import NEGATIVE_TOLERANCE, InputError
from custom_components.haeo.core.data.util.series_segments import (
    RULES,
    SAME_TIME,
    Segment,
    Segments,
    holes,
    overlaps,
    published_until,
    segment_points,
)
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.entity_value import (
    USE_APPEND,
    USE_AVERAGE,
    USE_BASE,
    USE_FILL_GAPS,
    EntityValue,
)

from .attribute_sources import (
    AttributeReading,
    SourceError,
    input_sources,
    item_periods,
    source_segments,
    tells_published,
)
from .extractors.haeo import InterpolationMode

# How far two sources' values lie apart on average, as a share of the size of the values, before they count as differing
_DIFFERENCE_SHARE: Final = 0.05

_DAY: Final = 86400
# How far the clock changing makes a day longer or shorter
_CLOCK_CHANGE: Final = 3600

SOURCE_UNAVAILABLE: Final = "source_unavailable"
"""The error of a sensor that has no reading now, which it can have later."""

type Span = tuple[float, float]
"""A stretch of time, in POSIX seconds."""

type Point = tuple[float, float]


class SourceWarning(TypedDict):
    """Something that may not be what the user means, which ``key`` names, with what its text needs."""

    key: Literal[
        "adds_nothing",
        "different_steps",
        "differs",
        "fill_without_end",
        "hole",
        "never_meets",
        "no_end",
        "overlap",
        "past",
    ]
    spans: NotRequired[list[Span]]
    until: NotRequired[float]
    steps: NotRequired[tuple[float, float]]
    difference: NotRequired[float]


class ItemStep(TypedDict):
    """How long each item lasts from a time on."""

    start: float
    seconds: float


class SeriesPiece(TypedDict):
    """A stretch of a series that is published or estimated as a whole, and the sensor that gives it."""

    source: str
    points: list[Point]
    published: bool


class SourceReport(TypedDict):
    """What one sensor gives, in base units, or the error that keeps it from being read."""

    error: NotRequired[SourceError]
    count: int
    steps: list[ItemStep]
    pieces: list[SeriesPiece]
    used: list[Span]
    warnings: list[SourceWarning]


class SourcesReport(TypedDict):
    """What an input's sensors give and the one series they make, which is empty while a sensor has an error.

    When the input says which values are published, ``published_until`` is until
    when they are from now on, or None when none is from now on. It is left
    out when the value now is estimated and later ones are published.
    """

    sources: dict[str, SourceReport]
    pieces: list[SeriesPiece]
    warnings: list[SourceWarning]
    published_until: NotRequired[float | None]


def describe_sources(
    value: EntityValue,
    readings: Mapping[str, AttributeReading],
    *,
    output_type: OutputType,
    non_negative: bool,
    now: float,
) -> SourcesReport:
    """Describe the series an input makes from what was read of its sensors.

    A sensor without a reading is reported as unavailable. With an error in
    any sensor, or without exactly one base, there is no series to describe.
    """
    sources: dict[str, SourceReport] = {}
    segments: dict[str, Segments] = {}
    for entity_id in input_sources(value):
        found = _read(readings.get(entity_id), output_type, non_negative=non_negative)
        if isinstance(found, dict):
            sources[entity_id] = {"error": found, "count": 0, "steps": [], "pieces": [], "used": [], "warnings": []}
            continue
        reading = readings[entity_id]
        segments[entity_id] = found
        sources[entity_id] = {
            "count": len(reading["items"]),
            "steps": _steps(reading),
            "pieces": _pieces(found, lambda _segment, entity_id=entity_id: entity_id),
            "used": [],
            "warnings": _source_warnings(reading, found, now),
        }
    uses = [source["use_as"] for source in input_sources(value).values()]
    if len(segments) != len(sources) or uses.count(USE_BASE) != 1:
        return {"sources": sources, "pieces": [], "warnings": []}
    return _describe_combined(value, readings, segments, sources, now)


def _read(
    reading: AttributeReading | None, output_type: OutputType, *, non_negative: bool
) -> list[Segment] | SourceError:
    """Return a sensor's series, or why it has none."""
    if reading is None:
        return {"key": SOURCE_UNAVAILABLE, "placeholders": {}}
    if (error := reading.get("error")) is not None:
        return error
    try:
        segments = list(source_segments(reading, output_type))
    except InputError as err:
        return {"key": err.translation_key, "placeholders": err.translation_placeholders}
    lowest = min(min(segment.start_value, segment.end_value) for segment in segments)
    if non_negative and lowest < -NEGATIVE_TOLERANCE:
        return {"key": "negative_input_value", "placeholders": {"value": f"{lowest:g}"}}
    return segments


def _steps(reading: AttributeReading) -> list[ItemStep]:
    """Return how long the items last, with an entry each time that changes."""
    return [
        {"start": next(items)[0], "seconds": seconds}
        for seconds, items in groupby(item_periods(reading), key=lambda period: _length(*period))
    ]


def _length(start: float, end: float) -> float:
    """Return how long an item lasts in whole minutes, and a day whether or not the clock changes in it."""
    seconds = end - start
    if abs(seconds - _DAY) <= _CLOCK_CHANGE:
        return _DAY
    return round(seconds / SAME_TIME) * SAME_TIME or seconds


def _holds_without_end(reading: AttributeReading) -> bool:
    """Return whether each value counts until the next, with nothing saying when it stops."""
    source = reading["attributes"]
    return "end" not in source and source["interpolation"] == InterpolationMode.PREVIOUS


def _source_warnings(reading: AttributeReading, segments: Segments, now: float) -> list[SourceWarning]:
    """Return what may be wrong with a sensor whatever it is combined with."""
    warnings: list[SourceWarning] = []
    if _holds_without_end(reading):
        warnings.append({"key": "no_end", "until": segments[-1].end})
    if segments[-1].end <= now:
        warnings.append({"key": "past", "until": segments[-1].end})
    return warnings


def _describe_combined(
    value: EntityValue,
    readings: Mapping[str, AttributeReading],
    segments: Mapping[str, Segments],
    sources: dict[str, SourceReport],
    now: float,
) -> SourcesReport:
    """Apply each sensor's rule in order, adding to its report when it is used and what may be wrong with that."""
    (base, _), *others = input_sources(value).items()
    combined = segments[base]
    sources[base]["used"] = _spans((segment.start, segment.end) for segment in combined)
    base_steps = [step["seconds"] for step in sources[base]["steps"]]
    for entity_id, source in others:
        other, use = segments[entity_id], source["use_as"]
        both = overlaps(combined, other)
        shared = _spans((ours.start, ours.end) for ours, _ in both)
        result = RULES[use](combined, other)
        report = sources[entity_id]
        report["used"] = _spans(sorted([*_outside(result, combined), *(shared if use == USE_AVERAGE else [])]))
        warnings = report["warnings"]
        if not report["used"]:
            warnings.append({"key": "adds_nothing"})
        if use == USE_APPEND and shared:
            warnings.append({"key": "overlap", "spans": shared})
        if use == USE_AVERAGE and not shared:
            warnings.append({"key": "never_meets"})
        if use == USE_FILL_GAPS and _holds_without_end(readings[base]):
            warnings.append({"key": "fill_without_end"})
        if (step := _other_step(readings[entity_id], report["used"], base_steps)) is not None:
            warnings.append({"key": "different_steps", "steps": (base_steps[0], step)})
        if shared and (difference := _difference(both)) is not None:
            warnings.append({"key": "differs", "difference": difference})
        combined = result

    unfilled = _unfilled(combined, readings, segments)
    described: SourcesReport = {
        "sources": sources,
        "pieces": _pieces(combined, _source_of(sources)),
        "warnings": [{"key": "hole", "spans": unfilled}] if unfilled else [],
    }
    if tells_published(value):
        until = published_until(combined, now)
        if until is not None or not any(segment.published and segment.end > now for segment in combined):
            described["published_until"] = until
    return described


def _other_step(reading: AttributeReading, used: Sequence[Span], steps: Sequence[float]) -> float | None:
    """Return how long the first item used lasts that is not as long as one of ``steps``, or None when all are."""
    return next(
        (
            length
            for start, end in item_periods(reading)
            if (length := _length(start, end)) not in steps
            and any(start < used_until and used_from < end for used_from, used_until in used)
        ),
        None,
    )


def _spans(stretches: Iterable[Span]) -> list[Span]:
    """Return stretches in time order with those that follow on from each other joined, leaving out moments."""
    spans: list[Span] = []
    for start, end in stretches:
        if spans and start - spans[-1][1] < SAME_TIME:
            spans[-1] = (spans[-1][0], end)
        else:
            spans.append((start, end))
    return [(start, end) for start, end in spans if end - start >= SAME_TIME]


def _outside(segments: Segments, other: Segments) -> list[Span]:
    """Return when a series made from ``other`` has a value and ``other`` has none."""
    taken = {ours.start for ours, _ in overlaps(segments, other)}
    return [(segment.start, segment.end) for segment in segments if segment.start not in taken]


def _difference(both: Sequence[tuple[Segment, Segment]]) -> float | None:
    """Return how much higher the second series is on average where both have a value, or None when they are close."""
    total = sum(ours.end - ours.start for ours, _ in both)
    difference = size = 0.0
    for ours, theirs in both:
        share = (ours.end - ours.start) / total
        mean, other_mean = ((segment.start_value + segment.end_value) / 2 for segment in (ours, theirs))
        difference += (other_mean - mean) * share
        size += max(abs(mean), abs(other_mean)) * share
    return difference if abs(difference) > _DIFFERENCE_SHARE * size else None


def _unfilled(
    combined: Segments, readings: Mapping[str, AttributeReading], segments: Mapping[str, Segments]
) -> list[Span]:
    """Return the holes in a series.

    Values that go to the next, rather than hold, end at a sensor's last
    time, so up to one step from there to the next sensor is no hole: the
    value carries on across it as it does between two items.
    """
    carries_on = {
        source[-1].end: source[-1].end - source[-1].start
        for entity_id, source in segments.items()
        if readings[entity_id]["attributes"]["interpolation"] != InterpolationMode.PREVIOUS
    }
    return [(start, end) for start, end in _spans(holes(combined)) if end - start > carries_on.get(start, 0)]


def _source_of(sources: Mapping[str, SourceReport]) -> Callable[[Segment], str]:
    """Return how to tell which sensor gives a segment of the one series, the last one applied where several do."""

    def source_of(segment: Segment) -> str:
        base, *others = sources
        return next(
            (
                entity_id
                for entity_id in reversed(others)
                if any(start < segment.end and segment.start < end for start, end in sources[entity_id]["used"])
            ),
            base,
        )

    return source_of


def _pieces(series: Segments, source_of: Callable[[Segment], str]) -> list[SeriesPiece]:
    """Return a series split by the sensor that gives it, and by whether it is published."""
    pieces: list[SeriesPiece] = []
    for (source, published), segments in groupby(series, key=lambda segment: (source_of(segment), segment.published)):
        # A hole ends a piece, so nothing is drawn across it
        run: list[Segment] = []
        for segment in segments:
            if run and segment.start - run[-1].end >= SAME_TIME:
                pieces.append({"source": source, "points": list(segment_points(run)), "published": published})
                run = []
            run.append(segment)
        pieces.append({"source": source, "points": list(segment_points(run)), "published": published})
    return pieces


__all__ = [
    "SOURCE_UNAVAILABLE",
    "SeriesPiece",
    "SourceReport",
    "SourceWarning",
    "SourcesReport",
    "describe_sources",
]
