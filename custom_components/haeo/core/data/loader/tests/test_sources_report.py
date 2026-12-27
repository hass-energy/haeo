"""Tests for describing the series an input makes from its sensors' attributes."""

from collections.abc import Mapping, Sequence

import pytest

from custom_components.haeo.core.data.loader.attribute_sources import AttributeReading
from custom_components.haeo.core.data.loader.sources_report import (
    SourceReport,
    SourcesReport,
    SourceWarning,
    describe_sources,
)
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.entity_value import SourceAttributes, SourceUse, as_entity_value

HOUR = 3600
QUARTER = 900
DAY = 24 * HOUR

BASE = "sensor.base"
OTHER = "sensor.other"
THIRD = "sensor.third"


def _reading(
    use_as: SourceUse,
    start: float,
    values: Sequence[float],
    *,
    step: float = HOUR,
    end: bool = True,
    interpolation: str = "previous",
    unit: str = "€/kWh",
) -> AttributeReading:
    """Return a reading with an item for each value, one step apart from ``start``."""
    source: SourceAttributes = {
        "attribute": ["items"],
        "time": "{{ value.from }}",
        "value": "{{ value.amount }}",
        "unit": unit,
        "interpolation": interpolation,
        "use_as": use_as,
    }
    if end:
        source["end"] = "{{ value.to }}"
    items = [
        (start + index * step, start + (index + 1) * step if end else None, value) for index, value in enumerate(values)
    ]
    return {"attributes": source, "items": items}


def _describe(
    readings: Mapping[str, AttributeReading],
    *,
    output_type: OutputType = OutputType.PRICE,
    non_negative: bool = False,
    now: float = 0,
) -> SourcesReport:
    value = as_entity_value(
        list(readings), attributes={entity_id: reading["attributes"] for entity_id, reading in readings.items()}
    )
    return describe_sources(value, readings, output_type=output_type, non_negative=non_negative, now=now)


def _warnings(source: SourceReport) -> dict[str, SourceWarning]:
    return {warning["key"]: warning for warning in source["warnings"]}


def test_one_sensor_is_the_whole_series() -> None:
    """A sensor alone gives the series, with how many items it has and how long each lasts."""
    reading = _reading("base", 0, [0.1, 0.2], step=QUARTER)
    hourly = _reading("base", 2 * QUARTER, [0.3, 0.4])
    report = _describe({BASE: {**reading, "items": [*reading["items"], *hourly["items"]]}})

    source = report["sources"][BASE]
    assert source["count"] == 4
    assert source["steps"] == [{"start": 0, "seconds": QUARTER}, {"start": 2 * QUARTER, "seconds": HOUR}]
    assert source["used"] == [(0, 2 * QUARTER + 2 * HOUR)]
    assert source["warnings"] == []
    assert "error" not in source
    assert report["pieces"] == source["pieces"]
    assert [(piece["source"], piece["published"]) for piece in report["pieces"]] == [(BASE, True)]
    assert "published_until" not in report
    assert report["warnings"] == []


@pytest.mark.parametrize(
    ("use_as", "used", "sources"),
    [
        pytest.param("append", [(4 * HOUR, 6 * HOUR)], [BASE, OTHER], id="append"),
        pytest.param("fill_gaps", [(0, 2 * HOUR), (4 * HOUR, 6 * HOUR)], [OTHER, BASE, OTHER], id="fill_gaps"),
        pytest.param("average", [(0, 6 * HOUR)], [OTHER], id="average"),
    ],
)
def test_says_when_a_sensor_is_used(use_as: SourceUse, used: list[tuple[float, float]], sources: list[str]) -> None:
    """A sensor is used where its rule takes its values, and gives the series there."""
    report = _describe({OTHER: _reading(use_as, 0, [1.0] * 6), BASE: _reading("base", 2 * HOUR, [1.0] * 2)})

    assert report["sources"][OTHER]["used"] == used
    assert report["sources"][BASE]["used"] == [(2 * HOUR, 4 * HOUR)]
    assert [piece["source"] for piece in report["pieces"]] == sources


def test_three_sensors_apply_in_order() -> None:
    """Each sensor is used where its rule takes its values from the series so far."""
    report = _describe(
        {
            BASE: _reading("base", 0, [1.0]),
            OTHER: _reading("append", 0, [1.0, 1.0]),
            THIRD: _reading("append", 0, [1.0, 1.0, 1.0]),
        }
    )

    assert [source["used"] for source in report["sources"].values()] == [
        [(0, HOUR)],
        [(HOUR, 2 * HOUR)],
        [(2 * HOUR, 3 * HOUR)],
    ]
    assert [piece["source"] for piece in report["pieces"]] == [BASE, OTHER, THIRD]


