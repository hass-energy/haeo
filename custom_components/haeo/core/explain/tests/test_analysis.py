"""Tests for reading what the plan decides, the limits it reaches, and the energy that can be produced."""

from datetime import UTC, datetime, timedelta
from typing import Literal

import numpy as np
import pytest

from custom_components.haeo.core.explain import (
    ElementGroup,
    EnergyFlow,
    ExpectedEnergy,
    Flow,
    LaterFlow,
    LaterPower,
    LaterValue,
    Limit,
    PlanExplanation,
    PlanItem,
    PriceRange,
    Shortfall,
    StoredEnergy,
    TimeSpan,
    Unused,
    explain,
)
from custom_components.haeo.core.explain.analysis import (
    _combined,
    _decision_end,
    _element_forecasts,
    _groups,
    _limits,
    _next_discharge,
    _plan,
    _shortfalls,
    _unused,
)
from custom_components.haeo.core.model import ModelElementConfig, OutputData, OutputType
from custom_components.haeo.core.model.elements.connection import Connection
from custom_components.haeo.core.model.network import Network
from custom_components.haeo.core.schema import as_connection_target
from custom_components.haeo.core.schema.elements import ElementConfigData, ElementType
from custom_components.haeo.core.schema.elements.grid import GridConfigData
from custom_components.haeo.core.schema.elements.solar import SolarConfigData


def _at(hours: float) -> datetime:
    return datetime(2026, 1, 1, tzinfo=UTC) + timedelta(hours=hours)


type _Outputs = dict[str, dict[str, dict[str, OutputData]]]


def _battery(soc_min: tuple[float, ...], soc: tuple[float, ...], charge: tuple[float, ...] | None = None) -> _Outputs:
    device: dict[str, OutputData] = {
        "battery_soc_min": OutputData(
            type=OutputType.LIMIT_SHADOW_PRICE, unit="$/kWh", values=soc_min, limits="battery_state_of_charge"
        ),
        "battery_state_of_charge": OutputData(type=OutputType.STATE_OF_CHARGE, unit="%", values=soc),
    }
    if charge is not None:
        device["battery_power_charge"] = OutputData(type=OutputType.POWER, unit="kW", values=charge, direction="-")
    return {"Battery": {"battery": device}}


MIN_CHARGE = Limit("Battery", "battery_soc_min", "battery_state_of_charge", 20.0, "%")


@pytest.mark.parametrize(
    ("soc_min", "period", "expected"),
    [
        pytest.param((0.0, 0.0, 0.0), 0, [], id="never_reached"),
        pytest.param((0.01, 0.0, 0.0), 0, [MIN_CHARGE], id="reached_in_the_period"),
        pytest.param((0.0, 0.0, 0.01), 0, [], id="reached_only_in_a_later_period"),
    ],
)
def test_limits_reached_where_the_shadow_price_is_not_zero(
    soc_min: tuple[float, ...], period: int, expected: list[Limit]
) -> None:
    """A limit is reached in a period only where its shadow price is not zero, with the value at the period's end."""
    found = list(_limits(_battery(soc_min, (0.3, 0.2, 0.2, 0.2)), period, {}))

    assert found == expected


def _grid(imports: tuple[float, ...]) -> _Outputs:
    return {
        "Grid": {
            "grid": {
                "grid_power_import": OutputData(type=OutputType.POWER, unit="kW", values=imports, direction="+"),
            }
        }
    }


@pytest.mark.parametrize(
    ("imports", "period", "expected"),
    [
        pytest.param((1.0, 2.0, 0.0, 1.0), 0, 2, id="until_it_stops"),
        pytest.param((0.0, 0.0, 1.0, 1.0), 0, 2, id="until_it_starts"),
        pytest.param((1.0, 1.0, 1.0, 1.0), 0, 4, id="to_the_end_of_the_horizon"),
        pytest.param((1.0, 0.0, 0.0, 1.0), 1, 3, id="from_a_later_period"),
    ],
)
def test_decision_lasts_until_the_plan_decides_differently(
    imports: tuple[float, ...], period: int, expected: int
) -> None:
    """The decision ends where an output starts or stops flowing, not where its power changes."""
    assert _decision_end(_grid(imports), period, len(imports)) == expected


