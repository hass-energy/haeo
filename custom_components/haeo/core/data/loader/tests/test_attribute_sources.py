"""Tests for making one series from the attributes of an input's sensors."""

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
import json
import re
from typing import get_args
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from conftest import FakeEntityState, FakeStateMachine
from custom_components.haeo.core.data.loader.attribute_sources import (
    ENERGY_PER_PERIOD_UNIT,
    READINGS_ATTRIBUTE,
    AttributeReading,
    SourceReadError,
    find_reading,
    keep_reading,
    load_attribute_sources,
    load_published_until,
    merge_captured_states,
    read_attributes,
    tells_published,
)
from custom_components.haeo.core.data.loader.config_loader import load_fused_sensors
from custom_components.haeo.core.data.loader.extractors.haeo import InterpolationMode
from custom_components.haeo.core.data.util.input_values import InputError
from custom_components.haeo.core.data.util.series_segments import RULES
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.entity_value import USE_BASE, SourceAttributes, SourceUse, as_entity_value

START = datetime(2026, 12, 22, tzinfo=UTC)
AMSTERDAM = ZoneInfo("Europe/Amsterdam")

MAPPED = "sensor.mapped"
OTHER = "sensor.other"

SOURCE: SourceAttributes = {
    "attribute": ["items"],
    "time": "{{ value.from }}",
    "value": "{{ value.amount }}",
    "unit": "EUR/kWh",
    "interpolation": "previous",
    "use_as": "base",
}
WITH_END: SourceAttributes = {**SOURCE, "end": "{{ value.to }}"}


def _render(template: str, item: object) -> str:
    """Render a template that names one key of an item, standing in for Home Assistant."""
    if template == "{{ broken }}":
        raise SourceReadError(key="source_template_failed", error="broken is undefined")
    match = re.fullmatch(r"\{\{ value\.(\w+) \}\}", template)
    assert match is not None
    assert isinstance(item, Mapping)
    return str(item[match[1]])


def _items(*values: float, start: datetime = START, minutes: int = 60) -> list[dict[str, object]]:
    """Return items that follow on from each other, with names HAEO does not know and one it should drop."""
    step = timedelta(minutes=minutes)
    return [
        {
            "from": (start + index * step).isoformat(),
            "to": (start + (index + 1) * step).isoformat(),
            "amount": value,
            "secret": "dropped",
        }
        for index, value in enumerate(values)
    ]


def _state(source: SourceAttributes, items: object, entity_id: str = MAPPED) -> FakeEntityState:
    """Return a sensor's state with its attributes read as an input says to."""
    attributes = {"items": items, "device_class": "energy", "unit_of_measurement": "kWh"}
    reading = read_attributes(attributes, source, _render, UTC)
    return FakeEntityState(entity_id, "7", {**attributes, READINGS_ATTRIBUTE: [reading]})


