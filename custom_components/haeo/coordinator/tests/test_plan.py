"""Tests for reporting what each plan does and why."""

import asyncio
from collections.abc import Callable
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from functools import partial
import logging
import threading
from unittest.mock import MagicMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.logbook.const import LOGBOOK_ENTRY_ENTITY_ID, LOGBOOK_ENTRY_MESSAGE, LOGBOOK_ENTRY_NAME
from homeassistant.const import ATTR_DEVICE_ID, ATTR_ENTITY_ID
from homeassistant.core import Event, HomeAssistant
import numpy as np
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.haeo.const import DOMAIN, EVENT_PLAN_CHANGED, EVENT_PLAN_REASONS
from custom_components.haeo.coordinator import HaeoDataUpdateCoordinator
from custom_components.haeo.coordinator.tests.helpers import network_double
from custom_components.haeo.core.explain import (
    BufferLimit,
    Difference,
    Flow,
    Limit,
    PlanExplanation,
    PlanInputs,
    PlanItem,
    PolicyLimit,
    PriceRange,
    Reason,
)
from custom_components.haeo.entities.device import get_or_create_network_device
from custom_components.haeo.logbook import async_describe_events
from custom_components.haeo.util import network_subentry

_START = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
_END = datetime(2026, 1, 1, 12, 30, tzinfo=UTC)


def _plan(*flows: Flow, reasons: tuple[Reason, ...] = (), start: datetime = _START) -> PlanExplanation:
    return PlanExplanation(start=start, end=_END, unit="$", items=(PlanItem("Grid", flows),), reasons=reasons)


def _solving_coordinator(hass: HomeAssistant, entry: MockConfigEntry) -> HaeoDataUpdateCoordinator:
    """Return a coordinator whose optimizations succeed at once."""
    coordinator = HaeoDataUpdateCoordinator(hass, entry)
    network = network_double()
    network.elements = {}
    network.relaxations = ()
    network.optimize.return_value = 1.5
    coordinator._network = network
    return coordinator


def _wait_for(finish: threading.Event) -> None:
    """Look for a policy rule until told to finish, and find none."""
    assert finish.wait(3)


async def _report(coordinator: HaeoDataUpdateCoordinator, explanation: PlanExplanation) -> None:
    with patch("custom_components.haeo.coordinator.coordinator.explain", return_value=explanation):
        await coordinator._explain_plan(MagicMock(), {}, {}, (0.0, 1800.0), "$", None)


