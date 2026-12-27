"""The selector behind every HAEO input field.

Home Assistant renders a selector of type ``haeo_input`` as the
``ha-selector-haeo_input`` element from HAEO's selector bundle. The element
shows the field's value directly (nothing, a fixed value, or a list of
entities) and reports it in the same discriminated form HAEO stores, so the
flow saves what it receives.
"""

from collections.abc import Iterator, Mapping, Sequence
from typing import Final, Literal, NotRequired, TypedDict

from homeassistant.components.sensor.const import DOMAIN as SENSOR_DOMAIN
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.selector import Selector
import voluptuous as vol

from custom_components.haeo.core.data.loader.attribute_sources import source_attributes
from custom_components.haeo.core.data.loader.extractors.haeo import InterpolationMode
from custom_components.haeo.core.data.util.series_segments import RULES
from custom_components.haeo.core.schema import (
    VALUE_TYPE_CONSTANT,
    VALUE_TYPE_ENTITY,
    VALUE_TYPE_NONE,
    SchemaValue,
    as_constant_value,
    as_entity_value,
    as_none_value,
)
from custom_components.haeo.core.schema.entity_value import USE_BASE, SourceAttributes

INPUT_SELECTOR_TYPE = "haeo_input"

# Translation key of the element's labels, under selector.<key>.options
INPUT_TRANSLATION_KEY = "input"
# The element's text: accessible labels, the fixed value's label, and the words for on and off, with their placeholders
INPUT_STRINGS: dict[str, tuple[str, ...]] = {
    "about_append": (),
    "about_average": (),
    "about_base": (),
    "about_fill_gaps": (),
    "add": (),
    "add_all": ("count",),
    "add_source": (),
    "cancel": (),
    "sensor_or_value": (),
    "current_value": ("value",),
    "edit": ("name",),
    "empty_now": (),
    "filled_all": (),
    "filled_no_data": (),
    "filled_no_value": (),
    "filled_nothing": (),
    "filled_unclear": (),
    "more_lists": (),
    "result": (),
    "enter_value": ("label",),
    "fixed": (),
    "fixed_value": ("value",),
    "forecast": (),
    "interpolation_linear": (),
    "interpolation_nearest": (),
    "interpolation_next": (),
    "interpolation_previous": (),
    "horizon_changes": (),
    "horizon_stops": (),
    "error_source_empty": ("attribute",),
    "error_source_end_before_time": ("item",),
    "error_source_not_a_list": ("attribute",),
    "error_source_not_a_number": ("box", "item", "result"),
    "error_source_not_a_time": ("box", "item", "result"),
    "error_source_own_entity": ("entity",),
    "error_source_single_time": (),
    "error_source_template_failed": ("box", "error", "item"),
    "error_source_unavailable": (),
    "error_input_unit_incompatible": ("expected", "unit"),
    "error_many_bases": (),
    "error_negative_input_value": ("value",),
    "error_no_base": (),
    "error_preview": ("error",),
    "configure_data": (),
    "off": (),
    "on": (),
    "preview": ("hours", "max", "min", "now"),
    "pick_value": (),
    "prices_estimated": (),
    "prices_published": (),
    "published_never": (),
    "published_until": ("time",),
    "published_until_estimated": ("time",),
    "reads": ("count", "steps"),
    "remove": ("name",),
    "save": (),
    "search": ("label",),
    "source_attribute": (),
    "source_both": (),
    "source_end": (),
    "source_estimated": (),
    "source_interpolation": (),
    "source_sensor": (),
    "source_template": (),
    "source_time": (),
    "source_role": (),
    "source_type": (),
    "kinds_all": (),
    "kinds_by": (),
    "kinds_named": ("names",),
    "kinds_one": (),
    "mark_as": (),
    "source_unit": (),
    "source_value": (),
    "source_values": (),
    "list_and": ("items", "last"),
    "span": ("end", "start"),
    "spans_more": ("count",),
    "step_day": (),
    "step_hour": (),
    "step_hours": ("count",),
    "step_minutes": ("count",),
    "steps_then": ("step", "steps"),
    "steps_varied": (),
    "template": (),
    "template_hint": ("button",),
    "template_fails": ("error",),
    "use_append": (),
    "use_average": (),
    "use_base": (),
    "use_fill_gaps": (),
    "used_append": ("base", "spans"),
    "used_average": ("base",),
    "used_fill_gaps": ("base", "spans"),
    "warning_adds_nothing_append": ("base",),
    "warning_adds_nothing_fill_gaps": ("base",),
    "warning_different_steps_append": ("base", "other", "step"),
    "warning_different_steps_average": ("base", "other", "step"),
    "warning_different_steps_fill_gaps": ("base", "other", "step"),
    "warning_differs_higher": ("base", "difference"),
    "warning_differs_lower": ("base", "difference"),
    "warning_fill_without_end": ("base",),
    "warning_hole": ("spans",),
    "warning_never_meets": ("base",),
    "warning_no_end": ("time",),
    "warning_no_tomorrow": ("attribute",),
    "warning_overlap": ("base", "spans"),
    "warning_past": ("time",),
}


