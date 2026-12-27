"""Read the attributes of an input's sensors with the templates the input gives for them.

The core loader makes the series from what is read here, which it finds in
the sensors' states, as it does a calendar's events.
"""

from collections.abc import Mapping
from typing import NamedTuple, TypedDict

from homeassistant.components.sensor.const import DOMAIN as SENSOR_DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import TemplateError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util

from custom_components.haeo.core.annotated_state import AnnotatedStateMachine
from custom_components.haeo.core.data.loader.attribute_sources import (
    READINGS_ATTRIBUTE,
    AttributeReading,
    Render,
    SourceReadError,
    input_readings,
    read_attributes,
    source_attributes,
)
from custom_components.haeo.core.data.loader.item_kinds import ItemKinds, item_kinds
from custom_components.haeo.core.data.loader.source_settings import (
    SourceSettings,
    can_be_source,
    find_source_settings,
    sensor_unit,
)
from custom_components.haeo.core.data.loader.sources_report import SourcesReport, describe_sources
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.schema.entity_value import EntityValue, SourceAttributes, as_entity_value
from custom_components.haeo.core.state import NO_READING_STATES, EntityState, StateMachine
from custom_components.haeo.core.units import base_unit_conversion
from custom_components.haeo.inputs.ha_state_machine import HomeAssistantStateMachine


class ReadInput(NamedTuple):
    """The states an input reads, and what else they depend on."""

    states: StateMachine
    """The states, with what the input reads from its sensors' attributes injected."""
    template_entities: frozenset[str]
    """The entities the input's templates read."""


class AttributeReader:
    """Reads sensors' attributes for the inputs of one hub.

    The hub's own entities are refused, as sources and in templates, since a
    series made from the hub's own results would feed back into them.
    """

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Initialize for the hub with the given config entry."""
        self._hass = hass
        self._entry_id = entry_id
        self._templates: dict[str, Template] = {}

    def read(self, states: StateMachine, value: EntityValue) -> ReadInput:
        """Return the states an input reads.

        An input that does not say how to read its sensors' attributes reads
        the states as they are. A sensor without a reading is not read, unless
        it gives a list the input reads while its own value is unknown.
        """
        readings: dict[str, Mapping[str, object]] = {}
        entities: set[str] = set()
        for entity_id, source in value.get("attributes", {}).items():
            state = states.get(entity_id)
            if state is not None and (
                state.state not in NO_READING_STATES or any(state.attributes.get(name) for name in source["attribute"])
            ):
                reading = self._read_source(states, state, source, entities)
                readings[entity_id] = {READINGS_ATTRIBUTE: [reading]}
        return ReadInput(AnnotatedStateMachine(states, readings) if readings else states, frozenset(entities))

    def _read_source(
        self, states: StateMachine, state: EntityState, source: SourceAttributes, entities: set[str]
    ) -> AttributeReading:
        """Read one sensor, adding the entities its templates read to ``entities``."""
        used: set[str] = set()
        reading = read_attributes(state.attributes, source, self._renderer(used), states.time_zone)
        entities |= used
        own = next((entity_id for entity_id in (state.entity_id, *sorted(used)) if self._is_own(entity_id)), None)
        if own is None:
            return reading
        error = SourceReadError(key="source_own_entity", entity=own).error
        return {"attributes": source_attributes(source), "items": [], "error": error}

    def kinds(self, states: StateMachine, value: EntityValue) -> dict[str, list[ItemKinds]]:
        """Return what tells kinds of items apart for each sensor an input reads."""
        return {
            entity_id: item_kinds(state.attributes, source, self._renderer(set()), states.time_zone)
            for entity_id, source in value.get("attributes", {}).items()
            if (state := states.get(entity_id)) is not None
        }

    def _renderer(self, used: set[str]) -> Render:
        """Return how a template is rendered for an item, adding the entities it reads to ``used``."""

        def render(template: str, item: object) -> str:
            info = self._template(template).async_render_to_info({"value": item}, strict=True, parse_result=False)
            used.update(info.entities)
            try:
                return info.result()
            except TemplateError as err:
                raise SourceReadError(key="source_template_failed", error=str(err)) from err

        return render

    def _template(self, template: str) -> Template:
        """Return the template, compiled once for the reader."""
        return self._templates.setdefault(template, Template(template, self._hass))

    def _is_own(self, entity_id: str) -> bool:
        """Return whether an entity belongs to the hub."""
        entry = er.async_get(self._hass).async_get(entity_id)
        return entry is not None and entry.config_entry_id == self._entry_id


def preview_sources(
    hass: HomeAssistant, entry_id: str, value: EntityValue, *, output_type: OutputType, non_negative: bool
) -> SourcesReport:
    """Describe the series an input of the hub makes from its sensors as they are now."""
    states, _ = AttributeReader(hass, entry_id).read(HomeAssistantStateMachine(hass), value)
    return describe_sources(
        value,
        input_readings(states, value),
        output_type=output_type,
        non_negative=non_negative,
        now=dt_util.utcnow().timestamp(),
    )


class SensorSettings(TypedDict):
    """How an input can read a sensor that was chosen in its form."""

    keeps: bool
    """Whether the settings the form has already read the sensor."""
    found: SourceSettings | None
    """How to read the sensor from what its lists hold, or None when it has no list with times."""


def suggest_settings(
    hass: HomeAssistant, entry_id: str, entity_id: str, source: SourceAttributes | None, *, output_type: OutputType
) -> SensorSettings:
    """Return how an input of the hub can read a sensor, and whether the settings of the sensor before it do."""
    states = HomeAssistantStateMachine(hass)
    state = states.get(entity_id)
    if state is None:
        return {"keeps": False, "found": None}
    keeps = False
    if source is not None:
        value = as_entity_value([entity_id], attributes={entity_id: source})
        report = preview_sources(hass, entry_id, value, output_type=output_type, non_negative=False)
        unit = sensor_unit(state, output_type)
        keeps = "error" not in report["sources"][entity_id] and (
            unit is None or base_unit_conversion(unit, None)[0] == base_unit_conversion(source["unit"], None)[0]
        )
    found = find_source_settings(state, output_type, states.time_zone, dt_util.utcnow().timestamp())
    return {"keeps": keeps, "found": found}


def source_sensors(hass: HomeAssistant, output_type: OutputType) -> list[str]:
    """Return the sensors whose lists an input may read."""
    states = HomeAssistantStateMachine(hass)
    return [
        entity_id
        for entity_id in hass.states.async_entity_ids(SENSOR_DOMAIN)
        if (state := states.get(entity_id)) is not None and can_be_source(state, output_type, states.time_zone)
    ]


def preview_kinds(hass: HomeAssistant, entry_id: str, value: EntityValue) -> dict[str, list[ItemKinds]]:
    """Return what tells kinds of items apart for each sensor an input of the hub reads, as they are now."""
    return AttributeReader(hass, entry_id).kinds(HomeAssistantStateMachine(hass), value)


__all__ = [
    "AttributeReader",
    "ReadInput",
    "SensorSettings",
    "preview_kinds",
    "preview_sources",
    "source_sensors",
    "suggest_settings",
]
