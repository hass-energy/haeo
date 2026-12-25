"""Tests that the samples in the user guide read the sensors they are for."""

from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
import re
from typing import Final

from homeassistant.core import HomeAssistant, State
import pytest

from custom_components.haeo.core.data.loader.attribute_sources import load_published_until
from custom_components.haeo.core.data.loader.config_loader import resolve_field
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.entity_value import SourceAttributes, as_entity_value
from custom_components.haeo.core.schema.field_hints import FieldHint
from custom_components.haeo.flows.input_selector import ATTRIBUTE_SOURCES_SCHEMA
from custom_components.haeo.inputs.attribute_reader import AttributeReader
from custom_components.haeo.inputs.ha_state_machine import RecordedStateMachine

GUIDE: Final = Path(__file__).parents[4] / "docs" / "user-guide" / "build-from-sensors.md"
BOXES: Final = {
    "Attribute": "attribute",
    "Time": "time",
    "End (optional)": "end",
    "Value": "value",
    "Unit": "unit",
    "Interpolation": "interpolation",
}
# What the form stores for each answer about which prices are published
PUBLISHED: Final = {
    "`Published`": None,
    "`Estimated`": "{{ false }}",
    "`market` as `Published`, `forecast` as `Estimated`": '{{ value.source | default(none) in ["market"] }}',
}
SENSOR: Final = "sensor.example"
MIDNIGHT: Final = datetime.fromisoformat("2026-12-23T00:00:00+01:00")


def _at(hours: float) -> str:
    return (MIDNIGHT + timedelta(hours=hours)).isoformat()


def _solcast(start: object, power: float) -> dict[str, object]:
    return {"period_start": start, "pv_estimate": power, "pv_estimate10": power / 2, "pv_estimate90": power * 2}


# What each sample's sensor holds, the plan's boundaries in hours after midnight, and the values the plan gets
CASES: Final[dict[str, tuple[OutputType, dict[str, object], list[float], list[float]]]] = {
    "Solcast": (
        OutputType.POWER,
        {"detailedForecast": [_solcast(MIDNIGHT + timedelta(hours=hour), 2) for hour in (10, 10.5, 11)]},
        [10.25, 10.75, 11.25],
        [2, 2],
    ),
    "Open-Meteo Solar Forecast": (
        OutputType.POWER,
        {"watts": {_at(10): 1000, _at(10.25): 2000, _at(10.5): 3000}},
        [10.25, 10.5, 10.75],
        [1.5, 2.5],
    ),
    "PV Strings": (
        OutputType.POWER,
        {"forecast": [{"datetime": _at(hour), "potential_kwh": hour / 10} for hour in (10, 11, 12)]},
        [10, 11, 12, 13],
        [1, 1.1, 1.2],
    ),
    "Nord Pool": (
        OutputType.PRICE,
        {
            "raw_today": [
                {"start": _at(23), "end": _at(23.25), "value": 0.2},
                {"start": _at(23.25), "end": _at(23.5), "value": 0.3},
            ],
            "raw_tomorrow": [],
        },
        [23, 23.25, 23.5],
        [0.2, 0.3],
    ),
    "Spot Forecast": (
        OutputType.PRICE,
        {
            "prices": [
                {"time": _at(23.5), "price": 0.2, "source": "market"},
                {"time": _at(23.75), "price": 0.3, "source": "market"},
                {"time": _at(24), "price": 0.4, "source": "forecast"},
                {"time": _at(25), "price": 0.5, "source": "forecast"},
            ]
        },
        [23.5, 23.75, 24, 24.5, 25, 26],
        [0.2, 0.3, 0.4, 0.4, 0.5],
    ),
    "Open Spot Forecast": (
        OutputType.PRICE,
        {
            "predictions": [
                {"start": _at(24), "end": _at(24.25), "price": 0.1},
                {"start": _at(24.25), "end": _at(24.5), "price": 0.2},
            ]
        },
        [24, 24.25, 24.5],
        [0.1, 0.2],
    ),
}


def _setting(text: str) -> str:
    """Return a box's setting as HAEO stores it, which is a template also for a name picked from an item."""
    return f"{{{{ value.{text} }}}}" if text.isidentifier() else text