_TEXT: Final = vol.All(cv.string, vol.Length(min=1))


def _sensor_id(value: object) -> str:
    """Return a sensor's entity ID, as only sensors have attributes to read."""
    entity_id = cv.entity_id(value)
    if entity_id.split(".", 1)[0] != SENSOR_DOMAIN:
        msg = "Only the attributes of sensors can be read"
        raise vol.Invalid(msg)
    return entity_id


# A template that fails is an error in the sensor's reading, which names the sensor and the template.
# The flow checks that exactly one source is the base.
ATTRIBUTE_SOURCES_SCHEMA: Final = vol.Schema(
    vol.All(
        {
            _sensor_id: vol.All(
                vol.Schema(
                    {
                        vol.Required("attribute"): vol.All([_TEXT], vol.Length(min=1)),
                        vol.Required("time"): _TEXT,
                        vol.Optional("end"): _TEXT,
                        vol.Required("value"): _TEXT,
                        vol.Required("unit"): _TEXT,
                        vol.Required("interpolation"): vol.In([mode.value for mode in InterpolationMode]),
                        vol.Required("use_as"): vol.In([USE_BASE, *RULES]),
                        vol.Optional("published"): _TEXT,
                    }
                ),
                source_attributes,
            )
        },
        vol.Length(min=1),
    )
)
"""How each of an input's sensors is read."""


def _attribute_sources(entity_ids: Sequence[str], data: object) -> dict[str, SourceAttributes]:
    """Return how each sensor's attributes are read, checked to describe every sensor once."""
    sources: dict[str, SourceAttributes] = ATTRIBUTE_SOURCES_SCHEMA(data)
    if len(entity_ids) != len(sources) or set(entity_ids) != set(sources):
        msg = "Every sensor needs its attributes described once"
        raise vol.Invalid(msg)
    return sources


type InputKind = Literal["entity", "constant", "none"]


class InputPreviewConfig(TypedDict):
    """How the element previews what a field's entities combine to: the ``haeo/input_preview`` command's arguments."""

    output_type: str
    boundaries: bool
    non_negative: bool


class InputSelectorConfig(TypedDict):
    """What the input element offers.

    A field offers the entities in its domains, or only those in ``entities``
    when it filters them further, such as by unit. A field that
    ``reads_forecasts`` shows each entity carrying a forecast by a preview of
    its values from now, which the element fetches once for the hub
    ``entry_id`` with ``haeo/entity_previews``; it reads the rest, and a field
    that does not read forecasts reads every entity, as their current value.
    ``preview`` is set for a field feeding a time series input, and
    ``attribute_units`` for one of these that can be built from the attributes
    of any sensors: the units their values can be in. With
    ``sets_horizon`` the hub's planning horizon follows the field's forecast, so
    the element warns when its value changes.
    """

    entry_id: str
    kinds: list[InputKind]
    value_type: Literal["number", "boolean"]
    domains: list[str]
    reads_forecasts: bool
    entities: NotRequired[list[str]]
    preview: NotRequired[InputPreviewConfig]
    attribute_units: NotRequired[list[str]]
    sets_horizon: NotRequired[bool]
    min: NotRequired[float]
    max: NotRequired[float]
    step: NotRequired[float]
    unit: NotRequired[str]