def test_decision_follows_what_flows_not_the_limits_reached() -> None:
    """A limit reached in some periods and not others does not end the decision; a change in what flows does."""
    outputs = _battery((0.0, 0.01, 0.0, 0.0), (0.2, 0.2, 0.2, 0.2, 0.3), charge=(0.0, 0.0, 0.0, 1.0))

    assert _decision_end(outputs, 0, 4) == 3


def _producer(power: tuple[float, ...], direction: Literal["+", "-"] = "+") -> dict[str, dict[str, OutputData]]:
    return {
        "solar": {
            "solar_power": OutputData(type=OutputType.POWER, unit="kW", values=power, direction=direction),
            "solar_forecast_limit": OutputData(type=OutputType.LIMIT_SHADOW_PRICE, unit="$/kWh", values=(0.0,) * 2),
        }
    }


def _solar_config(name: str, forecast: tuple[float, ...]) -> SolarConfigData:
    return SolarConfigData(
        element_type=ElementType.SOLAR,
        name=name,
        connection=as_connection_target("Inverter"),
        forecast={"forecast": np.array(forecast)},
        curtailment={"curtailment": False},
    )


def test_producers_of_one_type_that_follow_a_forecast_are_one_group() -> None:
    """Two solar arrays form a group; one alone, or one that also consumes, does not."""
    south, west = _solar_config("South", (1.0, 0.0)), _solar_config("West", (0.5, 0.0))
    outputs = {"South": _producer((1.0, 0.0)), "West": _producer((0.5, 0.0)), **_grid((1.0, 1.0))}

    assert _groups(outputs, {"South": south, "West": west}) == (
        ElementGroup("South, West", "solar", ("South", "West")),
    )
    assert _groups(outputs, {"South": south}) == ()
    assert _groups({**outputs, "West": _producer((0.5, 0.0), "-")}, {"South": south, "West": west}) == ()


def test_group_power_and_forecasts_are_added_together() -> None:
    """A group shows as one element whose power and forecast are its elements' added together."""
    outputs = {"South": _producer((1.0, 0.0)), "West": _producer((0.5, 0.2)), **_grid((1.0, 1.0))}
    groups = (ElementGroup("South, West", "solar", ("South", "West")),)
    named = {"South": "South, West", "West": "South, West"}

    combined = _combined(outputs, groups)
    forecasts = _element_forecasts(
        {"South": _solar_config("South", (2.0, 0.0)), "West": _solar_config("West", (1.0, 0.5))}, named
    )

    assert list(combined) == ["South, West", "Grid"]
    assert combined["South, West"]["solar"]["solar_power"].values == (1.5, 0.2)
    assert list(combined["South, West"]["solar"]) == ["solar_power"]
    assert forecasts["South, West"]["+"].tolist() == [3.0, 0.5]
    unused = list(_unused(combined, forecasts, _HOURLY, 0, 2))
    assert unused == [Unused("South, West", unused[0].energy)]
    assert unused[0].energy == pytest.approx(1.8)


_HOURLY = tuple(_at(hour).timestamp() for hour in range(3))


def test_load_below_its_forecast_and_a_missed_target_are_shortfalls() -> None:
    """A load served less than its forecast falls short over the range, a target by what is missing at its end."""
    outputs: _Outputs = {
        "Load": {
            "load": {"load_power": OutputData(type=OutputType.POWER, unit="kW", values=(1.0, 0.5), direction="-")}
        },
        "Car": {
            "car": {"shortfall": OutputData(type=OutputType.SHORTFALL, unit="kWh", values=(0.0, 0.0, 2.0))},
        },
    }

    assert list(_shortfalls(outputs, {"Load": {"-": np.array([1.0, 1.0])}}, _HOURLY, 0, 2)) == [
        Shortfall("Load", 0.5),
        Shortfall("Car", 2.0),
    ]
    assert list(_shortfalls(outputs, {"Load": {"-": np.array([1.0, 1.0])}}, _HOURLY, 0, 1)) == []