def _samples() -> dict[str, SourceAttributes]:
    """Return the settings each sample in the guide lists, by the sample's heading."""
    samples: dict[str, SourceAttributes] = {}
    headings = [*re.finditer(r"^#+ (.+)$", text := GUIDE.read_text(encoding="utf-8"), re.MULTILINE), None]
    for heading, following in pairwise(headings):
        assert heading is not None
        section = text[heading.end() : following.start() if following else None]
        boxes = dict(re.findall(r"^- \*\*(.+?)\*\*: (`.+`)$", section, re.MULTILINE))
        published = PUBLISHED[boxes.pop("Source type", "`Published`")]
        if boxes:
            settings: dict[str, object] = {BOXES[box]: setting.strip("`") for box, setting in boxes.items()}
            settings |= {key: _setting(str(settings[key])) for key in ("time", "end", "value") if key in settings}
            settings["attribute"] = re.findall(r"`(.+?)`", boxes["Attribute"])
            if published is not None:
                settings["published"] = published
            samples[heading[1]] = ATTRIBUTE_SOURCES_SCHEMA({SENSOR: {**settings, "use_as": "base"}})[SENSOR]
    return samples


def _templates() -> list[str]:
    """Return the templates the guide gives to calculate a value with."""
    return re.findall(r"^```jinja\n(.+?)\n```$", GUIDE.read_text(encoding="utf-8"), re.MULTILINE | re.DOTALL)


def _values(
    hass: HomeAssistant,
    source: SourceAttributes,
    output_type: OutputType,
    attributes: dict[str, object],
    hours: list[float],
) -> object:
    value = as_entity_value([SENSOR], attributes={SENSOR: source})
    recorded = RecordedStateMachine({SENSOR: State(SENSOR, "0", attributes)})
    states = AttributeReader(hass, "hub").read(recorded, value).states
    times = tuple((MIDNIGHT + timedelta(hours=hour)).timestamp() for hour in hours)
    return resolve_field(value, FieldHint(output_type=output_type, time_series=True), states, times)


def test_every_sample_is_tried() -> None:
    """Each sample in the guide has a case here."""
    assert set(_samples()) == set(CASES)


@pytest.mark.parametrize("name", CASES)
async def test_a_sample_reads_its_sensor(hass: HomeAssistant, name: str) -> None:
    """The settings in the guide give the values of the sensor they are for."""
    output_type, attributes, hours, expected = CASES[name]

    assert _values(hass, _samples()[name], output_type, attributes, hours) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("name", "expected"),
    [("Nord Pool", 23.5), ("Spot Forecast", 24), ("Open Spot Forecast", None)],
)
async def test_a_sample_tells_which_prices_are_published(
    hass: HomeAssistant, name: str, expected: float | None
) -> None:
    """The answers in the guide give until when the prices of the sensor are published."""
    _, attributes, (start, *_), _ = CASES[name]
    value = as_entity_value([SENSOR], attributes={SENSOR: _samples()[name]})
    recorded = RecordedStateMachine({SENSOR: State(SENSOR, "0", attributes)})
    states = AttributeReader(hass, "hub").read(recorded, value).states
    now = (MIDNIGHT + timedelta(hours=start)).timestamp()

    until = load_published_until(states, value, output_type=OutputType.PRICE, now=now)

    assert until == (None if expected is None else (MIDNIGHT + timedelta(hours=expected)).timestamp())


async def test_solcast_times_can_be_text(hass: HomeAssistant) -> None:
    """A state the recorder kept has its times as text, which the sample reads the same."""
    attributes: dict[str, object] = {"detailedForecast": [_solcast(_at(hour), 2) for hour in (10, 10.5, 11)]}

    values = _values(hass, _samples()["Solcast"], OutputType.POWER, attributes, [10.25, 10.75, 11.25])

    assert values == pytest.approx([2, 2])


async def test_calculated_values(hass: HomeAssistant) -> None:
    """The templates that calculate a value give what the guide says they do."""
    hass.states.async_set("input_number.solar_caution", "50")
    hass.states.async_set("input_number.my_fee", "0.1")
    caution, fee = _templates()
    samples = _samples()

    for name, template, factor, added in (("Solcast", caution, 0.75, 0), ("Spot Forecast", fee, 1.21, 0.121)):
        output_type, attributes, hours, expected = CASES[name]
        source: SourceAttributes = {**samples[name], "value": template}
        values = _values(hass, source, output_type, attributes, hours)
        assert values == pytest.approx([value * factor + added for value in expected])
