"""Tests for reading sensors' attributes with an input's templates, and the inputs that follow them."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.haeo.const import DOMAIN
from custom_components.haeo.core.data.input_store import HELD_SINCE_ATTRIBUTE, InputStore, create_input_store
from custom_components.haeo.core.data.loader.attribute_sources import READINGS_ATTRIBUTE, find_reading
from custom_components.haeo.core.data.loader.config_loader import resolve_field
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.entity_value import EntityValue, SourceAttributes, as_entity_value
from custom_components.haeo.core.schema.field_hints import FieldHint
from custom_components.haeo.entities.input_attributes import ATTR_PUBLISHED_UNTIL, published_attributes
from custom_components.haeo.horizon import HorizonManager
from custom_components.haeo.inputs.attribute_reader import AttributeReader
from custom_components.haeo.inputs.ha_state_machine import HomeAssistantStateMachine, RecordedStateMachine
from custom_components.haeo.inputs.source_loader import SourceInputLoader

START = datetime(2026, 12, 22, 10, tzinfo=UTC)
TIMES = tuple(START.timestamp() + 3600 * step for step in range(3))
SENSOR = "sensor.example"
FEE = "input_number.my_fee"
HINT = FieldHint(output_type=OutputType.PRICE, time_series=True)

ITEMS = [
    {"from": "2026-12-22T10:00:00+00:00", "to": "2026-12-22T11:00:00+00:00", "amount": 0.5, "text": "2 euros"},
    {"from": "2026-12-22T11:00:00+00:00", "to": "2026-12-22T12:00:00+00:00", "amount": 0.8, "text": "3 euros"},
]

SOURCE: SourceAttributes = {
    "attribute": ["items"],
    "time": "{{ value.from }}",
    "end": "{{ value.to }}",
    "value": "{{ value.amount }}",
    "unit": "EUR/kWh",
    "interpolation": "previous",
    "use_as": "base",
}
WITH_FEE: SourceAttributes = {**SOURCE, "value": f"{{{{ (value.amount + states('{FEE}') | float) * 2 }}}}"}


def _value(source: SourceAttributes = SOURCE) -> EntityValue:
    return as_entity_value([SENSOR], attributes={SENSOR: source})


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        pytest.param({}, [0.5, 0.8], id="plain"),
        pytest.param({"value": WITH_FEE["value"]}, [1.2, 1.8], id="calculation_with_a_helper"),
        pytest.param({"value": "{{ value.text.split(' ')[0] }}"}, [2, 3], id="number_in_text"),
        pytest.param({"value": "{{ value.missing | default(1) }}"}, [1, 1], id="default_for_a_missing_name"),
        pytest.param({"value": "0.3"}, [0.3, 0.3], id="without_a_template"),
        pytest.param(
            {
                "time": "{{ value.from | as_datetime + timedelta(hours=1 if value.amount < 0.6 else -1) }}",
                "end": "{{ value.to | as_datetime + timedelta(hours=1 if value.amount < 0.6 else -1) }}",
            },
            [0.8, 0.5],
            id="shifted_times",
        ),
    ],
)
async def test_templates_read_each_item(hass: HomeAssistant, changes: dict[str, str], expected: list[float]) -> None:
    """Home Assistant's templates give the time, end, and value of each item."""
    hass.states.async_set(FEE, "0.1")
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    value = _value({**SOURCE, **changes})  # type: ignore[typeddict-item]  # the cases change templates only

    states = AttributeReader(hass, "hub").read(HomeAssistantStateMachine(hass), value).states

    assert resolve_field(value, HINT, states, TIMES) == pytest.approx(expected)


async def test_a_template_naming_something_an_item_lacks_is_a_error(hass: HomeAssistant) -> None:
    """A wrong name fails for the item rather than giving an empty value."""
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    source: SourceAttributes = {**SOURCE, "value": "{{ value.amuont }}"}

    states = AttributeReader(hass, "hub").read(HomeAssistantStateMachine(hass), _value(source)).states

    state = states.get(SENSOR)
    assert state is not None
    reading = find_reading(state, source)
    assert reading is not None
    error = reading.get("error")
    assert error is not None
    assert error["key"] == "source_template_failed"
    assert error["placeholders"]["item"] == "1"
    assert "amuont" in error["placeholders"]["error"]


async def test_reports_the_entities_the_templates_read(hass: HomeAssistant) -> None:
    """The entities a template reads are known, also when it fails for want of one."""
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    source: SourceAttributes = {**WITH_FEE}

    read = AttributeReader(hass, "hub").read(HomeAssistantStateMachine(hass), _value(source))

    assert read.template_entities == {FEE}


