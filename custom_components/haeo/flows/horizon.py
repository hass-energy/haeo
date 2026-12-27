"""Planning horizon field shared by the hub setup and options forms."""

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any  # noqa: TID251  # Selector.__call__ is Any-typed upstream

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    ChooseSelector,
    ChooseSelectorChoiceConfig,
    ChooseSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util
import voluptuous as vol

from custom_components.haeo.const import DOMAIN
from custom_components.haeo.core.const import (
    CONF_HORIZON,
    HORIZON_PRESET_5_DAYS,
    HORIZON_PRESET_DAYS,
    HUB_SECTION_COMMON,
)
from custom_components.haeo.core.data.forecast_times import floor_timestamp, forecast_boundaries
from custom_components.haeo.core.schema.entity_value import as_entity_value
from custom_components.haeo.core.schema.horizon_value import (
    FOLLOWING_HORIZON_PRESET,
    HorizonInput,
    HorizonValue,
    as_horizon_preset_value,
    is_horizon_preset_value,
)
from custom_components.haeo.flows.horizon_selector import (
    HorizonInputOption,
    HorizonRejection,
    HorizonSelectorConfig,
    HorizonSettingsSelector,
)
from custom_components.haeo.horizon_inputs import HorizonInputReader, input_key

if TYPE_CHECKING:
    from custom_components.haeo import HaeoConfigEntry

CHOICE_PRESET = "preset"
CHOICE_ENTITY = "entity"


class HorizonSelector(ChooseSelector):  # type: ignore[type-arg]  # registering a selector erases its config type parameter
    """Choose a horizon preset or a forecast entity, returning the stored horizon value."""

    def __call__(self, data: Any) -> HorizonValue:  # matches upstream Selector.__call__(self, data: Any) signature
        """Validate the selection and convert it to a horizon value."""
        value = str(super().__call__(data))  # type: ignore[misc]  # ChooseSelector is generic upstream without a usable type argument
        if isinstance(data, Mapping):
            choice = data["active_choice"]
        else:
            choice = CHOICE_PRESET if value in HORIZON_PRESET_DAYS else CHOICE_ENTITY
        if choice == CHOICE_PRESET:
            return as_horizon_preset_value(value)
        return as_entity_value([value])


async def async_horizon_preset_labels(hass: HomeAssistant) -> dict[str, str]:
    """Return the translated label of each horizon preset.

    Home Assistant's choose selector does not pass translations down to a
    select inside it, so the presets would show their raw values. The form
    gives the select its labels instead.
    """
    translations = await async_get_translations(hass, hass.config.language, "selector", integrations=[DOMAIN])
    return {
        preset: translations.get(f"component.{DOMAIN}.selector.horizon_preset.options.{preset}", preset)
        for preset in HORIZON_PRESET_DAYS
    }


def horizon_field(preset_labels: Mapping[str, str]) -> tuple[vol.Required, HorizonSelector]:
    """Return the schema entry for the planning horizon of a new hub."""
    preset_choice = ChooseSelectorChoiceConfig(
        selector=SelectSelector(
            SelectSelectorConfig(
                options=[SelectOptionDict(value=preset, label=preset_labels[preset]) for preset in HORIZON_PRESET_DAYS],
                mode=SelectSelectorMode.DROPDOWN,
                translation_key="horizon_preset",
            )
        ).serialize()["selector"]
    )
    entity_choice = ChooseSelectorChoiceConfig(
        selector=EntitySelector(EntitySelectorConfig(domain="sensor")).serialize()["selector"]
    )
    choices = {CHOICE_PRESET: preset_choice, CHOICE_ENTITY: entity_choice}
    selector = HorizonSelector(ChooseSelectorConfig(choices=choices, translation_key="horizon_source"))
    return vol.Required(CONF_HORIZON, default=HORIZON_PRESET_5_DAYS), selector


