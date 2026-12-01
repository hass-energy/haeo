"""Websocket commands the frontend calls."""

import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any, Final  # noqa: TID251  # websocket messages are JSON dicts

from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.const import ERR_INVALID_FORMAT, ERR_NOT_FOUND
from homeassistant.components.websocket_api.decorators import async_response, require_admin, websocket_command
from homeassistant.components.websocket_api.messages import event_message
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey
import numpy as np
import voluptuous as vol

from custom_components.haeo.core.adapters.buffer_preview import buffer_config, preview_buffer, unused_name
from custom_components.haeo.core.annotated_state import AnnotatedStateMachine, CalendarStateMachine
from custom_components.haeo.core.const import CONF_NAME
from custom_components.haeo.core.data.loader.calendar import (
    CalendarEventData,
    event_previews,
    load_calendar_events,
    open_window_start,
)
from custom_components.haeo.core.data.loader.config_loader import load_element_config, load_fused_sensors
from custom_components.haeo.core.data.loader.meter import resolve_meter
from custom_components.haeo.core.data.util.input_values import InputError, enforce_non_negative
from custom_components.haeo.core.model.const import OutputType
from custom_components.haeo.core.state import StateMachine
from custom_components.haeo.flows.entity_metadata import extract_entity_metadata
from custom_components.haeo.inputs.calendar_loader import async_fetch_calendar_events
from custom_components.haeo.inputs.ha_state_machine import HomeAssistantStateMachine
from custom_components.haeo.inputs.meter_history import MeterHistory

from .const import DOMAIN

if TYPE_CHECKING:
    from . import HaeoConfigEntry

INPUT_PREVIEW = f"{DOMAIN}/input_preview"
WINDOW_PREVIEW = f"{DOMAIN}/window_preview"
BUFFER_PREVIEW = f"{DOMAIN}/buffer_preview"
SUBSCRIBE_FRONTEND = f"{DOMAIN}/subscribe_frontend"
ENTITY_PREVIEWS = f"{DOMAIN}/entity_previews"

# The versioned path HAEO's frontend bundles are served from, which a page compares with the path it loaded them from
FRONTEND_PATH: HassKey[str] = HassKey(f"{DOMAIN}_frontend_path")


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register HAEO's websocket commands."""
    websocket_api.async_register_command(hass, ws_input_preview)
    websocket_api.async_register_command(hass, ws_window_preview)
    websocket_api.async_register_command(hass, ws_buffer_preview)
    websocket_api.async_register_command(hass, ws_subscribe_frontend)
    websocket_api.async_register_command(hass, ws_entity_previews)


