"""Tests for what differs from a plan that a later plan revises."""

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from custom_components.haeo.core.explain import (
    Difference,
    ElementGroup,
    PlanExplanation,
    PlanInputs,
    TimeSpan,
    plan_inputs,
    revision,
)
from custom_components.haeo.core.model import OutputData, OutputType
from custom_components.haeo.core.schema import as_connection_target
from custom_components.haeo.core.schema.elements import ElementConfigData, ElementType
from custom_components.haeo.core.schema.elements.battery import BatteryConfigData
from custom_components.haeo.core.schema.elements.grid import GridConfigData
from custom_components.haeo.core.schema.elements.load import LoadConfigData
from custom_components.haeo.core.schema.elements.solar import SolarConfigData

_START = datetime(2026, 1, 1, 18, 0, tzinfo=UTC)
_HOUR = 3600.0


def _times(start_hour: float, hours: Sequence[float]) -> tuple[float, ...]:
    """Return boundaries from an hour after the start, each period the given number of hours long."""
    boundaries = [_START.timestamp() + start_hour * _HOUR]
    for length in hours:
        boundaries.append(boundaries[-1] + length * _HOUR)
    return tuple(boundaries)


def _load(forecast: Sequence[float], *, shedding: bool = False) -> LoadConfigData:
    return LoadConfigData(
        element_type=ElementType.LOAD,
        name="Load",
        connection=as_connection_target("Switchboard"),
        forecast={"forecast": np.array(forecast)},
        curtailment={"curtailment": shedding},
    )


def _solar(name: str, forecast: Sequence[float]) -> SolarConfigData:
    return SolarConfigData(
        element_type=ElementType.SOLAR,
        name=name,
        connection=as_connection_target("Inverter"),
        forecast={"forecast": np.array(forecast)},
        curtailment={"curtailment": True},
    )


def _grid(import_price: Sequence[float]) -> GridConfigData:
    return GridConfigData(
        element_type=ElementType.GRID,
        name="Grid",
        connection=as_connection_target("Switchboard"),
        pricing={"price_source_target": np.array(import_price), "price_target_source": 0.05},
        power_limits={},
    )


def _battery(initial: float, min_charge: Sequence[float]) -> BatteryConfigData:
    return BatteryConfigData(
        element_type=ElementType.BATTERY,
        name="Battery",
        connection=as_connection_target("Inverter"),
        storage={"capacity": np.full(len(min_charge), 10.0), "initial_charge_percentage": initial},
        limits={"min_charge_percentage": np.array(min_charge)},
        power_limits={},
        pricing={},
        efficiency={},
        advanced={"charge_limit_cost": np.zeros(len(min_charge) - 1)},
    )


def _inputs(
    times: tuple[float, ...],
    configs: Sequence[ElementConfigData],
    *,
    end_hour: float = 3.0,
    levels: Sequence[float] | None = None,
    groups: tuple[ElementGroup, ...] = (),
) -> PlanInputs:
    """Return what a plan starting at the first boundary was made with, its range ending at an hour."""
    outputs: Mapping[str, Mapping[str, Mapping[str, OutputData]]] = (
        {}
        if levels is None
        else {
            "Battery": {
                "battery": {
                    "battery_state_of_charge": OutputData(
                        type=OutputType.STATE_OF_CHARGE, unit="%", values=tuple(levels)
                    )
                }
            }
        }
    )
    explanation = PlanExplanation(
        start=datetime.fromtimestamp(times[0], tz=UTC),
        end=_START + timedelta(hours=end_hour),
        unit="€",
        items=(),
        reasons=(),
        groups=groups,
    )
    return plan_inputs(explanation, outputs, {config["name"]: config for config in configs}, times)


def _revised(planned: PlanInputs, current: PlanInputs) -> tuple[Difference, ...]:
    revised = revision(planned, current)
    assert revised is not None
    return revised


_HOURLY = _times(0, (1, 1, 1, 1))
_LATER = _times(1, (1, 1, 1))
_LAST_HOUR = TimeSpan(_START + timedelta(hours=3), _START + timedelta(hours=4))