@pytest.mark.parametrize(
    ("power", "expected"),
    [
        pytest.param((1.0, 1.0), None, id="now"),
        pytest.param((0.0, 0.0), None, id="never"),
        pytest.param((0.0, 1.0), LaterFlow("power", TimeSpan(_at(1), None)), id="until_the_plan_ends"),
    ],
)
def test_next_discharge(power: tuple[float, ...], expected: LaterFlow | None) -> None:
    """The next discharge is one that starts later, without an end where it lasts as long as the plan."""
    outputs = [("power", OutputData(type=OutputType.POWER, unit="kW", values=power, direction="+"))]

    assert _next_discharge(outputs, _HOURLY, 0) == expected


_FOUR_HOURS = tuple(_at(hour).timestamp() for hour in range(5))


def _car(charge: tuple[float, ...], max_charge: tuple[float, ...] = (0.0,) * 4) -> _Outputs:
    return {
        "Car": {
            "car": {
                "charge": OutputData(type=OutputType.POWER, unit="kW", values=charge, direction="-"),
                "max_charge": OutputData(
                    type=OutputType.LIMIT_SHADOW_PRICE, unit="$/kWh", values=max_charge, limits="charge"
                ),
                "level": OutputData(type=OutputType.STATE_OF_CHARGE, unit="%", values=(0.5,) * 5),
            }
        }
    }


@pytest.mark.parametrize(
    ("charge", "period", "highest"),
    [
        pytest.param((1.0, 2.0, 2.0, 0.0), 0, LaterPower(2.0, TimeSpan(_at(1), _at(3))), id="double"),
        pytest.param((1.0, 1.9, 1.0, 0.0), 0, None, id="less_than_double"),
        pytest.param((1.0, 2.0, 1.0, 9.0), 1, None, id="higher_only_after_the_range"),
    ],
)
def test_storage_shows_a_highest_power_of_at_least_double(
    charge: tuple[float, ...], period: int, highest: LaterPower | None
) -> None:
    """A storage element shows its highest power until the end where that is at least double the power now."""
    (item,) = _plan(_car(charge), _FOUR_HOURS, period, 3, None, {})

    assert item.flows == (Flow("charge", charge[period], highest),)


def test_highest_power_shows_only_for_storage() -> None:
    """An element without a charge level shows no highest power, as no level looks wrong beside its power."""
    (item,) = _plan(_grid((1.0, 5.0)), _HOURLY, 0, 2, None, {})

    assert item.flows == (Flow("grid_power_import", 1.0),)


def test_vehicle_shows_the_trip_it_is_on_and_the_one_it_leaves_for() -> None:
    """A vehicle is away on a trip, was away when last reported so, and shows a trip that starts before the end."""
    outputs, away = _car((0.0,) * 4), {"Car": np.array([False, True, True, False])}
    reported = PlanExplanation(_at(0), _at(1), "$", (PlanItem("Car", (), (50.0, 50.0), away=True),), ())

    (leaving,) = _plan(outputs, _FOUR_HOURS, 0, 2, None, away)
    (on_trip,) = _plan(outputs, _FOUR_HOURS, 1, 3, None, away)
    (back,) = _plan(_car((0.0, 0.0, 0.0, 7.0)), _FOUR_HOURS, 3, 4, reported, away)

    assert (leaving.away, leaving.next_away) == (False, TimeSpan(_at(1), _at(3)))
    assert (on_trip.away, on_trip.next_away) == (True, None)
    assert (back.away, back.previous, back.previous_away) == (False, (), True)


def test_vehicle_on_a_trip_reaches_no_power_limit() -> None:
    """The limit that keeps a vehicle on a trip from charging at home is not shown; the same limit at home is."""
    outputs = _car((0.0,) * 4, (0.2,) * 4)
    away = {"Car": np.array([False, True, True, False])}

    assert list(_limits(outputs, 0, away)) == [Limit("Car", "max_charge", "charge", 0.0, "kW")]
    assert list(_limits(outputs, 1, away)) == []