@require_admin
@websocket_command({vol.Required("type"): ENTITY_PREVIEWS, vol.Required("entry_id"): str})
@callback
def ws_entity_previews(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Send a preview of every entity carrying a forecast, as the hub's input fields show it.

    Each preview holds its forecast's values from now, and is empty when there
    is none to show. Every input field of a page shares the one answer.
    """
    entry: HaeoConfigEntry | None = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "HAEO hub not found")
        return
    previews = {
        metadata.entity_id: list(metadata.preview)
        for metadata in extract_entity_metadata(hass, entry)
        if metadata.forecast
    }
    connection.send_result(msg["id"], previews)


# Where the reload prompt's words live in HAEO's translations
FRONTEND_TRANSLATION_PREFIX = f"component.{DOMAIN}.selector.frontend.options."


@websocket_command({vol.Required("type"): SUBSCRIBE_FRONTEND, vol.Optional("language", default="en"): str})
@async_response
async def ws_subscribe_frontend(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Send the path HAEO's frontend bundles are served from now, and the words of the prompt to reload.

    A page loaded before HAEO was upgraded runs bundles from an older path. The
    frontend sends its subscriptions again when it reconnects after a restart,
    so such a page learns the new path and can offer to reload. The words come
    in the page's language, as a dashboard has not loaded HAEO's translations.
    """
    strings = await async_get_translations(hass, msg["language"], "selector", [DOMAIN])
    connection.subscriptions[msg["id"]] = lambda: None
    connection.send_result(msg["id"])
    connection.send_message(
        event_message(
            msg["id"],
            {
                "path": hass.data.get(FRONTEND_PATH),
                "updated": strings.get(f"{FRONTEND_TRANSLATION_PREFIX}updated", ""),
                "reload": strings.get(f"{FRONTEND_TRANSLATION_PREFIX}reload", ""),
            },
        )
    )


# The name a buffer being configured takes in its preview, when it has none yet
PREVIEW_BUFFER_NAME = "buffer preview"


@require_admin
@websocket_command(
    {
        vol.Required("type"): BUFFER_PREVIEW,
        vol.Required("entry_id"): str,
        vol.Optional("replaces"): vol.Any(None, str),
        vol.Required("buffer"): dict,
    }
)
@async_response
async def ws_buffer_preview(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Plan once with a buffer as the form has it, and return what it would hold and how the batteries would charge.

    The buffer replaces the element named ``replaces``, the one being
    reconfigured, and every element reads its inputs as they are now. Both
    plans are solved from the same inputs, so they line up with the horizon
    sent with them.
    """
    entry: HaeoConfigEntry | None = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED or not entry.runtime_data:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "HAEO hub is not loaded")
        return
    runtime_data = entry.runtime_data
    coordinator = runtime_data.coordinator
    if coordinator is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "HAEO hub is not loaded")
        return
    times = runtime_data.horizon_manager.get_forecast_timestamps()
    try:
        hub = coordinator.loaded_configs()
        draft = buffer_config(msg.get("replaces") or unused_name(hub, PREVIEW_BUFFER_NAME), msg["buffer"])
        if draft is None:
            connection.send_error(msg["id"], ERR_INVALID_FORMAT, "The buffer needs a battery, a window, and a cost")
            return
        loaded = load_element_config(draft[CONF_NAME], draft, HomeAssistantStateMachine(hass), times)
        result = await hass.async_add_executor_job(
            partial(
                preview_buffer,
                hub,
                loaded,
                runtime_data.horizon_manager.periods_seconds,
                relax_infeasible=coordinator.relax_infeasible,
            )
        )
    except (InputError, KeyError, TypeError, ValueError) as error:
        connection.send_error(msg["id"], ERR_INVALID_FORMAT, str(error))
        return
    connection.send_result(msg["id"], {"times": list(times), **result, "days": _midnights(times)})


@require_admin
@websocket_command(
    {
        vol.Required("type"): INPUT_PREVIEW,
        vol.Required("entry_id"): str,
        vol.Required("entity_ids"): cv.entity_ids,
        vol.Required("output_type"): vol.Coerce(OutputType),
        vol.Required("boundaries"): bool,
        vol.Required("non_negative"): bool,
    }
)
@callback
def ws_input_preview(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Combine an input's entities on the hub's horizon, as the optimizer will read them.

    The result has the horizon's boundaries, the combined values, and the
    local midnights within the horizon in Home Assistant's time zone.
    """
    entry: HaeoConfigEntry | None = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED or not entry.runtime_data:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "HAEO hub is not loaded")
        return
    times = entry.runtime_data.horizon_manager.get_forecast_timestamps()
    try:
        values = load_fused_sensors(
            HomeAssistantStateMachine(hass),
            msg["entity_ids"],
            times,
            output_type=msg["output_type"],
            boundaries=msg["boundaries"],
        )
        if values is not None and msg["non_negative"]:
            values = enforce_non_negative(np.array(values)).tolist()
    except InputError as error:
        connection.send_error(msg["id"], ERR_INVALID_FORMAT, str(error))
        return
    if values is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "An entity has no data")
        return
    connection.send_result(msg["id"], {"times": list(times), "values": values, "days": _midnights(times)})


# Longest a window preview waits for its calendars' events and its meters' recorded totals
WINDOW_PREVIEW_TIMEOUT: Final = 10


