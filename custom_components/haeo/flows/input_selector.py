"""The selector behind every HAEO input field.

Home Assistant renders a selector of type ``haeo_input`` as the
``ha-selector-haeo_input`` element from HAEO's selector bundle. The element
shows the field's value directly (nothing, a fixed value, or a list of
entities) and reports it in the same discriminated form HAEO stores, so the
flow saves what it receives.
"""

from collections.abc import Iterator, Mapping
from typing import Literal, NotRequired, TypedDict

from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.selector import Selector
import voluptuous as vol

from custom_components.haeo.core.schema import (
    VALUE_TYPE_CONSTANT,
    VALUE_TYPE_ENTITY,
    VALUE_TYPE_NONE,
    SchemaValue,
    as_constant_value,
    as_entity_value,
    as_none_value,
)

INPUT_SELECTOR_TYPE = "haeo_input"

# Translation key of the element's labels, under selector.<key>.options
INPUT_TRANSLATION_KEY = "input"
# The element's text: accessible labels, the fixed value's label, and the words for on and off, with their placeholders
INPUT_STRINGS: dict[str, tuple[str, ...]] = {
    "add_all": ("count",),
    "current_value": ("value",),
    "enter_value": ("label",),
    "fixed": (),
    "fixed_value": ("value",),
    "forecast": (),
    "no_windows": ("hours",),
    "off": (),
    "on": (),
    "preview": ("hours", "max", "min", "now"),
    "remove": ("name",),
    "search": ("label",),
    "window": ("end", "start", "value"),
    "window_done": ("done", "end", "start", "value"),
    "window_no_value": ("end", "start", "summary"),
    "window_unreadable": ("end", "start", "text"),
    "windows": ("hours",),
}

type InputKind = Literal["entity", "constant", "none"]


class InputPreviewConfig(TypedDict):
    """How the element previews what a field's entities combine to: the ``haeo/input_preview`` command's arguments."""

    output_type: str
    boundaries: bool
    non_negative: bool


class WindowPreviewConfig(TypedDict):
    """How a calendar field previews its windows: the ``haeo/window_preview`` command's arguments.

    Values are in ``unit``. ``meter_field`` is the field in the same section
    whose meters count what the open window has had so far, if any.
    """

    output_type: str
    unit: str
    meter_field: str | None


class InputSelectorConfig(TypedDict):
    """What the input element offers.

    A field offers the entities in its domains, or only those in ``entities``
    when it filters them further, such as by unit. A field that
    ``reads_forecasts`` shows each entity carrying a forecast by a preview of
    its values from now, which the element fetches once for the hub
    ``entry_id`` with ``haeo/entity_previews``; it reads the rest, and a field
    that does not read forecasts reads every entity, as their current value.
    ``preview`` is set for a field feeding a time series input, and
    ``windows`` for a field feeding calendar inputs.
    """

    entry_id: str
    kinds: list[InputKind]
    value_type: Literal["number", "boolean"]
    domains: list[str]
    reads_forecasts: bool
    entities: NotRequired[list[str]]
    preview: NotRequired[InputPreviewConfig]
    windows: NotRequired[WindowPreviewConfig]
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
            vol.Optional("windows"): {
                vol.Required("output_type"): str,
                vol.Required("unit"): str,
                vol.Required("meter_field"): vol.Any(None, str),
            },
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
        field is in.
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
    "INPUT_SELECTOR_TYPE",
    "INPUT_STRINGS",
    "INPUT_TRANSLATION_KEY",
    "InputPreviewConfig",
    "InputSelector",
    "InputSelectorConfig",
    "WindowPreviewConfig",
]