def _explained(
    *,
    import_price: tuple[float, ...],
    load: tuple[float, ...],
    solar: tuple[float, ...] | None = None,
    export_price: float = 0.0,
    max_charge: float | None = None,
    stored: float = 0.0,
    salvage: float = 0.0,
    tagged: bool = True,
    trip: tuple[float, ...] | None = None,
) -> PlanExplanation:
    """Solve hourly periods of a grid, a load, a battery and solar on one switchboard, and explain the first.

    Energy into and out of the battery loses 10 and 20 percent. Each producer has
    its own tag, or with ``tagged`` off they share one. With ``trip`` the battery
    is a vehicle away from the switchboard, which uses that power on the road.
    """
    n_periods = len(load)
    grid, battery, sun = (1, 2, 3) if tagged else (1, 1, 1)
    tags = {grid, battery, sun}
    elements: list[ModelElementConfig] = [
        {"element_type": "node", "name": "Switchboard", "is_source": False, "is_sink": False},
        {"element_type": "node", "name": "Grid", "is_source": True, "is_sink": True, "outbound_tags": {grid}},
        {"element_type": "node", "name": "Load", "is_source": False, "is_sink": True, "inbound_tags": tags},
        {
            "element_type": "battery",
            "name": "Battery",
            "capacity": np.full(n_periods + 1, 10.0),
            "initial_charge": stored,
            "salvage_value": salvage,
            "outbound_tags": {battery},
        },
        {
            "element_type": "connection",
            "name": "Grid:import",
            "source": "Grid",
            "target": "Switchboard",
            "tags": tags,
            "is_external": True,
            "segments": {"pricing": {"segment_type": "pricing", "price": np.array(import_price)}},
        },
        {
            "element_type": "connection",
            "name": "Grid:export",
            "source": "Switchboard",
            "target": "Grid",
            "tags": tags,
            "is_external": True,
            "segments": {"pricing": {"segment_type": "pricing", "price": np.full(n_periods, -export_price)}},
        },
        {
            "element_type": "connection",
            "name": "Load:connection",
            "source": "Switchboard",
            "target": "Load",
            "tags": tags,
            "segments": {"power_limit": {"segment_type": "power_limit", "max_power": np.array(load), "fixed": True}},
        },
        {
            "element_type": "connection",
            "name": "Battery:charge",
            "source": "Switchboard",
            "target": "Battery",
            "tags": tags,
            "segments": {
                "power_limit": {"segment_type": "power_limit", "max_power": max_charge},
                "efficiency": {"segment_type": "efficiency", "efficiency": np.full(n_periods, 0.9)},
            },
        },
        {
            "element_type": "connection",
            "name": "Battery:discharge",
            "source": "Battery",
            "target": "Switchboard",
            "tags": tags,
            "segments": {
                "power_limit": {"segment_type": "power_limit", "max_power": None if trip is None else 0.0},
                "efficiency": {"segment_type": "efficiency", "efficiency": np.full(n_periods, 0.8)},
            },
        },
    ]
    if trip is not None:
        elements.append(
            {"element_type": "node", "name": "Trip", "is_source": False, "is_sink": True, "inbound_tags": tags}
        )
        elements.append(
            {
                "element_type": "connection",
                "name": "Trip:connection",
                "source": "Battery",
                "target": "Trip",
                "tags": tags,
                "segments": {
                    "power_limit": {"segment_type": "power_limit", "max_power": np.array(trip), "fixed": True}
                },
            }
        )
    # The connections of an element with a config belong to it
    participants: dict[str, ElementConfigData] = {
        "Grid": GridConfigData(
            element_type=ElementType.GRID,
            name="Grid",
            connection=as_connection_target("Switchboard"),
            pricing={"price_source_target": np.array(import_price), "price_target_source": export_price},
            power_limits={},
        )
    }
    if solar is not None:
        participants["Solar"] = _solar_config("Solar", solar)
        elements.append(
            {"element_type": "node", "name": "Solar", "is_source": True, "is_sink": False, "outbound_tags": {sun}}
        )
        elements.append(
            {
                "element_type": "connection",
                "name": "Solar:connection",
                "source": "Solar",
                "target": "Switchboard",
                "tags": tags,
                "segments": {"power_limit": {"segment_type": "power_limit", "max_power": np.array(solar)}},
            }
        )
    network = Network(name="explained", periods=np.ones(n_periods))
    for element in elements:
        network.add(element)
    network.optimize()
    outputs: _Outputs = {
        "Grid": {
            "grid": {
                "import": _power(network, "Grid:import", "+"),
                "export": _power(network, "Grid:export", "-"),
            }
        },
        "Battery": {
            "battery": {
                "charge": _power(network, "Battery:charge", "-"),
                "discharge": _power(network, "Battery:discharge", "+"),
            }
        },
    }
    if solar is not None:
        outputs["Solar"] = {"solar": {"solar_power": _power(network, "Solar:connection", "+")}}
    times = [_at(hour).timestamp() for hour in range(n_periods + 1)]
    return explain(network, outputs, participants, times, "$")