@pytest.mark.usefixtures("mock_runtime_data")
async def test_plan_report_is_kept_when_the_decision_changes(
    hass: HomeAssistant, mock_hub_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """A plan whose outputs flow as the last one's did is not reported again, and a report is taken once."""
    freezer.move_to(_START)
    await hass.config.async_set_time_zone("UTC")
    coordinator = HaeoDataUpdateCoordinator(hass, mock_hub_entry)

    await _report(coordinator, _plan(Flow("grid_power_import", 1.0)))
    first = coordinator.take_plan_report()
    await _report(coordinator, _plan(Flow("grid_power_import", 2.0)))
    same = coordinator.take_plan_report()
    limit = Limit("Grid", "grid_power_max_import_price", "grid_power_import", 2.0, "kW")
    await _report(coordinator, _plan(Flow("grid_power_import", 2.0), reasons=(limit,)))
    limited = coordinator.take_plan_report()
    await _report(coordinator, _plan(Flow("grid_power_export", 2.0), reasons=(limit,)))
    changed = coordinator.take_plan_report()

    assert first is not None
    assert first.data["message"] == "Plan [12:00 PM-12:30 PM] Grid: importing 1.0 kW"
    assert first.reasons is None
    assert same is None
    assert limited is None
    assert changed is not None
    assert changed.data["message"] == "Revision [12:00 PM-12:30 PM] Grid: exporting 2.0 kW"
    assert changed.reasons is not None
    assert changed.reasons["message"] == "Reason [12:00 PM-12:30 PM] Grid: limit 2.0 kW"
    assert changed.reasons["reasons"] == [asdict(limit)]
    assert coordinator.take_plan_report() is None
    assert first.data["items"] == (
        {
            "element": "Grid",
            "flows": ({"output": "grid_power_import", "power": 1.0, "highest": None},),
            "charge_level": None,
            "previous": None,
            "next_discharge": None,
            "away": False,
            "previous_away": False,
            "next_away": None,
        },
    )


@pytest.mark.usefixtures("mock_runtime_data")
async def test_buffers_and_rules_are_looked_for_only_in_a_plan_that_is_shown(
    hass: HomeAssistant, mock_hub_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """A reported plan names the buffer and the rule that decide it, and one that is not shown costs no extra solves."""
    freezer.move_to(_START)
    await hass.config.async_set_time_zone("UTC")
    coordinator = HaeoDataUpdateCoordinator(hass, mock_hub_entry)
    reserve = BufferLimit("Backup", ("Battery",), 41.0, 3.6, 0.0)
    rule = PolicyLimit("Wear", ("Battery",), ("battery_power_discharge",), -2.4, PriceRange(0.02, 0.02))
    coordinator_module = "custom_components.haeo.coordinator.coordinator"

    with (
        patch(f"{coordinator_module}.buffer_limits", return_value=(lambda: reserve,)) as limits,
        patch(f"{coordinator_module}.policy_limit", return_value=lambda: rule) as rules,
    ):
        await _report(coordinator, _plan(Flow("grid_power_import", 1.0)))
        await _report(coordinator, _plan(Flow("grid_power_import", 2.0)))
    report = coordinator.take_plan_report()

    assert limits.call_count == 1
    assert rules.call_count == 1
    assert report is not None
    assert report.reasons is not None
    assert report.reasons["message"] == (
        "Reason [12:00 PM-12:30 PM] Backup: charging 3.6 kWh more, limit 41%"
        " | Wear: discharging 2.4 kWh less, price 0.020 $/kWh"
    )


@pytest.mark.usefixtures("mock_runtime_data")
async def test_plan_changed_before_the_end_of_its_range_is_a_revision(
    hass: HomeAssistant,
    mock_hub_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    haeo_caplog: pytest.LogCaptureFixture,
) -> None:
    """A plan deciding differently before the last reported range ends is a revision; one at its end is a plan."""
    freezer.move_to(_START)
    await hass.config.async_set_time_zone("UTC")
    coordinator = HaeoDataUpdateCoordinator(hass, mock_hub_entry)
    planned = PlanInputs(_START, _END, (0.0, 1800.0), {}, {"Battery": np.array([80.0, 80.0])})

    with haeo_caplog.at_level(logging.DEBUG, logger="custom_components.haeo.plan"):
        await _report(coordinator, _plan(Flow("grid_power_import", 1.0)))
        first = coordinator.take_plan_report()
        coordinator._plan_inputs = planned
        early_inputs = replace(
            planned, start=_START + timedelta(minutes=10), levels={"Battery": np.array([78.0, 75.0])}
        )
        with patch("custom_components.haeo.coordinator.coordinator.plan_inputs", return_value=early_inputs):
            await _report(coordinator, _plan(Flow("grid_power_export", 1.0), start=early_inputs.start))
        early = coordinator.take_plan_report()
        await _report(coordinator, _plan(Flow("grid_power_import", 1.0), start=_END))
        on_time = coordinator.take_plan_report()

    assert first is not None
    assert first.data["revises"] is None
    assert early is not None
    assert early.data["message"] == ("Revision [12:10 PM-12:30 PM] Grid: exporting 1.0 kW | Battery: 78%, planned 80%")
    assert early.data["revises"] == (asdict(Difference("Battery", None, 78, 80, "%")),)
    assert on_time is not None
    assert on_time.data["revises"] is None
    logged = [record.getMessage() for record in haeo_caplog.records if record.name == "custom_components.haeo.plan"]
    # The log keeps one format, whatever the owner's settings are
    assert logged[:2] == [
        "Plan [12:00-12:30] Grid: importing 1.0 kW",
        "Revision [12:10-12:30] Grid: exporting 1.0 kW | Battery: 78%, planned 80%",
    ]


@pytest.mark.usefixtures("mock_runtime_data")
async def test_decision_that_has_ended_is_not_reported(
    hass: HomeAssistant, mock_hub_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """A plan whose decision ended before it was made waits for the next plan, which reports the same decision."""
    coordinator = HaeoDataUpdateCoordinator(hass, mock_hub_entry)
    explanation = _plan(Flow("grid_power_import", 1.0))

    freezer.move_to(_END)
    await _report(coordinator, explanation)
    ended = coordinator.take_plan_report()
    await _report(coordinator, replace(explanation, end=_END + timedelta(minutes=30)))
    current = coordinator.take_plan_report()

    assert ended is None
    assert current is not None


@pytest.mark.usefixtures("mock_runtime_data")
async def test_plan_is_logged_only_with_debug_enabled(
    hass: HomeAssistant, mock_hub_entry: MockConfigEntry, haeo_caplog: pytest.LogCaptureFixture
) -> None:
    """The plan logger writes each plan in English when its debug level is on."""
    await hass.config.async_set_time_zone("UTC")
    coordinator = HaeoDataUpdateCoordinator(hass, mock_hub_entry)

    with haeo_caplog.at_level(logging.INFO, logger="custom_components.haeo.plan"):
        await _report(coordinator, _plan(Flow("grid_power_import", 1.0)))
    with haeo_caplog.at_level(logging.DEBUG, logger="custom_components.haeo.plan"):
        await _report(coordinator, _plan(Flow("grid_power_import", 2.0)))

    assert [record.getMessage() for record in haeo_caplog.records if record.name == "custom_components.haeo.plan"] == [
        "Plan [12:00-12:30] Grid: importing 2.0 kW"
    ]


@pytest.mark.parametrize("event_type", [EVENT_PLAN_CHANGED, EVENT_PLAN_REASONS])
async def test_logbook_describes_plan_events_on_their_device(
    hass: HomeAssistant, mock_hub_entry: MockConfigEntry, event_type: str
) -> None:
    """The logbook shows a plan's message, or its reasons', on the status sensor of its network."""
    describers: dict[tuple[str, str], Callable[[Event], dict[str, str]]] = {}
    async_describe_events(
        hass, lambda domain, event_type, describe: describers.update({(domain, event_type): describe})
    )
    device = get_or_create_network_device(hass, mock_hub_entry, network_subentry(mock_hub_entry))

    entry = describers[DOMAIN, event_type](
        Event(
            event_type,
            {
                ATTR_ENTITY_ID: "sensor.optimizer_optimization_status",
                ATTR_DEVICE_ID: device.id,
                "message": "Plan [12:00-12:30] Grid: idle",
            },
        )
    )

    assert entry == {
        LOGBOOK_ENTRY_NAME: device.name,
        LOGBOOK_ENTRY_MESSAGE: "Plan [12:00-12:30] Grid: idle",
        LOGBOOK_ENTRY_ENTITY_ID: "sensor.optimizer_optimization_status",
    }


@pytest.mark.usefixtures("mock_runtime_data")
async def test_plan_that_cannot_be_explained_keeps_its_outputs(
    hass: HomeAssistant,
    mock_hub_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    haeo_caplog: pytest.LogCaptureFixture,
) -> None:
    """A failure to explain a plan is logged, and the plan still gives its outputs and is reported by the next one."""
    freezer.move_to(_START)
    coordinator = _solving_coordinator(hass, mock_hub_entry)
    explanation = _plan(Flow("grid_power_import", 1.0))
    coordinator_module = "custom_components.haeo.coordinator.coordinator"

    with (
        patch(f"{coordinator_module}.explain", return_value=explanation),
        patch(f"{coordinator_module}.render_plan", side_effect=KeyError("explain_plan")),
    ):
        await coordinator.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
    unexplained = coordinator.take_plan_report()
    await _report(coordinator, explanation)

    assert coordinator.last_update_success
    assert coordinator.data.outputs
    assert unexplained is None
    assert "Could not explain the plan" in haeo_caplog.text
    assert coordinator.take_plan_report() is not None


@pytest.mark.usefixtures("mock_runtime_data")
async def test_plan_reaches_its_outputs_before_it_is_explained(
    hass: HomeAssistant, mock_hub_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """The optimization ends with its outputs published while the plan is still being explained."""
    freezer.move_to(_START)
    coordinator = _solving_coordinator(hass, mock_hub_entry)
    finish = threading.Event()
    published = MagicMock()
    explained = asyncio.Event()
    coordinator.async_add_listener(published)
    remove_listener = coordinator.async_add_plan_listener(explained.set)
    coordinator_module = "custom_components.haeo.coordinator.coordinator"

    with (
        patch(f"{coordinator_module}.explain", return_value=_plan(Flow("grid_power_import", 1.0))),
        patch(f"{coordinator_module}.policy_limit", return_value=partial(_wait_for, finish)),
    ):
        try:
            await coordinator.async_run_optimization()
            unexplained = coordinator.take_plan_report()
            published.assert_called_once_with()
            assert not coordinator._optimization_lock.locked()
        finally:
            finish.set()
        await explained.wait()

    assert unexplained is None
    assert coordinator.take_plan_report() is not None
    remove_listener()
    assert coordinator._plan_listeners == []


@pytest.mark.usefixtures("mock_runtime_data")
async def test_plan_replaced_while_it_is_explained_is_not_reported(
    hass: HomeAssistant, mock_hub_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """A newer plan drops the explanation of the one before it, and is compared with the last one reported."""
    freezer.move_to(_START)
    await hass.config.async_set_time_zone("UTC")
    coordinator = _solving_coordinator(hass, mock_hub_entry)
    finish = threading.Event()
    reported: list[object] = []

    def take_report() -> None:
        report = coordinator.take_plan_report()
        assert report is not None
        reported.append(report.data["message"])

    coordinator.async_add_plan_listener(take_report)
    plans = [_plan(Flow("grid_power_import", 1.0)), _plan(Flow("grid_power_export", 2.0))]
    coordinator_module = "custom_components.haeo.coordinator.coordinator"

    with (
        patch(f"{coordinator_module}.explain", side_effect=plans),
        patch(f"{coordinator_module}.policy_limit", return_value=partial(_wait_for, finish)),
    ):
        try:
            await coordinator.async_refresh()
            await coordinator.async_refresh()
        finally:
            finish.set()
        await hass.async_block_till_done(wait_background_tasks=True)

    assert reported == ["Plan [12:00 PM-12:30 PM] Grid: exporting 2.0 kW"]
