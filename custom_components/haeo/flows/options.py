"""Options flow for HAEO hub management."""

from collections.abc import Mapping
import logging
from typing import TYPE_CHECKING, Any, Literal  # noqa: TID251  # HA flow signatures are Any-typed upstream

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry, ConfigFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.helpers.translation import async_get_translations
import voluptuous as vol

from custom_components.haeo.const import CONF_RECORD_FORECASTS, DOMAIN
from custom_components.haeo.core.const import (
    CONF_ADVANCED_MODE,
    CONF_DEBOUNCE_SECONDS,
    CONF_HORIZON,
    CONF_INPUT_HOLD_SECONDS,
    CONF_RELAX_INFEASIBLE,
)
from custom_components.haeo.flows.horizon import async_horizon_preset_labels, horizon_settings_field, validate_horizon
from custom_components.haeo.flows.horizon_selector import HorizonRejection

from . import HUB_SECTION_ADVANCED, HUB_SECTION_COMMON, get_hub_options_schema

if TYPE_CHECKING:
    from custom_components.haeo import HaeoConfigEntry

_LOGGER = logging.getLogger(__name__)


def validate_hub_settings(hass: HomeAssistant, entry: ConfigEntry, user_input: Mapping[str, Any]) -> dict[str, str]:
    """Return the form errors for submitted hub settings."""
    errors: dict[str, str] = {}
    validate_horizon(
        hass,
        user_input[HUB_SECTION_COMMON][CONF_HORIZON],
        errors,
        error_key=CONF_HORIZON,
        entry=entry,
    )
    return errors


def hub_settings_data(entry: ConfigEntry, user_input: Mapping[str, Any]) -> dict[str, Any]:
    """Return the hub entry data with the submitted hub settings applied."""
    advanced = user_input[HUB_SECTION_ADVANCED]
    return {
        **entry.data,
        HUB_SECTION_COMMON: {
            **entry.data[HUB_SECTION_COMMON],
            CONF_HORIZON: user_input[HUB_SECTION_COMMON][CONF_HORIZON],
        },
        HUB_SECTION_ADVANCED: {
            **entry.data.get(HUB_SECTION_ADVANCED, {}),
            CONF_DEBOUNCE_SECONDS: advanced[CONF_DEBOUNCE_SECONDS],
            CONF_INPUT_HOLD_SECONDS: advanced[CONF_INPUT_HOLD_SECONDS],
            CONF_ADVANCED_MODE: advanced[CONF_ADVANCED_MODE],
            CONF_RELAX_INFEASIBLE: advanced[CONF_RELAX_INFEASIBLE],
        },
        CONF_RECORD_FORECASTS: advanced.get(CONF_RECORD_FORECASTS, False),
    }


async def async_hub_settings_schema(
    hass: HomeAssistant,
    entry: "HaeoConfigEntry",
    user_input: Mapping[str, Any] | None,
    errors: Mapping[str, str],
    *,
    flow: Literal["config", "options"],
) -> vol.Schema:
    """Return the hub settings form schema, defaulting to the entry's current settings.

    The horizon field gets the error of a submitted horizon to show, in the
    words the given flow has for it.
    """
    rejected: HorizonRejection | None = None
    if user_input is not None and CONF_HORIZON in errors:
        translations = await async_get_translations(hass, hass.config.language, flow, integrations=[DOMAIN])
        rejected = {
            "value": user_input[HUB_SECTION_COMMON][CONF_HORIZON],
            "error": translations[f"component.{DOMAIN}.{flow}.error.{errors[CONF_HORIZON]}"],
        }
    preset_labels = await async_horizon_preset_labels(hass)
    return get_hub_options_schema(entry, horizon_settings_field(hass, entry, preset_labels, rejected))


class HubOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for HAEO hub."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Configure hub settings."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = validate_hub_settings(self.hass, self.config_entry, user_input)
            if not errors:
                self.hass.config_entries.async_update_entry(
                    self.config_entry, data=hub_settings_data(self.config_entry, user_input)
                )
                return self.async_create_entry(title="", data={})

        # A form shown again keeps what was filled in
        data_schema = self.add_suggested_values_to_schema(
            await async_hub_settings_schema(self.hass, self.config_entry, user_input, errors, flow="options"),
            user_input,
        )
        return self.async_show_form(step_id="init", data_schema=data_schema, errors=errors)
