"""The selector behind the planning horizon in the hub's settings.

Home Assistant renders a selector of type ``haeo_horizon`` as the
``ha-selector-haeo_horizon`` element from HAEO's selector bundle. The element
offers the presets, a horizon that follows the forecasts of the hub's prices
and solar to their end, and a sensor that lists the times of the periods, and
reports the choice in the form HAEO stores. HAEO's elements load once a hub
exists, so the form that creates the first hub has Home Assistant's own
selector instead.
"""

from collections.abc import Iterator, Mapping
from typing import NotRequired, TypedDict

from homeassistant.components.sensor.const import DOMAIN as SENSOR_DOMAIN
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.selector import Selector
import voluptuous as vol

from custom_components.haeo.core.const import HORIZON_PRESET_DAYS
from custom_components.haeo.core.data.loader.horizon_inputs import InputEnd
from custom_components.haeo.core.schema.entity_value import as_entity_value
from custom_components.haeo.core.schema.horizon_value import (
    FOLLOWING_HORIZON_PRESET,
    HorizonInput,
    HorizonValue,
    as_horizon_following_value,
    as_horizon_preset_value,
)

HORIZON_SELECTOR_TYPE = "haeo_horizon"

# Translation key of the element's labels, under selector.<key>.options
HORIZON_TRANSLATION_KEY = "horizon"
HORIZON_STRINGS: dict[str, tuple[str, ...]] = {
    "days": (),
    "ends_first": ("time",),
    "follow": (),
    "follow_help": (),
    "last_known": ("time",),
    "length_day": (),
    "length_days": ("count",),
    "length_hour": (),
    "length_hours": ("count",),
    "length_none": (),
    "limit": (),
    "longest": (),
    "longest_empty": ("days",),
    "longest_help": (),
    "no_end_calendar": (),
    "no_end_current": (),
    "no_end_empty": (),
    "no_end_fixed": (),
    "no_end_unavailable": (),
    "no_end_limited": (),
    "no_end_unlimited": (),
    "no_end_waiting": ("days",),
    "no_limit": (),
    "not_followed": ("inputs",),
    "plan_ends": ("time",),
    "plan_length": (),
    "sensor": (),
}

_PRESET = {vol.Required("value"): str, vol.Required("label"): str}
_INPUT = {vol.Required("subentry"): str, vol.Required("section"): str, vol.Required("field"): str}
_FOLLOWING = vol.Schema(
    {
        vol.Required("type"): "preset",
        vol.Required("value"): FOLLOWING_HORIZON_PRESET,
        vol.Required("follows"): [_INPUT],
        vol.Optional("longest_days"): vol.All(int, vol.Range(min=1)),
    }
)


class HorizonPresetOption(TypedDict):
    """A preset the element offers, with its translated label."""

    value: str
    label: str


class HorizonInputOption(TypedDict):
    """An input the horizon can follow, with its name for the user and where its forecast ends.

    ``end`` is missing for an input without an end, for the reason ``kind``
    gives, and is the last known one for an input without data now. An input
    with data has its ``values``, evenly spaced from the config's ``now`` to
    its ``end``, for a graph.
    """

    input: HorizonInput
    label: str
    kind: str
    end: NotRequired[float]
    values: NotRequired[list[float]]


class HorizonRejection(TypedDict):
    """A submitted horizon that cannot be saved, and why, in the user's words."""

    value: HorizonValue
    error: str


class HorizonSelectorConfig(TypedDict):
    """What the horizon element offers.

    A horizon that follows inputs is stored with ``following_preset``, and is
    ``following_days`` long without an end to follow or a limit. The element shows the error of a
    ``rejected`` horizon for as long as it is chosen.
    """

    presets: list[HorizonPresetOption]
    inputs: list[HorizonInputOption]
    now: float
    following_preset: str
    following_days: int
    rejected: NotRequired[HorizonRejection]


class HorizonSettingsSelector(Selector[HorizonSelectorConfig]):
    """Select the planning horizon: a preset, the end of the hub's forecasts, or a sensor listing its times."""

    selector_type = HORIZON_SELECTOR_TYPE

    CONFIG_SCHEMA = vol.Schema(
        {
            vol.Required("presets"): [_PRESET],
            vol.Required("inputs"): [
                {
                    vol.Required("input"): _INPUT,
                    vol.Required("label"): str,
                    vol.Required("kind"): vol.In([kind.value for kind in InputEnd]),
                    vol.Optional("end"): vol.Coerce(float),
                    vol.Optional("values"): [vol.Coerce(float)],
                }
            ],
            vol.Required("now"): vol.Coerce(float),
            vol.Required("following_preset"): str,
            vol.Required("following_days"): int,
            vol.Optional("rejected"): {vol.Required("value"): dict, vol.Required("error"): str},
        }
    )

    def __call__(self, data: object) -> HorizonValue:
        """Validate a submitted horizon.

        An input whose element was deleted since is left out. Whether a sensor
        was chosen is the flow's to check, so it can name the section the field is in.
        """
        if not isinstance(data, Mapping):
            msg = "Expected a planning horizon"
            raise vol.Invalid(msg)
        match data.get("type"), data.get("value"):
            case "preset", _ if "follows" in data:
                followed = _FOLLOWING(data)
                offered = [option["input"] for option in self.config["inputs"]]
                return as_horizon_following_value(
                    [horizon_input for horizon_input in followed["follows"] if horizon_input in offered],
                    longest_days=followed.get("longest_days"),
                )
            case "preset", preset:
                return as_horizon_preset_value(vol.In(list(HORIZON_PRESET_DAYS))(preset))
            case "entity", ([] | [_]) as entity_ids:
                return as_entity_value([cv.entity_domain(SENSOR_DOMAIN)(entity_id) for entity_id in entity_ids])
            case _:
                msg = "Choose a planning horizon"
                raise vol.Invalid(msg)

    @staticmethod
    def translation_strings() -> Iterator[tuple[tuple[str, ...], tuple[str, ...]]]:
        """Yield the path of every label the element gives its controls, with the placeholders it fills in."""
        for key, placeholders in HORIZON_STRINGS.items():
            yield ("selector", HORIZON_TRANSLATION_KEY, "options", key), placeholders


__all__ = [
    "HORIZON_SELECTOR_TYPE",
    "HorizonInputOption",
    "HorizonPresetOption",
    "HorizonRejection",
    "HorizonSelectorConfig",
    "HorizonSettingsSelector",
]
