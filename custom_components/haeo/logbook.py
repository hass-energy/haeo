"""Describe HAEO events for the logbook."""

from collections.abc import Callable

from homeassistant.components.logbook.const import LOGBOOK_ENTRY_ENTITY_ID, LOGBOOK_ENTRY_MESSAGE, LOGBOOK_ENTRY_NAME
from homeassistant.const import ATTR_DEVICE_ID, ATTR_ENTITY_ID
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN, EVENT_PLAN_CHANGED, EVENT_PLAN_REASONS


@callback
def async_describe_events(
    hass: HomeAssistant,
    async_describe_event: Callable[[str, str, Callable[[Event], dict[str, str]]], None],
) -> None:
    """Describe a changed plan and its reasons on the status sensor of the network it was planned for."""
    device_registry = dr.async_get(hass)

    @callback
    def async_describe_plan(event: Event) -> dict[str, str]:
        """Describe a plan with the text rendered when it was planned."""
        device = device_registry.async_get(event.data[ATTR_DEVICE_ID])
        name = (device.name_by_user or device.name) if device is not None else None
        return {
            LOGBOOK_ENTRY_NAME: name or DOMAIN,
            LOGBOOK_ENTRY_MESSAGE: event.data["message"],
            LOGBOOK_ENTRY_ENTITY_ID: event.data[ATTR_ENTITY_ID],
        }

    async_describe_event(DOMAIN, EVENT_PLAN_REASONS, async_describe_plan)
    async_describe_event(DOMAIN, EVENT_PLAN_CHANGED, async_describe_plan)