class InputSelector(Selector[InputSelectorConfig]):
    """Select an input's value: nothing, a fixed value, or entities."""

    selector_type = INPUT_SELECTOR_TYPE

    CONFIG_SCHEMA = vol.Schema(
        {
            vol.Required("entry_id"): str,
            vol.Required("kinds"): [vol.In([VALUE_TYPE_ENTITY, VALUE_TYPE_CONSTANT, VALUE_TYPE_NONE])],
            vol.Required("value_type"): vol.In(["number", "boolean"]),
            vol.Required("domains"): [str],
            vol.Required("reads_forecasts"): bool,
            vol.Optional("entities"): [str],
            vol.Optional("preview"): {
                vol.Required("output_type"): str,
                vol.Required("boundaries"): bool,
                vol.Required("non_negative"): bool,
            },
            vol.Optional("attribute_units"): [str],
            vol.Optional("sets_horizon"): bool,
            vol.Optional("min"): vol.Coerce(float),
            vol.Optional("max"): vol.Coerce(float),
            vol.Optional("step"): vol.Coerce(float),
            vol.Optional("unit"): str,
        }
    )

    def __call__(self, data: object) -> SchemaValue:
        """Validate a submitted value.

        An empty entity list reads as no value. Whether a field may be left
        without a value is the flow's to check, so it can name the section the
        field is in. A field with ``attribute_units`` also takes sensors with how
        to read their attributes, whatever the sensors' own units.
        """
        if not isinstance(data, Mapping):
            msg = "Expected an input value"
            raise vol.Invalid(msg)
        match data.get("type"):
            case "none":
                return as_none_value()
            case "entity" if VALUE_TYPE_ENTITY in self.config["kinds"]:
                value = data.get("value")
                entity_ids = cv.entity_ids(value) if isinstance(value, str | list) else []
                if not entity_ids:
                    return as_none_value()
                if (attributes := data.get("attributes")) and "attribute_units" in self.config:
                    return as_entity_value(entity_ids, attributes=_attribute_sources(entity_ids, attributes))
                for entity_id in entity_ids:
                    self._check_offered(entity_id)
                return as_entity_value(
                    entity_ids,
                    on_states=self._states(data.get("on_states")),
                    off_states=self._states(data.get("off_states")),
                )
            case "constant" if VALUE_TYPE_CONSTANT in self.config["kinds"]:
                return as_constant_value(self._constant(data.get("value")))
            case _:
                msg = "Unsupported input value"
                raise vol.Invalid(msg)

    def _check_offered(self, entity_id: str) -> None:
        """Reject an entity the field does not offer."""
        if entity_id.split(".", 1)[0] not in self.config["domains"]:
            msg = f"Entity {entity_id} is not in the domains {self.config['domains']}"
            raise vol.Invalid(msg)
        if "entities" in self.config:
            vol.In(self.config["entities"])(entity_id)

    @staticmethod
    def _states(value: object) -> list[str]:
        """Return the states an entity value lists as on or off, which the element passes through."""
        return [str(state) for state in value] if isinstance(value, list | tuple) else []

    def _constant(self, value: object) -> float | bool:
        if self.config["value_type"] == "boolean":
            return cv.boolean(value)
        number = vol.Coerce(float)(value)
        return vol.Range(min=self.config.get("min"), max=self.config.get("max"))(number)

    @staticmethod
    def translation_strings() -> Iterator[tuple[tuple[str, ...], tuple[str, ...]]]:
        """Yield the path of every label the element gives its controls, with the placeholders it fills in."""
        for key, placeholders in INPUT_STRINGS.items():
            yield ("selector", INPUT_TRANSLATION_KEY, "options", key), placeholders


__all__ = [
    "ATTRIBUTE_SOURCES_SCHEMA",
    "INPUT_SELECTOR_TYPE",
    "INPUT_STRINGS",
    "INPUT_TRANSLATION_KEY",
    "InputPreviewConfig",
    "InputSelector",
    "InputSelectorConfig",
]