@pytest.mark.parametrize("own", [SENSOR, FEE])
async def test_the_hubs_own_entities_are_refused(hass: HomeAssistant, own: str) -> None:
    """Neither the sensor nor an entity in a template can be one the hub makes."""
    hub = MockConfigEntry(domain=DOMAIN, entry_id="hub")
    hub.add_to_hass(hass)
    domain, object_id = own.split(".")
    er.async_get(hass).async_get_or_create(domain, DOMAIN, "own", suggested_object_id=object_id, config_entry=hub)
    hass.states.async_set(FEE, "0.1")
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    store = _store(WITH_FEE)

    store.load(AttributeReader(hass, "hub").read(HomeAssistantStateMachine(hass), _value(WITH_FEE)).states)

    assert store.error is not None
    assert store.error.translation_key == "source_own_entity"
    assert store.error.translation_placeholders == {"entity": own, "source": SENSOR}


async def test_recorded_states_are_read_like_live_ones(hass: HomeAssistant) -> None:
    """States the recorder kept read the same way."""
    recorded = RecordedStateMachine({SENSOR: State(SENSOR, "0", {"items": ITEMS})})

    states = AttributeReader(hass, "hub").read(recorded, _value()).states

    assert recorded.time_zone == dt_util.get_default_time_zone()
    assert resolve_field(_value(), HINT, states, TIMES) == pytest.approx([0.5, 0.8])


class _Storage:
    """Storage double that ignores writes."""

    async def write(self, value: object) -> None:
        """Ignore writes."""


def _store(source: SourceAttributes = SOURCE) -> InputStore:
    return create_input_store(
        value=_value(source), storage=_Storage(), hint=HINT, get_forecast_timestamps=lambda: TIMES, hold_seconds=600
    )


def _start(hass: HomeAssistant, *stores: InputStore) -> SourceInputLoader:
    """Start a loader for the stores over a horizon that does not move."""
    manager = Mock(spec=HorizonManager)
    loader = SourceInputLoader(
        hass, "hub", {("Grid", (str(index),)): store for index, store in enumerate(stores)}, manager
    )
    loader.start()
    return loader


async def test_inputs_read_one_sensor_differently(hass: HomeAssistant) -> None:
    """Each input reads the sensor its own way, and keeps only what it read."""
    hass.states.async_set(FEE, "0.1")
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    plain, with_fee = _store(), _store(WITH_FEE)

    _start(hass, plain, with_fee)

    assert plain.value == pytest.approx([0.5, 0.8])
    assert with_fee.value == pytest.approx([1.2, 1.8])
    kept = plain.captured_source_states[SENSOR].attributes
    assert set(kept) == {"unit_of_measurement", READINGS_ATTRIBUTE}


async def test_a_helper_changing_calculates_again(hass: HomeAssistant) -> None:
    """An input reloads when an entity its templates read changes, until the loader stops."""
    hass.states.async_set(FEE, "0.1")
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    store = _store(WITH_FEE)
    loader = _start(hass, store)

    hass.states.async_set(FEE, "0.2")
    await hass.async_block_till_done()
    assert store.value == pytest.approx([1.4, 2.0])

    loader.cleanup()
    hass.states.async_set(FEE, "0.3")
    await hass.async_block_till_done()
    assert store.value == pytest.approx([1.4, 2.0])


async def test_follows_the_entities_a_template_reads_now(hass: HomeAssistant) -> None:
    """The entities followed change with what the templates read."""
    hass.states.async_set("input_boolean.fee_applies", "off")
    hass.states.async_set(FEE, "0.1")
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    fee = f"(states('{FEE}') | float if is_state('input_boolean.fee_applies', 'on') else 0)"
    store = _store({**SOURCE, "value": f"{{{{ value.amount + {fee} }}}}"})
    _start(hass, store)
    assert store.value == pytest.approx([0.5, 0.8])

    hass.states.async_set("input_boolean.fee_applies", "on")
    await hass.async_block_till_done()
    assert store.value == pytest.approx([0.6, 0.9])

    hass.states.async_set(FEE, "0.2")
    await hass.async_block_till_done()
    assert store.value == pytest.approx([0.7, 1.0])


async def test_a_failing_template_recovers_with_its_helper(hass: HomeAssistant) -> None:
    """An input whose template fails is rejected, and reloads once the entity it waits for has a value."""
    hass.states.async_set(FEE, "unavailable")
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    store = _store(WITH_FEE)
    _start(hass, store)
    assert not store.available
    assert store.error is not None
    assert store.error.translation_key == "source_template_failed"

    hass.states.async_set(FEE, "0.1")
    await hass.async_block_till_done()

    assert store.available
    assert store.value == pytest.approx([1.2, 1.8])


