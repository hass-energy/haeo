"""Tests for the selector behind a connection's path."""

import pytest
import voluptuous as vol

from custom_components.haeo.core.schema import as_connection_target, as_constant_value, as_entity_value, as_none_value
from custom_components.haeo.flows.connection_path_selector import (
    CONNECTION_PATH_STRINGS,
    CONNECTION_PATH_TRANSLATION_KEY,
    ConnectionPathSelector,
    ConnectionPathSelectorConfig,
)
from custom_components.haeo.flows.input_selector import InputSelectorConfig

LIMIT_INPUT: InputSelectorConfig = {
    "kinds": ["entity", "constant"],
    "value_type": "number",
    "domains": ["sensor"],
    "entry_id": "hub",
    "reads_forecasts": False,
    "entities": ["sensor.limit"],
    "min": 0.0,
    "max": 100.0,
}
CONFIG: ConnectionPathSelectorConfig = {
    "participants": [{"name": "Inverter", "element_type": "inverter"}, {"name": "Bus", "element_type": "node"}],
    "segment_types": {"power_limit": {"field": "max_power", "input": LIMIT_INPUT}},
}


def _path(segments: list[object], *, source: object = "Inverter", target: object = "Bus") -> dict[str, object]:
    """Return a path as the element reports it: endpoints as connection targets, and the segments."""
    return {
        "endpoints": {
            "source": as_connection_target(source) if isinstance(source, str) else source,
            "target": as_connection_target(target) if isinstance(target, str) else target,
        },
        "segments": segments,
    }


def _limit(item_id: str, name: str, max_power: object) -> dict[str, object]:
    """Return a power limit segment."""
    return {"id": item_id, "name": name, "segment_type": "power_limit", "max_power": max_power}


def test_selector_returns_the_endpoints_and_each_segment_s_validated_input() -> None:
    """The endpoints come back as stored, and each segment with its identifier, its name trimmed, and its input."""
    selector = ConnectionPathSelector(CONFIG)

    result = selector(
        _path(
            [
                _limit("a", " Fuse ", {"type": "constant", "value": "5"}),
                _limit("b", "Export", {"type": "entity", "value": ["sensor.limit"]}),
                _limit("c", "", {"type": "entity", "value": []}),
            ]
        )
    )

    assert result == _path(
        [
            _limit("a", "Fuse", as_constant_value(5.0)),
            _limit("b", "Export", as_entity_value(["sensor.limit"])),
            _limit("c", "", as_none_value()),
        ]
    )


@pytest.mark.parametrize(
    "path",
    [
        pytest.param(_path([], source="Elsewhere"), id="unknown_source"),
        pytest.param(_path([], target=None), id="missing_target"),
        pytest.param(_path([], source={"type": "constant", "value": "Inverter"}), id="endpoint_not_a_target"),
        pytest.param(
            _path([{"id": "a", "segment_type": "pricing", "price": as_constant_value(1.0)}]), id="unknown_segment_type"
        ),
        pytest.param(
            _path([{"id": "a", "segment_type": "power_limit", "max_power": as_constant_value(500.0)}]),
            id="input_out_of_range",
        ),
        pytest.param(
            _path([{"id": "a", "segment_type": "power_limit", "max_power": as_entity_value(["sensor.other"])}]),
            id="entity_not_offered",
        ),
        pytest.param(_path([{"segment_type": "power_limit", "max_power": as_constant_value(5.0)}]), id="no_identifier"),
        pytest.param({**_path([]), "segments": "none"}, id="segments_not_a_list"),
        pytest.param(_path(["not a segment"]), id="segment_not_a_mapping"),
        pytest.param("Inverter", id="not_a_path"),
    ],
)
def test_selector_rejects_what_the_path_does_not_offer(path: object) -> None:
    """What the path does not offer is rejected, as is a segment without an identifier."""
    with pytest.raises(vol.Invalid):
        ConnectionPathSelector(CONFIG)(path)


def test_selector_lists_its_strings() -> None:
    """The element's labels are listed with the placeholders it fills in."""
    assert dict(ConnectionPathSelector.translation_strings()) == {
        ("selector", CONNECTION_PATH_TRANSLATION_KEY, "options", key): placeholders
        for key, placeholders in CONNECTION_PATH_STRINGS.items()
    }