# What a base of four hours at 1.0 and another sensor are warned about
@pytest.mark.parametrize(
    ("base", "other", "expected"),
    [
        pytest.param({}, _reading("append", 4 * HOUR, [1.0]), [], id="follows_on"),
        pytest.param(
            {},
            _reading("append", 0, [1.0] * 6),
            [{"key": "overlap", "spans": [(0, 4 * HOUR)]}],
            id="append_overlaps",
        ),
        pytest.param(
            {},
            _reading("append", 0, [1.0] * 4),
            [{"key": "adds_nothing"}, {"key": "overlap", "spans": [(0, 4 * HOUR)]}],
            id="append_ends_with_the_base",
        ),
        pytest.param({}, _reading("fill_gaps", 0, [1.0] * 4), [{"key": "adds_nothing"}], id="no_gaps_to_fill"),
        pytest.param({}, _reading("average", 4 * HOUR, [1.0]), [{"key": "never_meets"}], id="never_meets"),
        pytest.param({}, _reading("average", 0, [1.0]), [], id="averages"),
        pytest.param(
            {},
            _reading("append", 4 * HOUR, [1.0], step=QUARTER),
            [{"key": "different_steps", "steps": (HOUR, QUARTER)}],
            id="shorter_steps",
        ),
        pytest.param(
            {},
            _reading("append", 4 * HOUR, [1.0], step=DAY),
            [{"key": "different_steps", "steps": (HOUR, DAY)}],
            id="day_steps",
        ),
        pytest.param(
            {"end": False},
            _reading("fill_gaps", 4 * HOUR, [1.0]),
            [{"key": "fill_without_end"}],
            id="gaps_cannot_be_seen",
        ),
        pytest.param(
            {}, _reading("average", 0, [1.5]), [{"key": "differs", "difference": pytest.approx(0.5)}], id="differs"
        ),
        pytest.param({}, _reading("average", 0, [1.02]), [], id="hardly_differs"),
        pytest.param({}, _reading("append", 4 * HOUR - 1, [1.0], step=HOUR + 1), [], id="a_second_of_overlap_is_none"),
    ],
)
def test_warns_about_how_a_sensor_combines(
    base: Mapping[str, bool], other: AttributeReading, expected: list[SourceWarning]
) -> None:
    """A sensor is warned about when its rule does something the user may not expect."""
    report = _describe({BASE: _reading("base", 0, [1.0] * 4, end=base.get("end", True)), OTHER: other})

    assert report["sources"][OTHER]["warnings"] == expected


def test_steps_that_are_not_used_are_not_warned_about() -> None:
    """A sensor's other steps do not matter while the base's values are used."""
    quarters = _reading("append", 0, [1.0] * 16, step=QUARTER)
    hours = _reading("append", 4 * HOUR, [1.0])
    report = _describe(
        {BASE: _reading("base", 0, [1.0] * 4), OTHER: {**quarters, "items": [*quarters["items"], *hours["items"]]}}
    )

    assert "different_steps" not in _warnings(report["sources"][OTHER])


def test_warns_when_the_last_value_has_no_end() -> None:
    """Without an end, the last value counts for as long as the one before it, which may not be right."""
    held = _describe({BASE: _reading("base", 0, [1.0, 1.0], end=False)})
    lines = _describe({BASE: _reading("base", 0, [1.0, 1.0], end=False, interpolation="linear")})

    assert held["sources"][BASE]["warnings"] == [{"key": "no_end", "until": 2 * HOUR}]
    assert lines["sources"][BASE]["warnings"] == []


def test_warns_when_everything_is_past() -> None:
    """A series that has ended says when it did."""
    readings = {BASE: _reading("base", 0, [1.0, 1.0])}

    assert _describe(readings, now=2 * HOUR)["sources"][BASE]["warnings"] == [{"key": "past", "until": 2 * HOUR}]
    assert _describe(readings, now=2 * HOUR - 1)["sources"][BASE]["warnings"] == []


def test_a_day_is_a_day_when_the_clock_changes() -> None:
    """Day prices around a clock change have one step, though one day lasts 23 hours."""
    source = _reading("base", 0, [])["attributes"]
    items = [(0, DAY, 1.0), (DAY, 2 * DAY - HOUR, 1.0), (2 * DAY - HOUR, 3 * DAY - HOUR, 1.0)]

    report = _describe({BASE: {"attributes": source, "items": items}})

    assert report["sources"][BASE]["steps"] == [{"start": 0, "seconds": DAY}]


def _with_hole(length: float, interpolation: str = "previous") -> dict[str, AttributeReading]:
    """Return two sensors that follow on from each other after a hole."""
    return {
        BASE: _reading("base", 0, [1.0, 1.0, 1.0], end=interpolation == "previous", interpolation=interpolation),
        OTHER: _reading(
            "append", (3 if interpolation == "previous" else 2) * HOUR + length, [1.0, 1.0], interpolation="previous"
        ),
    }


def test_warns_about_a_hole_no_sensor_fills() -> None:
    """A hole is warned about once, and nothing is drawn across it."""
    report = _describe(_with_hole(HOUR))

    assert report["warnings"] == [{"key": "hole", "spans": [(3 * HOUR, 4 * HOUR)]}]
    assert [piece["points"][-1][0] for piece in report["pieces"]] == [3 * HOUR, 6 * HOUR]