async def test_a_sensor_dropping_out_keeps_what_was_read_last(hass: HomeAssistant) -> None:
    """While the sensor has no reading the input holds what it read last, as with any sensor."""
    hass.states.async_set(SENSOR, "0", {"items": ITEMS})
    store = _store()
    _start(hass, store)

    hass.states.async_set(SENSOR, "unavailable")
    await hass.async_block_till_done()

    assert store.available
    assert store.value == pytest.approx([0.5, 0.8])
    assert store.oldest_held_source is not None
    held = store.captured_source_states[SENSOR]
    assert HELD_SINCE_ATTRIBUTE in held.attributes
    assert "items" not in held.attributes
    assert resolve_field(_value(), HINT, Mock(get=Mock(return_value=held)), TIMES) == pytest.approx([0.5, 0.8])


async def test_a_list_is_read_while_the_sensor_has_no_value_of_its_own(hass: HomeAssistant) -> None:
    """A sensor can give its list without a value now, such as a price forecast on a day without a known price."""
    hass.states.async_set(SENSOR, "0.4", {"items": ITEMS})
    store = _store()
    _start(hass, store)

    hass.states.async_set(SENSOR, "unknown", {"items": [{**item, "amount": 2} for item in ITEMS]})
    await hass.async_block_till_done()

    assert store.value == pytest.approx([2, 2])
    assert store.oldest_held_source is None

    # Without anything in the list there is nothing to read, so what was read last is held
    hass.states.async_set(SENSOR, "unknown", {"items": []})
    await hass.async_block_till_done()

    assert store.value == pytest.approx([2, 2])
    assert store.oldest_held_source is not None


@pytest.mark.parametrize(
    ("attributes", "available"),
    [
        pytest.param({"items": ITEMS}, True, id="attributes_recorded"),
        pytest.param({}, False, id="attributes_not_recorded"),
    ],
)
async def test_a_sensor_missing_at_start_reads_its_recorded_state(
    hass: HomeAssistant, attributes: dict[str, object], *, available: bool
) -> None:
    """The recorder's last state stands in when it kept the attributes, and is no error when it did not."""
    hass.states.async_set(SENSOR, "unavailable")
    recorded = State(SENSOR, "0", attributes, last_reported=dt_util.utcnow() - timedelta(minutes=1))
    store = _store()

    with patch(
        "custom_components.haeo.inputs.source_loader.async_last_recorded_reading", AsyncMock(return_value=recorded)
    ):
        _start(hass, store)
        await hass.async_block_till_done()

    assert store.available is available
    assert store.error is None


MARKET = '{{ value.source | default(none) in ["market"] }}'


@pytest.mark.parametrize(
    ("published", "sources", "expected"),
    [
        pytest.param(MARKET, ["market", "forecast"], [True, False], id="both"),
        pytest.param(MARKET, ["market", "estimated"], [True, False], id="a_value_that_is_new"),
        pytest.param(MARKET, ["market", None], [True, False], id="an_item_without_the_name"),
        pytest.param("{{ false }}", ["market", "market"], [False, False], id="all_estimated"),
    ],
)
async def test_what_does_not_say_it_is_published_is_estimated(
    hass: HomeAssistant, published: str, sources: list[str | None], expected: list[bool]
) -> None:
    """Only an item giving the chosen value is published."""
    items = [
        {**item, **({} if source is None else {"source": source})} for item, source in zip(ITEMS, sources, strict=True)
    ]
    hass.states.async_set(SENSOR, "0", {"items": items})
    source: SourceAttributes = {**SOURCE, "published": published}

    states = AttributeReader(hass, "hub").read(HomeAssistantStateMachine(hass), _value(source)).states

    state = states.get(SENSOR)
    assert state is not None
    reading = find_reading(state, source)
    assert reading is not None
    assert [item[-1] for item in reading["items"]] == expected


async def test_follows_until_when_prices_are_published(hass: HomeAssistant) -> None:
    """New published prices move the time and tell the entity, also when no price changes."""
    source: SourceAttributes = {**SOURCE, "published": MARKET}

    def publish(*sources: str) -> None:
        items = [{**item, "source": source} for item, source in zip(ITEMS, sources, strict=True)]
        hass.states.async_set(SENSOR, "0", {"items": items})

    publish("market", "forecast")
    store, plain = _store(source), _store()
    _start(hass, store, plain)
    assert published_attributes(store) == {ATTR_PUBLISHED_UNTIL: START + timedelta(hours=1)}
    assert published_attributes(plain) == {}

    values, seen = Mock(), Mock()
    store.add_listener(values)
    store.add_hold_listener(lambda: seen(published_attributes(store)))
    publish("market", "market")
    await hass.async_block_till_done()
    publish("forecast", "forecast")
    await hass.async_block_till_done()

    assert [call.args[0] for call in seen.call_args_list] == [
        {ATTR_PUBLISHED_UNTIL: START + timedelta(hours=2)},
        {ATTR_PUBLISHED_UNTIL: None},
    ]
    values.assert_not_called()
