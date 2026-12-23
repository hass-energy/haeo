"""Tests for the selector behind the planning horizon in the hub's settings."""

from homeassistant.helpers import config_validation as cv
import pytest
import voluptuous as vol
import voluptuous_serialize

from custom_components.haeo.core.schema.entity_value import as_entity_value
from custom_components.haeo.core.schema.horizon_value import (
    HorizonInput,
    HorizonValue,
    as_horizon_following_value,
    as_horizon_preset_value,
)
from custom_components.haeo.flows.horizon_selector import (
    HORIZON_SELECTOR_TYPE,
    HorizonSelectorConfig,
    HorizonSettingsSelector,
)

PRICE: HorizonInput = {"subentry": "grid", "section": "pricing", "field": "price_source_target"}
GONE: HorizonInput = {"subentry": "deleted", "section": "forecast", "field": "forecast"}
CONFIG: HorizonSelectorConfig = {
    "presets": [{"value": "2_days", "label": "2 days"}],
    "inputs": [{"input": PRICE, "label": "Grid: Import price", "kind": "ends", "end": 9.0, "values": [1.0, 2.0]}],
    "now": 0.0,
    "following_preset": "7_days",
    "following_days": 7,
}


@pytest.mark.parametrize(
    "horizon",
    [
        pytest.param(as_horizon_preset_value("2_days"), id="preset"),
        pytest.param(as_horizon_following_value([], longest_days=None), id="nothing_checked"),
        pytest.param(as_horizon_following_value([PRICE], longest_days=10), id="follows_a_price"),
        pytest.param(as_entity_value(["sensor.times"]), id="sensor"),
        pytest.param(as_entity_value([]), id="no_sensor_yet"),
    ],
)
def test_returns_a_horizon_as_stored(horizon: HorizonValue) -> None:
    """The element reports a horizon the way HAEO stores it."""
    assert HorizonSettingsSelector(CONFIG)(horizon) == horizon


def test_drops_an_input_whose_element_is_gone() -> None:
    """Saving the settings forgets a followed input that is no longer there."""
    horizon = as_horizon_following_value([GONE, PRICE], longest_days=10)

    assert HorizonSettingsSelector(CONFIG)(horizon) == as_horizon_following_value([PRICE], longest_days=10)


@pytest.mark.parametrize(
    "data",
    [
        pytest.param("2_days", id="not_a_value"),
        pytest.param({"type": "preset", "value": "9_days"}, id="unknown_preset"),
        pytest.param({"type": "preset", "value": "7_days", "follows": [PRICE], "longest_days": 0}, id="no_days"),
        pytest.param(
            {"type": "preset", "value": "7_days", "follows": [{"subentry": "grid"}]},
            id="half_an_input",
        ),
        pytest.param({"type": "entity", "value": ["sensor.a", "sensor.b"]}, id="two_sensors"),
        pytest.param({"type": "entity", "value": ["light.a"]}, id="not_a_sensor"),
    ],
)
def test_rejects_what_is_no_horizon(data: object) -> None:
    """Anything the element does not report is rejected."""
    with pytest.raises(vol.Invalid):
        HorizonSettingsSelector(CONFIG)(data)


def test_serializes_for_the_frontend() -> None:
    """The form sends the element its presets and inputs."""
    schema = vol.Schema({vol.Required("horizon"): HorizonSettingsSelector(CONFIG)})

    serialized = voluptuous_serialize.convert(schema, custom_serializer=cv.custom_serializer)

    assert serialized == [{"name": "horizon", "required": True, "selector": {HORIZON_SELECTOR_TYPE: CONFIG}}]