@require_admin
@websocket_command(
    {
        vol.Required("type"): WINDOW_PREVIEW,
        vol.Required("entry_id"): str,
        vol.Required("entity_ids"): cv.entity_ids,
        vol.Required("output_type"): vol.Coerce(OutputType),
        vol.Optional("meter_ids", default=list): cv.entity_ids,
    }
)
@async_response
async def ws_window_preview(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Return the events a calendar field's calendars hold on the hub's horizon, with the value read from each.

    Calendars are read as their inputs read them: their events are fetched,
    and a calendar state that already carries events, as a replayed one does,
    keeps them. A calendar whose events cannot be read is an error, as its
    inputs read it as unavailable. ``done`` is how much the meters rose since
    the window open at the horizon start began, or None without meters or
    when they cannot be read.
    """
    entry: HaeoConfigEntry | None = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED or not entry.runtime_data:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "HAEO hub is not loaded")
        return
    times = entry.runtime_data.horizon_manager.get_forecast_timestamps()
    calendar_ids: list[str] = msg["entity_ids"]
    meter_ids: list[str] = msg["meter_ids"]
    output_type: OutputType = msg["output_type"]
    start, end = (datetime.fromtimestamp(time, tz=UTC) for time in (times[0], times[-1]))
    try:
        async with asyncio.timeout(WINDOW_PREVIEW_TIMEOUT):
            fetched = await asyncio.gather(
                *(async_fetch_calendar_events(hass, entity_id, start, end) for entity_id in calendar_ids)
            )
    except TimeoutError:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "The calendars did not answer in time")
        return
    calendars = CalendarStateMachine(HomeAssistantStateMachine(hass), dict(zip(calendar_ids, fetched, strict=True)))
    found = [load_calendar_events(calendars.get(entity_id), calendars.time_zone) for entity_id in calendar_ids]
    events = [event for calendar_events in found if calendar_events is not None for event in calendar_events]
    if any(calendar_events is None for calendar_events in found):
        # Its inputs read such a calendar as unavailable, so an empty preview would mislead
        connection.send_error(msg["id"], ERR_NOT_FOUND, "A calendar's events could not be read")
        return
    done = (
        await _meters_done(hass, meter_ids, calendar_ids, calendars, events, output_type, times) if meter_ids else None
    )
    connection.send_result(
        msg["id"],
        {
            "start": times[0],
            "end": times[-1],
            "events": event_previews(events, output_type, times[0], times[-1]),
            "done": done,
            "days": _midnights(times),
        },
    )


async def _meters_done(
    hass: HomeAssistant,
    meter_ids: list[str],
    calendar_ids: list[str],
    calendars: StateMachine,
    events: list[CalendarEventData],
    output_type: OutputType,
    times: Sequence[float],
) -> float | None:
    """Return how much the meters rose since the window open at the horizon start began, as the meter input reads it.

    Returns None when the meters' recorded totals are not read in time, as the
    live state alone would count only what they rose since now, or when a
    meter's unit cannot convert to the field's.
    """
    meters = MeterHistory(hass, meter_ids)
    try:
        async with asyncio.timeout(WINDOW_PREVIEW_TIMEOUT):
            await meters.async_load()
    except TimeoutError:
        return None
    if not meters.recorded:
        return None
    opened = open_window_start(events, datetime.fromtimestamp(times[0], tz=UTC))
    read = AnnotatedStateMachine(calendars, meters.attributes(dict.fromkeys(meter_ids, opened)))
    try:
        return resolve_meter([*meter_ids, *calendar_ids], output_type, read, times)
    except InputError:
        return None


def _midnights(times: Sequence[float]) -> list[float]:
    """Return the local midnights after the horizon starts and before it ends."""
    day = dt_util.start_of_local_day(dt_util.as_local(dt_util.utc_from_timestamp(times[0])))
    midnights: list[float] = []
    while True:
        day = dt_util.start_of_local_day(dt_util.as_local(day + timedelta(hours=25)))
        if day.timestamp() >= times[-1]:
            return midnights
        midnights.append(day.timestamp())


__all__ = ["BUFFER_PREVIEW", "INPUT_PREVIEW", "WINDOW_PREVIEW", "async_register_websocket_commands"]