def _power(network: Network, connection: str, direction: Literal["+", "-"]) -> OutputData:
    """Return the power entering a connection as an element's output."""
    element = network.elements[connection]
    assert isinstance(element, Connection)
    total = np.sum(list(element.tag_power().values()), axis=0)
    return OutputData(type=OutputType.POWER, unit="kW", values=tuple(total), direction=direction)


def _flows(explanation: PlanExplanation) -> dict[str, EnergyFlow]:
    """Return the flows of an explanation by where they come from and go."""
    return {
        f"{'+'.join(reason.sources)}>{'+'.join(reason.destinations)}": reason
        for reason in explanation.reasons
        if isinstance(reason, EnergyFlow)
    }


def _range(prices: PriceRange | None) -> tuple[float, float]:
    """Return the lowest and highest price of a range."""
    assert prices is not None
    return prices.lowest, prices.highest


def _near(lowest: float, highest: float | None = None) -> object:
    """Return what equals a range of prices within the solver's precision."""
    return pytest.approx((lowest, lowest if highest is None else highest), abs=1e-4)


def _stored(explanation: PlanExplanation) -> StoredEnergy:
    return next(reason for reason in explanation.reasons if isinstance(reason, StoredEnergy))


def test_idle_battery_shows_what_charging_and_discharging_cost_more() -> None:
    """The grid serves the load where the battery costs more, and does not charge it for more than it is worth."""
    explanation = _explained(import_price=(0.2, 0.21), load=(1.0, 1.0), stored=5.0, salvage=0.19)
    flows = _flows(explanation)

    assert _range(flows["Grid>Load"].price) == _near(0.2, 0.21)
    assert _range(flows["Battery>Load"].extra) == _near(0.19 / 0.8 - 0.21, 0.19 / 0.8 - 0.2)
    assert _range(flows["Grid>Battery"].extra) == _near(0.2 / 0.9 - 0.19, 0.21 / 0.9 - 0.19)
    assert _stored(explanation).value == pytest.approx(0.19, abs=1e-4)
    assert _stored(explanation).later is None


def test_charging_shows_its_price_inside_the_battery() -> None:
    """Charging costs the import price over the charge efficiency, and the battery's value is what it pays for."""
    explanation = _explained(import_price=(0.1, 0.5), load=(1.0, 1.0), max_charge=1.0)
    flows = _flows(explanation)

    assert _range(flows["Grid>Battery"].price) == _near(0.1 / 0.9)
    assert _range(flows["Grid>Load"].price) == _near(0.1)
    assert _stored(explanation).value == pytest.approx(0.5 * 0.8, abs=1e-4)
    assert _stored(explanation).later == LaterValue(0.0, TimeSpan(_at(2), None))


