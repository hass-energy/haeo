"""Sensor reporting whether the latest optimization succeeded."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import ATTR_DEVICE_ID, ATTR_ENTITY_ID
from homeassistant.core import Context, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from custom_components.haeo.const import (
    ELEMENT_TYPE_NETWORK,
    EVENT_PLAN_CHANGED,
    EVENT_PLAN_REASONS,
    OUTPUT_NAME_OPTIMIZATION_STATUS,
)
from custom_components.haeo.coordinator import STATUS_OPTIONS, HaeoDataUpdateCoordinator
from custom_components.haeo.core.model import OutputType
from custom_components.haeo.entities.haeo_sensor import output_attributes
from custom_components.haeo.entities.plot_metadata import SOURCE_ROLE_KEY, SOURCE_ROLE_OUTPUT


class HaeoStatusSensor(CoordinatorEntity[HaeoDataUpdateCoordinator], SensorEntity):
    """Sensor showing whether the latest optimization is pending, succeeded, or failed.

    It exists from setup and stays available when an optimization fails, so a
    failure is reported instead of every output simply becoming unavailable.
    It also carries the network topology for the frontend card, and reports
    each plan that decides differently and why, so the logbook shows them on
    this sensor.
    """

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = OUTPUT_NAME_OPTIMIZATION_STATUS
    _attr_device_class = SensorDeviceClass.ENUM
    # The topology only serves the frontend card, so it is not recorded
    _unrecorded_attributes = frozenset({"topology"})

    def __init__(
        self,
        coordinator: HaeoDataUpdateCoordinator,
        device_entry: DeviceEntry,
        network_subentry: ConfigSubentry,
        unique_id: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.device_entry = device_entry
        self._device_id = device_entry.id
        self._network_title = network_subentry.title
        self._attr_unique_id = unique_id
        self._attr_options = list(STATUS_OPTIONS)

    @property
    def available(self) -> bool:  # pyright: ignore[reportIncompatibleVariableOverride]  # Entity declares available as a cached_property
        """Return True, because the sensor reports failed optimizations rather than hiding them."""
        return True

    @callback
    def _handle_coordinator_update(self) -> None:
        """Show the coordinator's optimization status."""
        attributes = output_attributes(
            self._network_title, ELEMENT_TYPE_NETWORK, OUTPUT_NAME_OPTIMIZATION_STATUS, OutputType.STATUS
        )
        attributes["topology"] = self.coordinator.topology
        if self.coordinator.data:
            # UTC keeps last_run stable across CI machines and HA time zones (snapshot tests)
            attributes["last_run"] = dt_util.as_utc(self.coordinator.data.completed_at).isoformat()
        if (error := self.coordinator.optimization_error) is not None:
            attributes["error"] = error
        self._attr_native_value = self.coordinator.optimization_status
        self._attr_extra_state_attributes = attributes
        super()._handle_coordinator_update()

    @callback
    def _report_plan(self) -> None:
        """Fire the events of a plan that decided differently, for the logbook to show on this sensor."""
        if (report := self.coordinator.take_plan_report()) is not None:
            context = report.context or self._input_change_context()
            target = {ATTR_ENTITY_ID: self.entity_id, ATTR_DEVICE_ID: self._device_id}
            # The logbook sorts by firing time, so newest first it shows the plan above its reasons
            if report.reasons is not None:
                self.hass.bus.async_fire(EVENT_PLAN_REASONS, {**target, **report.reasons}, context=context)
            self.hass.bus.async_fire(EVENT_PLAN_CHANGED, {**target, **report.data}, context=context)

    def _input_change_context(self) -> Context | None:
        """Return the context of the latest change to an entity the optimization reads.

        Those are the entities HAEO's inputs read and HAEO's own entities that
        are not outputs, such as its inputs and its horizon. The logbook shows
        the change as the cause of the plan.
        """
        own = (
            entry.entity_id
            for entry in er.async_entries_for_config_entry(
                er.async_get(self.hass), self.coordinator.config_entry.entry_id
            )
        )
        states = [
            state
            for entity_id in {*self.coordinator.input_source_entity_ids, *own}
            if (state := self.hass.states.get(entity_id)) is not None
            and state.attributes.get(SOURCE_ROLE_KEY) != SOURCE_ROLE_OUTPUT
        ]
        newest = max(states, key=lambda state: state.last_updated_timestamp, default=None)
        return newest.context if newest is not None else None

    async def async_added_to_hass(self) -> None:
        """Show the current status, and report a plan explained already, as soon as the sensor is added."""
        await super().async_added_to_hass()
        self._handle_coordinator_update()
        self.async_on_remove(self.coordinator.async_add_plan_listener(self._report_plan))
        self._report_plan()


__all__ = ["HaeoStatusSensor"]
