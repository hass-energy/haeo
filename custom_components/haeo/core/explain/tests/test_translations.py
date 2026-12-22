"""Tests that the words an explanation renders with exist for every output they name."""

import json
from pathlib import Path

from custom_components.haeo.core.adapters.elements.tests.test_data import OUTPUTS_CASES
from custom_components.haeo.core.model import OutputType

_TRANSLATIONS = json.loads((Path(__file__).parents[3] / "translations" / "en.json").read_text())
_COMMON: dict[str, str] = _TRANSLATIONS["common"]
_POWERS = {
    name
    for case in OUTPUTS_CASES
    for device in case["outputs"].values()
    for name, data in device.items()
    if data.type == OutputType.POWER
}
_SENSORS: set[str] = set(_TRANSLATIONS["entity"]["sensor"])


def test_words_are_labels_without_signs() -> None:
    """No word holds a sign of the format or a placeholder, so a translation cannot change the format."""
    words = {key: value for key, value in _COMMON.items() if key.startswith(("explain_", "plan_", "limit_"))}

    assert {key: value for key, value in words.items() if set(value) & set("[]():|,→~+{}")} == {}


def test_plan_and_limit_words_name_sensor_outputs() -> None:
    """Each plan word and limit label belongs to an output that has a sensor."""
    outputs = {key.split("_", 1)[1] for key in _COMMON if key.startswith(("plan_", "limit_"))}

    assert outputs - _SENSORS == set()


def test_every_limit_says_what_it_limits() -> None:
    """Each limit an adapter outputs names the output it holds, and a limit on power has a label of its own."""
    limits = {
        name: data
        for case in OUTPUTS_CASES
        for device in case["outputs"].values()
        for name, data in device.items()
        if data.type in (OutputType.LIMIT_SHADOW_PRICE, OutputType.FORECAST_SHADOW_PRICE)
    }

    assert [name for name, data in limits.items() if data.limits is None] == []
    labels = {key.removeprefix("limit_") for key in _COMMON if key.startswith("limit_")}
    assert {
        name for name, data in limits.items() if data.type == OutputType.LIMIT_SHADOW_PRICE and data.limits in _POWERS
    } - labels == set()