def _fused(
    sources: Mapping[str, tuple[SourceAttributes, object]],
    hours: int,
    output_type: OutputType = OutputType.PRICE,
    minutes: int = 60,
) -> list[float]:
    """Return what the optimizer reads for an input made from the sources, over a plan of whole hours."""
    value = as_entity_value(list(sources), attributes={eid: source for eid, (source, _) in sources.items()})
    sm = FakeStateMachine({eid: _state(source, items, eid) for eid, (source, items) in sources.items()})
    times = [START.timestamp() + minutes * 60 * step for step in range(hours * 60 // minutes + 1)]
    fused = load_fused_sensors(sm, value, times, output_type=output_type, boundaries=False)
    assert fused is not None
    return fused


def test_every_rule_has_a_way_to_apply_it() -> None:
    """Each use of a source is the base or has a rule."""
    assert {USE_BASE, *RULES} == set(get_args(SourceUse.__value__))


@pytest.mark.parametrize("mode", list(InterpolationMode))
@pytest.mark.parametrize("unit", ["EUR/kWh", "ct/kWh", "EUR/MWh"])
def test_reads_the_same_as_haeos_own_format(mode: InterpolationMode, unit: str) -> None:
    """A sensor read through its attributes gives the plan the same values as one in HAEO's format."""
    values = (0.5, 0.8, 0.1, 0.4, *([0.2] * 20))
    items = _items(*values)
    own = FakeEntityState(
        OTHER,
        "0",
        {
            "unit_of_measurement": unit,
            "interpolation_mode": mode.value,
            "forecast": [{"time": item["from"], "value": item["amount"]} for item in items],
        },
    )
    times = [START.timestamp() + 900 * step for step in range(4 * 23 + 1)]
    expected = load_fused_sensors(
        FakeStateMachine({OTHER: own}),
        as_entity_value([OTHER]),
        times,
        output_type=OutputType.PRICE,
        boundaries=False,
    )

    assert expected is not None
    fused = _fused({MAPPED: ({**SOURCE, "interpolation": mode.value, "unit": unit}, items)}, 23, minutes=15)

    np.testing.assert_allclose(fused, expected)


def test_a_table_of_values_by_time() -> None:
    """A table gives an item with a time and a value for each of its lines."""
    source: SourceAttributes = {**SOURCE, "time": "{{ value.time }}", "value": "{{ value.value }}"}
    table = {"2026-12-22T01:00:00+00:00": 800, "2026-12-22T00:00:00+00:00": 500}

    reading = read_attributes({"items": table}, source, _render, UTC)

    start = START.timestamp()
    assert reading["items"] == [(start, None, 500.0), (start + 3600, None, 800.0)]


def test_times_without_a_time_zone_are_local() -> None:
    """A time without a time zone is read in the given one."""
    items = [{"from": "2026-12-22 01:00", "amount": 1}, {"from": "2026-12-22 02:00", "amount": 2}]

    reading = read_attributes({"items": items}, SOURCE, _render, AMSTERDAM)

    assert [start for start, *_ in reading["items"]] == [START.timestamp(), START.timestamp() + 3600]


@pytest.mark.parametrize(
    "tomorrow",
    [
        pytest.param({}, id="missing"),
        pytest.param({"tomorrow": None}, id="none"),
        pytest.param({"tomorrow": []}, id="empty"),
    ],
)
def test_joins_lists_while_one_is_still_empty(tomorrow: dict[str, object]) -> None:
    """Several attributes read as one list in time order, and one without items yet adds none."""
    source: SourceAttributes = {**SOURCE, "attribute": ["tomorrow", "today"]}
    today = {"today": _items(1, 2)}

    before = read_attributes({**today, **tomorrow}, source, _render, UTC)
    after = read_attributes({**today, "tomorrow": _items(3, start=START + timedelta(hours=2))}, source, _render, UTC)

    assert [value for *_, value in before["items"]] == [1, 2]
    assert [value for *_, value in after["items"]] == [1, 2, 3]


@pytest.mark.parametrize(
    ("changes", "items", "key", "placeholders"),
    [
        pytest.param({}, [], "source_empty", {"attribute": "items"}, id="empty"),
        pytest.param({}, None, "source_empty", {"attribute": "items"}, id="missing"),
        pytest.param({}, "text", "source_not_a_list", {"attribute": "items"}, id="not_a_list"),
        pytest.param({}, _items(1), "source_single_time", {}, id="single_item_without_end"),
        pytest.param({}, [*_items(1), *_items(2)], "source_single_time", {}, id="items_at_one_time"),
        pytest.param(
            {"value": "{{ broken }}"},
            _items(1, 2),
            "source_template_failed",
            {"template": "{{ broken }}", "item": "1", "error": "broken is undefined"},
            id="failing_template",
        ),
        pytest.param(
            {"time": "{{ value.amount }}"},
            _items(1, 2),
            "source_not_a_time",
            {"template": "{{ value.amount }}", "item": "1", "result": "1"},
            id="not_a_time",
        ),
        pytest.param(
            {"end": "{{ value.secret }}"},
            _items(1, 2),
            "source_not_a_time",
            {"template": "{{ value.secret }}", "item": "1", "result": "dropped"},
            id="end_not_a_time",
        ),
        pytest.param(
            {"end": "{{ value.from }}"},
            _items(1, 2),
            "source_end_before_time",
            {"item": "1"},
            id="end_not_after_time",
        ),
        pytest.param(
            {},
            [*_items(1), {"from": "2026-12-22T01:00:00Z", "amount": "2 euros"}],
            "source_not_a_number",
            {"template": "{{ value.amount }}", "item": "2", "result": "2 euros"},
            id="not_a_number",
        ),
        pytest.param(
            {},
            _items(float("nan"), 1),
            "source_not_a_number",
            {"template": "{{ value.amount }}", "item": "1", "result": "nan"},
            id="not_finite",
        ),
    ],
)
def test_errors_name_the_template_and_the_item(
    changes: dict[str, str], items: object, key: str, placeholders: dict[str, str]
) -> None:
    """An error is reported with where it is, and the sensor's own state is never used instead."""
    source: SourceAttributes = {**SOURCE, **changes}  # type: ignore[typeddict-item]  # the cases change text only
    state = _state(source, items)

    with pytest.raises(InputError) as raised:
        load_attribute_sources(
            FakeStateMachine({MAPPED: state}),
            as_entity_value([MAPPED], attributes={MAPPED: source}),
            output_type=OutputType.PRICE,
        )

    assert raised.value.translation_key == key
    assert raised.value.translation_placeholders == {**placeholders, "source": MAPPED}


def test_a_unit_the_input_cannot_use_is_rejected() -> None:
    """The unit is the one given for the value, not the sensor's, and must convert to the input's."""
    with pytest.raises(InputError) as raised:
        _fused({MAPPED: ({**SOURCE, "unit": "W"}, _items(1, 2))}, 2)

    assert raised.value.translation_key == "input_unit_incompatible"


def test_a_sensor_without_a_reading_has_no_series() -> None:
    """Without the sensor, or before it is read, there is no series rather than the sensor's state."""
    value = as_entity_value([MAPPED], attributes={MAPPED: SOURCE})
    unread = FakeEntityState(MAPPED, "7", {"items": _items(1, 2)})

    assert load_attribute_sources(FakeStateMachine({}), value, output_type=OutputType.PRICE) is None
    assert load_attribute_sources(FakeStateMachine({MAPPED: unread}), value, output_type=OutputType.PRICE) is None


@pytest.mark.parametrize("with_end", [True, False])
@pytest.mark.parametrize("minutes", [15, 60])
def test_energy_per_period_reads_as_mean_power(minutes: int, *, with_end: bool) -> None:
    """The energy of a period is divided by its length, so 0.25 kWh in 15 minutes is 1 kW."""
    source: SourceAttributes = {**(WITH_END if with_end else SOURCE), "unit": ENERGY_PER_PERIOD_UNIT}
    count = 2 * 60 // minutes

    fused = _fused({MAPPED: (source, _items(*([0.25] * count), minutes=minutes))}, 2, OutputType.POWER)

    assert fused == pytest.approx([0.25 * 60 / minutes] * 2)


def test_energy_per_period_with_two_items_at_one_time() -> None:
    """Of two items at one time the last counts, for the whole period."""
    source: SourceAttributes = {**SOURCE, "unit": ENERGY_PER_PERIOD_UNIT}

    assert _fused({MAPPED: (source, [*_items(9), *_items(1, 2)])}, 2, OutputType.POWER) == pytest.approx([1, 2])


@pytest.mark.parametrize("mode", list(InterpolationMode))
def test_a_single_item_holds_until_its_end(mode: InterpolationMode) -> None:
    """One item with an end has a value for its whole period, however values interpolate."""
    base: SourceAttributes = {**WITH_END, "interpolation": mode.value}
    after: SourceAttributes = {**SOURCE, "use_as": "append"}

    fused = _fused({MAPPED: (base, _items(5, minutes=120)), OTHER: (after, _items(1, 2, 3, 4))}, 4)

    assert fused == pytest.approx([5, 5, 3, 4])


@pytest.mark.parametrize("base_first", [True, False])
@pytest.mark.parametrize(
    ("use_as", "expected"),
    [
        pytest.param("append", [None, 10, None, 30, 5, 6], id="append"),
        pytest.param("fill_gaps", [1, 10, 3, 30, 5, 6], id="fill_gaps"),
        pytest.param("average", [1, 6, 3, 17, 5, 6], id="average"),
    ],
)
def test_rules_for_two_sources(use_as: SourceUse, expected: list[float | None], *, base_first: bool) -> None:
    """The base has the second and fourth hour and the other six; where the base is listed does not matter."""
    hourly = _items(0, 10, 0, 30)
    sources: list[tuple[str, tuple[SourceAttributes, object]]] = [
        (MAPPED, (WITH_END, [hourly[1], hourly[3]])),
        (OTHER, ({**WITH_END, "use_as": use_as}, _items(1, 2, 3, 4, 5, 6))),
    ]

    fused = _fused(dict(sources if base_first else reversed(sources)), 6)

    assert [value if wanted is not None else None for value, wanted in zip(fused, expected, strict=True)] == (
        pytest.approx(expected)
    )


@pytest.mark.parametrize(
    ("base_minutes", "other_minutes"),
    [pytest.param(15, 60, id="quarters_then_hours"), pytest.param(60, 15, id="hours_then_quarters")],
)
def test_sources_keep_their_own_steps(base_minutes: int, other_minutes: int) -> None:
    """Each source keeps its own steps where they join."""
    base = _items(*([1.0] * (120 // base_minutes)), minutes=base_minutes)
    other = _items(*range(240 // other_minutes), minutes=other_minutes)

    fused = _fused({MAPPED: (SOURCE, base), OTHER: ({**SOURCE, "use_as": "append"}, other)}, 4, minutes=15)

    assert fused[:8] == pytest.approx([1.0] * 8)
    assert fused[8:] == pytest.approx([step * 15 // other_minutes for step in range(8, 16)])


def test_the_other_source_gives_way_when_the_base_grows() -> None:
    """Once the base has more data, it counts there too."""
    after: tuple[SourceAttributes, object] = ({**SOURCE, "use_as": "append"}, _items(1, 1, 1, 1))

    assert _fused({MAPPED: (SOURCE, _items(5, 5)), OTHER: after}, 4) == pytest.approx([5, 5, 1, 1])
    assert _fused({MAPPED: (SOURCE, _items(5, 5, 5)), OTHER: after}, 4) == pytest.approx([5, 5, 5, 1])


def test_three_sources_apply_in_order() -> None:
    """Each further source combines with the result so far."""
    sources: dict[str, tuple[SourceAttributes, object]] = {
        MAPPED: (SOURCE, _items(4, 4)),
        OTHER: ({**SOURCE, "use_as": "append"}, _items(1, 1, 1)),
        "sensor.third": ({**SOURCE, "use_as": "average"}, _items(2, 2, 2, 2)),
    }

    assert _fused(sources, 4) == pytest.approx([3, 3, 1.5, 2])


def test_only_what_the_input_reads_is_kept() -> None:
    """A kept state has the times and values read and nothing else of the sensor, and still gives the series."""
    value = as_entity_value([MAPPED], attributes={MAPPED: WITH_END})
    kept = keep_reading(_state(WITH_END, _items(1, 2)), WITH_END)

    replayed = json.loads(json.dumps(kept.as_dict()))

    assert "secret" not in json.dumps(replayed["attributes"])
    assert set(replayed["attributes"]) == {"unit_of_measurement", READINGS_ATTRIBUTE}
    assert replayed["attributes"]["unit_of_measurement"] == "EUR/kWh"
    assert (kept.entity_id, kept.state) == (MAPPED, "7")
    sm = FakeStateMachine({MAPPED: FakeEntityState(MAPPED, kept.state, kept.attributes)})
    replay = FakeStateMachine({MAPPED: FakeEntityState(MAPPED, "7", replayed["attributes"])})
    assert load_attribute_sources(sm, value, output_type=OutputType.PRICE) == load_attribute_sources(
        replay, value, output_type=OutputType.PRICE
    )


def test_a_sensor_that_was_not_read_keeps_none_of_its_attributes() -> None:
    """A state without the input's reading, such as an unavailable sensor's, keeps its state alone."""
    kept = keep_reading(_state(WITH_END, _items(1, 2)), SOURCE)

    assert kept.attributes == {"unit_of_measurement": "EUR/kWh", READINGS_ATTRIBUTE: []}


def test_a_config_entrys_frozen_lists_still_find_their_reading() -> None:
    """Home Assistant freezes lists into tuples, which a reading's own attributes are not."""
    frozen: SourceAttributes = {**SOURCE, "attribute": ("items",)}

    assert find_reading(_state(SOURCE, _items(1, 2)), frozen) is not None


def _readings(state_attributes: Mapping[str, object]) -> list[AttributeReading]:
    readings = state_attributes[READINGS_ATTRIBUTE]
    assert isinstance(readings, list)
    return readings


@pytest.mark.parametrize("order", [(0, 1, 2), (2, 1, 0), (1, 2, 0)])
def test_captured_states_carry_every_inputs_reading(order: tuple[int, ...]) -> None:
    """Inputs reading a sensor differently each find their reading, and an input reading it plainly its attributes."""
    doubled: SourceAttributes = {**SOURCE, "value": "{{ value.to }}", "unit": "W"}
    items = [{**item, "to": 2} for item in _items(1, 2)]
    plain = FakeEntityState(MAPPED, "7", {"items": items})
    captures = [
        {MAPPED: keep_reading(_state(SOURCE, items), SOURCE)},
        {MAPPED: keep_reading(_state(doubled, items), doubled)},
        {MAPPED: plain},
    ]

    merged = merge_captured_states([captures[index] for index in order])

    state = merged[MAPPED]
    assert state.attributes["items"] == items
    assert len(_readings(state.attributes)) == 2
    assert find_reading(state, SOURCE) is not None
    assert find_reading(state, doubled) is not None


def test_captured_states_of_one_kind_stay_as_they_are() -> None:
    """A state only one input reads, or several read the same way, is captured unchanged."""
    kept = keep_reading(_state(SOURCE, _items(1, 2)), SOURCE)
    plain = FakeEntityState(OTHER, "1", {})

    merged = merge_captured_states([{MAPPED: kept}, {MAPPED: kept, OTHER: plain}])

    assert merged == {MAPPED: kept, OTHER: plain}


def _market_until(items: list[dict[str, object]], count: int) -> list[dict[str, object]]:
    """Return items of which the first ``count`` say they are published."""
    return [{**item, "sure": index < count} for index, item in enumerate(items)]


TELLS_PUBLISHED: SourceAttributes = {**SOURCE, "published": "{{ value.sure }}"}


def _published_hours(
    sources: Mapping[str, tuple[SourceAttributes, object]], *, output_type: OutputType = OutputType.PRICE
) -> float | None:
    """Return how many hours an input made from the sources is published, from the first on."""
    value = as_entity_value(list(sources), attributes={eid: source for eid, (source, _) in sources.items()})
    # Captured states are replayed from JSON
    states = {
        eid: json.loads(json.dumps(_state(source, items, eid).attributes)) for eid, (source, items) in sources.items()
    }
    sm = FakeStateMachine({eid: FakeEntityState(eid, "7", attributes) for eid, attributes in states.items()})
    until = load_published_until(sm, value, output_type=output_type, now=START.timestamp())
    return None if until is None else (until - START.timestamp()) / 3600


@pytest.mark.parametrize(
    ("mode", "hours"),
    [
        pytest.param("previous", 2, id="previous"),
        # Between a published value and an estimated one, a straight line is estimated
        pytest.param("linear", 1, id="linear"),
        pytest.param("next", 1, id="next"),
        pytest.param("nearest", 1.5, id="nearest"),
    ],
)
def test_a_value_is_as_published_as_the_items_it_comes_from(mode: str, hours: float) -> None:
    """Of four items the first two are published, which each interpolation mode uses in its own way."""
    source: SourceAttributes = {**TELLS_PUBLISHED, "interpolation": mode}

    assert _published_hours({MAPPED: (source, _market_until(_items(1, 2, 3, 4), 2))}) == hours


def test_energy_per_period_keeps_what_is_published() -> None:
    """Reading energy as mean power keeps which values are published."""
    source: SourceAttributes = {**TELLS_PUBLISHED, "unit": ENERGY_PER_PERIOD_UNIT}

    items = _market_until(_items(1, 2, 3, 4), 3)

    assert _published_hours({MAPPED: (source, items)}, output_type=OutputType.POWER) == 3


def test_known_prices_growing_move_until_when_they_are_published() -> None:
    """A mixed list after known prices adds the published values it has beyond them, and the rest is estimated."""
    mixed: tuple[SourceAttributes, object] = (
        {**TELLS_PUBLISHED, "use_as": "append"},
        _market_until(_items(*range(8)), 3),
    )

    assert _published_hours({MAPPED: (SOURCE, _items(1, 2)), OTHER: mixed}) == 3
    assert _published_hours({MAPPED: (SOURCE, _items(1, 2, 3, 4, 5)), OTHER: mixed}) == 5


def test_saying_which_values_are_published_changes_no_value() -> None:
    """The optimizer reads the same whatever a source says about its values."""
    items = _market_until(_items(1, 2, 3, 4), 2)
    after = _items(*range(8))

    plain = _fused({MAPPED: (SOURCE, items), OTHER: ({**SOURCE, "use_as": "average"}, after)}, 8)
    marked = _fused(
        {
            MAPPED: (TELLS_PUBLISHED, items),
            OTHER: (
                {**SOURCE, "use_as": "average", "published": "{{ value.sure }}"},
                [{**item, "sure": False} for item in after],
            ),
        },
        8,
    )

    assert marked == plain


def test_only_inputs_that_say_so_tell_what_is_published() -> None:
    """One source saying which values are published is enough for the input."""
    assert not tells_published(as_entity_value([MAPPED]))
    assert not tells_published(as_entity_value([MAPPED], attributes={MAPPED: SOURCE}))
    assert tells_published(as_entity_value([MAPPED, OTHER], attributes={MAPPED: SOURCE, OTHER: TELLS_PUBLISHED}))


def test_a_sensor_without_a_reading_is_not_published() -> None:
    """Without the sensor nothing is published."""
    value = as_entity_value([MAPPED], attributes={MAPPED: TELLS_PUBLISHED})

    assert load_published_until(FakeStateMachine({}), value, output_type=OutputType.PRICE, now=0) is None