def test_solar_is_free_and_shows_what_it_earns_when_sold() -> None:
    """Solar has no price: used at home it shows alone, and sold it shows what the grid pays."""
    flows = _flows(_explained(import_price=(0.3,), load=(1.0,), solar=(3.0,), export_price=0.05))

    assert flows["Solar>Load"].price is None
    assert flows["Solar>Load"].value is None
    assert flows["Solar>Load"].energy == pytest.approx(1.0)
    assert flows["Solar>Grid"].price is None
    assert _range(flows["Solar>Grid"].value) == _near(0.05)


def test_solar_that_charges_later_shows_its_forecast() -> None:
    """A battery waiting for the sun shows when it charges, with what it gets and all the solar forecast then."""
    explanation = _explained(
        import_price=(0.1, 0.1, 0.1, 0.5), load=(1.0, 1.0, 1.0, 3.0), solar=(0.0, 4.0, 5.0, 0.0), max_charge=2.0
    )

    expected = _flows(explanation)["Solar>Battery"].expected
    assert expected is not None
    assert expected.span == TimeSpan(_at(1), _at(3))
    assert expected.energy == pytest.approx(9.0)
    assert expected.charged == pytest.approx(4.0)


def test_sources_the_plan_does_not_tell_apart_are_named_together() -> None:
    """Solar and battery energy of one tag serve the load together, at the price of the energy that has one."""
    explanation = _explained(
        import_price=(0.5, 0.5), load=(3.0, 3.0), solar=(1.0, 1.0), stored=10.0, salvage=0.2, tagged=False
    )
    flows = _flows(explanation)

    assert _range(flows["Solar+Battery>Load"].price) == _near(0.25)
    assert _range(flows["Grid>Load"].extra) == _near(0.25)


def test_energy_comes_only_from_sources_that_reach_the_element() -> None:
    """A vehicle on the road serves only its trip, though its energy and the grid's share one tag."""
    explanation = _explained(
        import_price=(0.3, 0.3), load=(1.0, 1.0), stored=10.0, max_charge=0.0, tagged=False, trip=(2.0, 2.0)
    )
    flows = {name: flow for name, flow in _flows(explanation).items() if flow.extra is None}

    assert set(flows) == {"Grid>Load", "Battery>Trip"}
    assert _range(flows["Grid>Load"].price) == _near(0.3)


def test_solar_that_charges_with_other_energy_shows_only_its_forecast() -> None:
    """Where solar and grid energy of one tag charge the battery, how much of it is solar is not known."""
    explanation = _explained(
        import_price=(0.5, 0.1, 0.9), load=(1.0, 0.0, 5.0), solar=(0.0, 1.0, 0.0), max_charge=4.0, tagged=False
    )

    assert _flows(explanation)["Solar>Battery"].expected == ExpectedEnergy(TimeSpan(_at(1), _at(2)), 1.0)


def test_unused_solar_follows_what_the_plan_uses() -> None:
    """A flow has the energy it brings, and what solar has left over comes right after the flows."""
    explanation = _explained(
        import_price=(0.3, 0.3), load=(1.0, 1.0), solar=(3.0, 3.0), export_price=-0.1, max_charge=0.0
    )

    flow, unused, *_ = explanation.reasons
    assert isinstance(flow, EnergyFlow)
    assert (flow.sources, flow.destinations) == (("Solar",), ("Load",))
    assert flow.energy == pytest.approx(2.0)
    assert isinstance(unused, Unused)
    assert unused.energy == pytest.approx(4.0)


def test_stored_energy_shows_when_its_value_next_changes() -> None:
    """A battery that runs empty is worth less from then on, for as long as the plan reaches."""
    stored = _stored(_explained(import_price=(0.5, 0.1), load=(1.0, 1.0), stored=1.0))

    assert stored.value == pytest.approx(0.5 * 0.8, abs=1e-4)
    assert stored.later is not None
    assert stored.later.value == pytest.approx(0.1 * 0.8, abs=1e-4)
    assert stored.later.span == TimeSpan(_at(1), None)