@pytest.mark.parametrize(
    ("planned", "current", "expected"),
    [
        pytest.param(
            [_load((0.4, 0.4, 0.4, 0.4))],
            [_load((0.9, 0.4, 0.4))],
            (Difference("Load", None, 0.9, 0.4, "kW"),),
            id="forecast_now_under_the_element_name",
        ),
        pytest.param(
            [_load((0.4, 0.42, 0.4, 0.4))],
            [_load((0.44, 0.4, 0.4))],
            (),
            id="a_difference_the_text_would_not_show",
        ),
        pytest.param(
            [_grid((0.3, 0.3, 0.3, 0.3))],
            [_grid((0.3, 0.3, 0.5))],
            (Difference("Grid", "grid_price_source_target", 0.5, 0.3, "€/kWh", _LAST_HOUR),),
            id="later_only_with_its_time",
        ),
        pytest.param(
            [_load((0.4, 0.4, 0.4, 0.4)), _grid((0.3, 0.3, 0.3, 0.3))],
            [_load((0.9, 0.4, 0.4)), _grid((0.3, 0.3, 0.5))],
            (Difference("Load", None, 0.9, 0.4, "kW"),),
            id="now_hides_later",
        ),
        pytest.param(
            [_grid((0.3, 0.3, 0.3, 0.3))],
            [_grid((0.3, 0.32, 0.7))],
            (Difference("Grid", "grid_price_source_target", 0.7, 0.3, "€/kWh", _LAST_HOUR),),
            id="later_where_it_differs_most",
        ),
        pytest.param(
            [_load((0.4, 0.4, 0.4, 0.4))],
            [_load((0.4, 0.4, 0.4), shedding=True)],
            (Difference("Load", "load_curtailment", value=True, planned=False, unit=None),),
            id="a_switch",
        ),
        pytest.param(
            [_battery(0.8, (0.2, 0.2, 0.2, 0.2, 0.2))],
            [_battery(0.5, (0.3, 0.2, 0.2, 0.2))],
            (Difference("Battery", "battery_min_charge_percentage", 30.0, 20.0, "%"),),
            id="a_boundary_input_in_percent_and_no_start_amount",
        ),
    ],
)
def test_revision_names_what_differs(
    planned: Sequence[ElementConfigData], current: Sequence[ElementConfigData], expected: tuple[Difference, ...]
) -> None:
    """Inputs compare now, and later only when nothing differs now, as the text shows them."""
    assert _revised(_inputs(_HOURLY, planned), _inputs(_LATER, current)) == expected


def test_charge_level_compares_with_the_level_planned_for_now() -> None:
    """The charge level now compares with the level the plan had at that time."""
    planned = _inputs(_HOURLY, [], levels=(0.84, 0.82, 0.80, 0.78, 0.76))
    current = _inputs(_times(1.5, (1, 1)), [], levels=(0.78, 0.76, 0.74))

    assert _revised(planned, current) == (Difference("Battery", None, 78.0, 81.0, "%"),)


def test_periods_of_other_lengths_compare_over_the_time_both_cover() -> None:
    """Half-hour periods averaging what an hourly period held differ in nothing."""
    planned = _inputs(_HOURLY, [_grid((0.3, 0.4, 0.5, 0.6))])
    current = _inputs(_times(1, (0.5, 0.5, 0.5, 0.5, 1)), [_grid((0.4, 0.4, 0.5, 0.5, 0.6))])

    assert _revised(planned, current) == ()


def test_now_compares_with_the_planned_mean_over_the_current_period() -> None:
    """A shorter first period compares with what the plan held over that time."""
    planned = _inputs(_HOURLY, [_load((0.4, 0.6, 0.6, 0.6))])
    current = _inputs(_times(0.5, (1, 1)), [_load((0.5, 0.6))])

    assert _revised(planned, current) == ()


def test_grouped_forecasts_compare_added_together() -> None:
    """Elements shown as one in the plan compare as one, under the group's name."""
    group = (ElementGroup("South, West", ElementType.SOLAR, ("South", "West")),)
    planned = _inputs(_HOURLY, [_solar("South", (1, 1, 1, 1)), _solar("West", (1, 1, 1, 1))], groups=group)
    current = _inputs(_LATER, [_solar("South", (2, 1, 1)), _solar("West", (0.5, 1, 1))], groups=group)

    assert _revised(planned, current) == (Difference("South, West", None, 2.5, 2.0, "kW"),)


def test_later_boundary_input_differs_at_a_moment() -> None:
    """An input given at period boundaries differs at one of them, not over a stretch."""
    planned = _inputs(_HOURLY, [_battery(0.5, (0.2, 0.2, 0.2, 0.2, 0.2))])
    current = _inputs(_LATER, [_battery(0.5, (0.2, 0.2, 0.3, 0.2))])
    moment = _START + timedelta(hours=3)

    assert _revised(planned, current) == (
        Difference("Battery", "battery_min_charge_percentage", 30.0, 20.0, "%", TimeSpan(moment, moment)),
    )


def test_revision_is_empty_when_nothing_differs() -> None:
    """A plan revised with the same inputs is still a revision, one without differences."""
    configs = [_load((0.4, 0.4, 0.4, 0.4))]

    assert revision(_inputs(_HOURLY, configs), _inputs(_LATER, [_load((0.4, 0.4, 0.4))])) == ()


def test_no_revision_at_or_after_the_end_of_the_range() -> None:
    """A plan that starts where the revised range ends follows it, so it revises nothing."""
    planned = _inputs(_HOURLY, [_load((0.4, 0.4, 0.4, 0.4))], end_hour=1.0)

    assert revision(planned, _inputs(_LATER, [_load((0.9, 0.4, 0.4))])) is None
