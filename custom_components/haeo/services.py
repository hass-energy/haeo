"""Service actions for HAEO integration."""

from datetime import datetime
import json
import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.json import ExtendedJSONEncoder
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.system_info import async_get_system_info
from homeassistant.loader import Manifest, async_get_custom_components, async_get_integration
from homeassistant.setup import async_get_domain_setup_times
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SERVICE_SAVE_DIAGNOSTICS = "save_diagnostics"
SERVICE_OPTIMIZE = "optimize"
ATTR_CONFIG_ENTRY = "config_entry"
ATTR_TIMESTAMP = "time"
ATTR_IMMEDIATE = "immediate"


def _format_manifest(manifest: Manifest) -> Manifest:
    """Format manifest for diagnostics.

    Remove the @ from codeowners so that when users paste the codeowners
    into the repository, it will not notify the users in the codeowners file.
    """
    manifest_copy = manifest.copy()
    if "codeowners" in manifest_copy:
        manifest_copy["codeowners"] = [codeowner.lstrip("@") for codeowner in manifest_copy["codeowners"]]
    return manifest_copy


async def _build_diagnostics_payload(hass: HomeAssistant, data: dict[str, object]) -> dict[str, object]:
    """Build full diagnostics payload matching Home Assistant's format.

    Includes system info, custom components, integration manifest, and setup times.
    """
    # Get system info
    hass_sys_info = await async_get_system_info(hass)
    hass_sys_info["run_as_root"] = hass_sys_info["user"] == "root"
    del hass_sys_info["user"]

    # Get custom components info
    all_custom_components = await async_get_custom_components(hass)
    custom_components = {
        cc_domain: {
            "documentation": cc_obj.documentation,
            "version": cc_obj.version,
            "requirements": cc_obj.requirements,
        }
        for cc_domain, cc_obj in all_custom_components.items()
    }

    # Get integration manifest
    integration = await async_get_integration(hass, DOMAIN)

    # Get issues for this domain
    issue_registry = ir.async_get(hass)
    issues = [issue_reg.to_json() for issue_id, issue_reg in issue_registry.issues.items() if issue_id[0] == DOMAIN]

    return {
        "home_assistant": hass_sys_info,
        "custom_components": custom_components,
        "integration_manifest": _format_manifest(integration.manifest),
        "setup_times": async_get_domain_setup_times(hass, DOMAIN),
        "data": data,
        "issues": issues,
    }


async def async_save_diagnostics(hass: HomeAssistant, data: dict[str, object], kind: str, time: datetime) -> Path:
    """Write a diagnostics file named for its kind and time, and return its path.

    Files go to ``haeo/diagnostics`` in the configuration directory, in the format
    Home Assistant's own diagnostics download uses.
    """
    # Microseconds keep files written in the same second apart
    filepath = Path(hass.config.path("haeo", "diagnostics", f"{kind}_{time:%Y-%m-%d_%H%M%S.%f}.json"))
    output = await _build_diagnostics_payload(hass, data)

    def write_diagnostics() -> None:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with filepath.open("w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, cls=ExtendedJSONEncoder)

    await hass.async_add_executor_job(write_diagnostics)
    _LOGGER.info("HAEO diagnostics saved to %s", filepath)
    return filepath


async def async_setup_services(hass: HomeAssistant) -> None:
    """Set up HAEO services."""

    async def async_handle_save_diagnostics(call: ServiceCall) -> None:
        """Handle the save_diagnostics service call."""
        # Import diagnostics module here to avoid circular imports
        from .diagnostics import collect_diagnostics  # noqa: PLC0415

        entry_id = call.data[ATTR_CONFIG_ENTRY]
        target_timestamp: datetime | None = call.data.get(ATTR_TIMESTAMP)
        # The datetime selector sends a time without a zone, which means Home
        # Assistant's; left naive, the recorder would read it in the OS zone
        if target_timestamp is not None and target_timestamp.tzinfo is None:
            target_timestamp = target_timestamp.replace(tzinfo=dt_util.get_default_time_zone())

        # Validate config entry exists
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="config_entry_not_found",
                translation_placeholders={"entry_id": entry_id},
            )

        # Validate it's a HAEO entry
        if entry.domain != DOMAIN:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="config_entry_wrong_domain",
                translation_placeholders={"entry_id": entry_id, "domain": entry.domain},
            )

        # Validate entry is loaded
        if entry.state is not ConfigEntryState.LOADED:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="config_entry_not_loaded",
                translation_placeholders={"entry_id": entry_id, "state": str(entry.state)},
            )

        # Past states come from the recorder
        if target_timestamp is not None and "recorder" not in hass.config.components:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="recorder_not_loaded")

        # Get diagnostics data — pass target_time for historical, omit for current
        result = await collect_diagnostics(hass, entry, target_time=target_timestamp)

        # Validate that historical queries returned all expected data
        if target_timestamp is not None and result.missing_entity_ids:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_history_at_time",
                translation_placeholders={
                    "time": target_timestamp.isoformat(),
                    "missing": ", ".join(result.missing_entity_ids),
                },
            )

        await async_save_diagnostics(hass, result.to_dict(), "diagnostics", target_timestamp or dt_util.now())

    # The file goes into the configuration directory and holds the whole HAEO configuration,
    # which only administrators can read through Home Assistant's own diagnostics download
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_SAVE_DIAGNOSTICS,
        async_handle_save_diagnostics,
        schema=vol.Schema({vol.Required(ATTR_CONFIG_ENTRY): cv.string, vol.Optional(ATTR_TIMESTAMP): cv.datetime}),
    )

    async def async_handle_run_optimizer(call: ServiceCall) -> None:
        """Handle the run_optimizer service call.

        Returns once the next optimization has finished, whatever the auto-optimize
        setting. It starts at once unless the call turns immediate off, which waits
        out the debounce window.
        """
        # Import here to avoid circular imports
        from . import HaeoConfigEntry  # noqa: PLC0415

        entry_id = call.data[ATTR_CONFIG_ENTRY]

        # Validate config entry exists
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="config_entry_not_found",
                translation_placeholders={"entry_id": entry_id},
            )

        # Validate it's a HAEO entry
        if entry.domain != DOMAIN:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="config_entry_wrong_domain",
                translation_placeholders={"entry_id": entry_id, "domain": entry.domain},
            )

        # Validate entry is loaded
        if entry.state is not ConfigEntryState.LOADED:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="config_entry_not_loaded",
                translation_placeholders={"entry_id": entry_id, "state": str(entry.state)},
            )

        # Get runtime data and coordinator
        typed_entry: HaeoConfigEntry = entry
        runtime_data = typed_entry.runtime_data
        if not runtime_data or not runtime_data.coordinator:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="config_entry_not_loaded",
                translation_placeholders={"entry_id": entry_id, "state": "no coordinator"},
            )

        _LOGGER.info("Running optimization for %s (manual trigger)", entry_id)
        await runtime_data.coordinator.async_run_optimization(immediate=call.data[ATTR_IMMEDIATE], context=call.context)

    hass.services.async_register(
        DOMAIN,
        SERVICE_OPTIMIZE,
        async_handle_run_optimizer,
        schema=vol.Schema(
            {vol.Required(ATTR_CONFIG_ENTRY): cv.string, vol.Optional(ATTR_IMMEDIATE, default=True): cv.boolean}
        ),
    )