@pytest.mark.parametrize(
    "readings",
    [
        pytest.param(_with_hole(1), id="period_ending_a_second_early"),
        pytest.param(_with_hole(HOUR, "linear"), id="one_step_after_a_linear_series"),
    ],
)
def test_a_value_that_carries_on_leaves_no_hole(readings: dict[str, AttributeReading]) -> None:
    """A period that ends a second early, and the step after a line's last value, are no holes."""
    assert _describe(readings)["warnings"] == []


def test_a_hole_within_one_sensor_splits_its_line() -> None:
    """A sensor with a hole of its own is drawn as two lines, and ends a second early without being split."""
    source = _reading("base", 0, [])["attributes"]
    items = [(0, HOUR - 1, 1.0), (HOUR, 2 * HOUR, 1.0), (3 * HOUR, 4 * HOUR, 1.0)]

    report = _describe({BASE: {"attributes": source, "items": items}})

    assert [(piece["points"][0][0], piece["points"][-1][0]) for piece in report["pieces"]] == [
        (0, 2 * HOUR),
        (3 * HOUR, 4 * HOUR),
    ]
    assert report["warnings"] == [{"key": "hole", "spans": [(2 * HOUR, 3 * HOUR)]}]


@pytest.mark.parametrize(
    ("reading", "key"),
    [
        pytest.param(None, "source_unavailable", id="no_reading"),
        pytest.param(
            {
                **_reading("append", 0, []),
                "error": {"key": "source_empty", "placeholders": {"attribute": "items"}},
            },
            "source_empty",
            id="not_read",
        ),
        pytest.param(_reading("append", 0, [1.0], unit="°C"), "input_unit_incompatible", id="wrong_unit"),
        pytest.param(_reading("append", 0, [-1.0], unit="kW"), "negative_input_value", id="negative"),
    ],
)
def test_a_error_in_one_sensor_leaves_no_series(reading: AttributeReading | None, key: str) -> None:
    """The sensor says what is wrong with it, and the others still say what they give."""
    source = _reading("append", 0, [])["attributes"] if reading is None else reading["attributes"]
    base = _reading("base", 0, [1.0], unit="kW")
    value = as_entity_value([BASE, OTHER], attributes={BASE: base["attributes"], OTHER: source})
    readings = {BASE: base} if reading is None else {BASE: base, OTHER: reading}

    report = describe_sources(value, readings, output_type=OutputType.POWER, non_negative=True, now=0)

    error = report["sources"][OTHER].get("error")
    assert error is not None
    assert error["key"] == key
    assert report["sources"][BASE]["count"] == 1
    assert report["pieces"] == []


def test_sensors_without_a_base_are_read_but_not_combined() -> None:
    """Before one sensor is the base, each says what it gives and there is no series."""
    report = _describe({BASE: _reading("append", 0, [1.0]), OTHER: _reading("append", 0, [1.0])})

    assert [source["count"] for source in report["sources"].values()] == [1, 1]
    assert report["pieces"] == []


def _saying(reading: AttributeReading, published: Sequence[bool]) -> AttributeReading:
    """Return a reading that says of each item whether it is published."""
    source: SourceAttributes = {**reading["attributes"], "published": "{{ value.sure }}"}
    items = [(*item, sure) for item, sure in zip(reading["items"], published, strict=True)]
    return {"attributes": source, "items": items}


def test_splits_the_series_where_estimated_values_start() -> None:
    """Known prices followed by a list with both give published pieces up to the first estimated value."""
    mixed = _saying(_reading("append", 0, [1.0] * 6), [True] * 4 + [False] * 2)
    report = _describe({BASE: _reading("base", 0, [1.0] * 3), OTHER: mixed}, now=HOUR)

    assert [(piece["source"], piece["published"], piece["points"][0][0]) for piece in report["pieces"]] == [
        (BASE, True, 0),
        (OTHER, True, 3 * HOUR),
        (OTHER, False, 4 * HOUR),
    ]
    assert [piece["published"] for piece in report["sources"][OTHER]["pieces"]] == [True, False]
    assert report.get("published_until") == 4 * HOUR


@pytest.mark.parametrize(
    ("published", "now", "expected"),
    [
        pytest.param([True, True, False], 0, {"published_until": 2 * HOUR}, id="published_now"),
        pytest.param([False] * 3, 0, {"published_until": None}, id="all_estimated"),
        pytest.param([True, False, False], HOUR, {"published_until": None}, id="all_estimated_from_now"),
        pytest.param([False, True, True], 0, {}, id="published_later"),
    ],
)
def test_says_until_when_the_series_is_published(published: list[bool], now: float, expected: dict[str, float]) -> None:
    """The time is left out when only later values are published."""
    report = _describe({BASE: _saying(_reading("base", 0, [1.0] * 3), published)}, now=now)

    assert {key: value for key, value in report.items() if key == "published_until"} == expected
