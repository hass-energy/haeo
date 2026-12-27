"""The inputs a hub's planning horizon can follow to the end of their forecasts."""

from collections.abc import Iterable
from typing import NamedTuple

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from custom_components.haeo.core.data.loader.config_loader import element_inputs, input_value
from custom_components.haeo.core.data.loader.horizon_inputs import HorizonInputReading, read_horizon_input
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema import SchemaValue, is_entity_value, is_schema_value
from custom_components.haeo.core.schema.horizon_value import HorizonInput
from custom_components.haeo.field_labels import input_field_label
from custom_components.haeo.inputs.attribute_reader import AttributeReader
from custom_components.haeo.inputs.ha_state_machine import HomeAssistantStateMachine


class HorizonInputKey(NamedTuple):
    """An input field of an element, by the element's subentry, which keeps its ID when it is renamed."""

    subentry: str
    section: str
    field: str

    def as_input(self) -> HorizonInput:
        """Return the input as the hub stores it."""
        return {"subentry": self.subentry, "section": self.section, "field": self.field}


class HorizonInputReadings(NamedTuple):
    """What a hub's inputs read as for the horizon."""

    inputs: dict[HorizonInputKey, HorizonInputReading]
    """Each input asked for whose element still exists."""
    entities: frozenset[str]
    """The entities they read, including those their templates read."""


class _ConfiguredInput(NamedTuple):
    """An input as its element is configured."""

    element: str
    value: SchemaValue | None
    output_type: OutputType


def input_key(horizon_input: HorizonInput) -> HorizonInputKey:
    """Return the key of an input as the hub stores it."""
    return HorizonInputKey(horizon_input["subentry"], horizon_input["section"], horizon_input["field"])


class HorizonInputReader:
    """Reads the inputs of one hub that a horizon can follow."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize over the hub's elements as they are configured now."""
        self._hass = hass
        self._entry_id = entry.entry_id
        self._reader = AttributeReader(hass, entry.entry_id)
        self._inputs: dict[HorizonInputKey, _ConfiguredInput] = {}
        for subentry in entry.subentries.values():
            for element_input in element_inputs(subentry.data):
                if element_input.hint.sets_horizon:
                    value = input_value(subentry.data, element_input)
                    self._inputs[HorizonInputKey(subentry.subentry_id, *element_input.config_path)] = _ConfiguredInput(
                        subentry.title, value if is_schema_value(value) else None, element_input.hint.output_type
                    )

    @property
    def keys(self) -> list[HorizonInputKey]:
        """Return every input the horizon can follow, in the order of the hub's elements."""
        return list(self._inputs)

    def label(self, key: HorizonInputKey) -> str:
        """Return the input's name for the user: its element's name and the label of its field."""
        element = self._inputs[key].element
        return f"{element}: {input_field_label(self._hass, self._entry_id, element, (key.section, key.field))}"

    def read(self, keys: Iterable[HorizonInputKey], now: float) -> HorizonInputReadings:
        """Read the given inputs, leaving out those whose element is gone."""
        states = HomeAssistantStateMachine(self._hass)
        inputs: dict[HorizonInputKey, HorizonInputReading] = {}
        entities: set[str] = set()
        for key in (key for key in keys if key in self._inputs):
            _, value, output_type = self._inputs[key]
            sm = states
            if is_entity_value(value):
                sm, template_entities = self._reader.read(states, value)
                entities |= {*value["value"], *template_entities}
            inputs[key] = read_horizon_input(sm, value, output_type, now)
        return HorizonInputReadings(inputs, frozenset(entities))


__all__ = ["HorizonInputKey", "HorizonInputReader", "HorizonInputReadings", "input_key"]