def horizon_settings_field(
    hass: HomeAssistant,
    entry: "HaeoConfigEntry",
    preset_labels: Mapping[str, str],
    rejected: HorizonRejection | None = None,
) -> tuple[vol.Required, HorizonSettingsSelector]:
    """Return the schema entry for the planning horizon of an existing hub, defaulting to its current horizon.

    The field shows why a horizon was rejected itself, because Home Assistant
    keeps an error on the form until the next submit, whatever is chosen.
    """
    now = floor_timestamp(dt_util.utcnow().timestamp(), 60)
    config = HorizonSelectorConfig(
        presets=[{"value": preset, "label": preset_labels[preset]} for preset in HORIZON_PRESET_DAYS],
        inputs=_input_options(hass, entry, now),
        now=now,
        following_preset=FOLLOWING_HORIZON_PRESET,
        following_days=HORIZON_PRESET_DAYS[FOLLOWING_HORIZON_PRESET],
    )
    if rejected is not None:
        config["rejected"] = rejected
    default = entry.data[HUB_SECTION_COMMON][CONF_HORIZON]
    return vol.Required(CONF_HORIZON, default=default), HorizonSettingsSelector(config)


def _input_options(hass: HomeAssistant, entry: "HaeoConfigEntry", now: float) -> list[HorizonInputOption]:
    """Return every input of the hub its horizon can follow, as it reads now."""
    reader = HorizonInputReader(hass, entry)
    # A hub that is not running has no last known ends
    runtime_data = entry.runtime_data if entry.state is ConfigEntryState.LOADED else None
    options: list[HorizonInputOption] = []
    for key, reading in reader.read(reader.keys, now).inputs.items():
        option: HorizonInputOption = {"input": key.as_input(), "label": reader.label(key), "kind": reading.kind.value}
        if reading.end is not None:
            option["end"] = reading.end
            option["values"] = reading.sample(now, reading.end)
        elif not reading.kind.is_endless and runtime_data is not None:
            last_known = runtime_data.horizon_manager.last_known_end(key)
            if last_known is not None and last_known > now:
                option["end"] = last_known
        options.append(option)
    return options


def _follows_only_endless(hass: HomeAssistant, entry: "HaeoConfigEntry", follows: list[HorizonInput]) -> bool:
    """Return whether none of the followed inputs has an end as it is configured."""
    readings = HorizonInputReader(hass, entry).read(map(input_key, follows), dt_util.utcnow().timestamp())
    return all(reading.kind.is_endless for reading in readings.inputs.values())


def validate_horizon(
    hass: HomeAssistant,
    horizon: HorizonValue,
    errors: dict[str, str],
    *,
    error_key: str,
    entry: "HaeoConfigEntry | None",
) -> None:
    """Add an error under error_key when the horizon would have no end, or its entity cannot provide it.

    A horizon that follows inputs without a limit needs one with an end. One
    that only has no data for now will do, as its end comes back by itself.

    The entity must currently report a forecast of at least two increasing
    times. It cannot belong to this hub, because the hub's sensors are
    computed on its horizon.

    The horizon field sits inside a form section, and Home Assistant only shows
    errors for top-level form fields. The form of a new hub passes the section
    as error_key, and the settings the field, which shows its error itself.
    """
    if is_horizon_preset_value(horizon):
        if (
            entry is not None
            and "follows" in horizon
            and "longest_days" not in horizon
            and _follows_only_endless(hass, entry, horizon["follows"])
        ):
            errors[error_key] = "horizon_endless"
        return
    if not horizon["value"]:
        errors[error_key] = "horizon_missing"
        return
    entity_id = horizon["value"][0]
    registry_entry = er.async_get(hass).async_get(entity_id)
    if entry is not None and registry_entry is not None and registry_entry.config_entry_id == entry.entry_id:
        errors[error_key] = "horizon_entity_from_this_hub"
        return
    state = hass.states.get(entity_id)
    if state is None:
        errors[error_key] = "horizon_entity_invalid"
        return
    try:
        forecast_boundaries(state, dt_util.get_default_time_zone())
    except ValueError:
        errors[error_key] = "horizon_entity_invalid"


__all__ = ["HorizonSelector", "horizon_field", "horizon_settings_field", "validate_horizon"]
