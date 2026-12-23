"""Schema values for the hub's planning horizon."""

from collections.abc import Mapping, Sequence
from typing import Final, Literal, NotRequired, TypedDict, TypeGuard

from custom_components.haeo.core.const import HORIZON_PRESET_7_DAYS
from custom_components.haeo.core.schema.entity_value import EntityValue

VALUE_TYPE_PRESET = "preset"

FOLLOWING_HORIZON_PRESET: Final = HORIZON_PRESET_7_DAYS
"""The preset of a horizon that follows inputs, for when none of them has an end and it has no limit."""


class HorizonInput(TypedDict):
    """An element's input field whose forecast the planning horizon follows to its end."""

    subentry: str
    section: str
    field: str


class HorizonPresetValue(TypedDict):
    """Schema value for a planning horizon preset.

    With ``follows`` the horizon ends where the first of those inputs' forecasts
    ends, or after ``longest_days`` when that is earlier or none of them has an
    end. That is missing for a horizon without a limit, which is as long as the
    preset while there is no end either.
    """

    type: Literal["preset"]
    value: str
    follows: NotRequired[list[HorizonInput]]
    longest_days: NotRequired[int]


type HorizonValue = HorizonPresetValue | EntityValue


def as_horizon_preset_value(preset: str) -> HorizonPresetValue:
    """Create a planning horizon preset schema value."""
    return {"type": VALUE_TYPE_PRESET, "value": preset}


def as_horizon_following_value(inputs: Sequence[HorizonInput], *, longest_days: int | None) -> HorizonPresetValue:
    """Create the schema value of a planning horizon that ends where the first of the inputs' forecasts ends."""
    value: HorizonPresetValue = {
        "type": VALUE_TYPE_PRESET,
        "value": FOLLOWING_HORIZON_PRESET,
        "follows": list(inputs),
    }
    if longest_days is not None:
        value["longest_days"] = longest_days
    return value


def is_horizon_preset_value(value: object) -> TypeGuard[HorizonPresetValue]:
    """Return True if value is a planning horizon preset schema value."""
    return isinstance(value, Mapping) and value.get("type") == VALUE_TYPE_PRESET and isinstance(value.get("value"), str)


__all__ = [
    "FOLLOWING_HORIZON_PRESET",
    "VALUE_TYPE_PRESET",
    "HorizonInput",
    "HorizonPresetValue",
    "HorizonValue",
    "as_horizon_following_value",
    "as_horizon_preset_value",
    "is_horizon_preset_value",
]
