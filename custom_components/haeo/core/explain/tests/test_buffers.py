"""Tests for finding the buffers that decide what batteries do."""

from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from custom_components.haeo.core.explain import BufferLimit, PlanExplanation, TimeSpan, buffer_limits
from custom_components.haeo.core.model.elements.buffer import Buffer, BufferKind
from custom_components.haeo.core.model.network import Network

_START = datetime(2026, 1, 1, tzinfo=UTC)
_TIMES = tuple((_START + timedelta(hours=hour)).timestamp() for hour in range(4))


def _network(
    *,
    level: tuple[float, ...],
    max_discharge: tuple[float, ...] = (5.0, 5.0, 5.0),
    max_charge: float = 0.0,
    max_import: float = 10.0,
    kind: BufferKind = "reserve",
    grid_price: float = 0.3,
    salvage_value: float = 0.0,
) -> Network:
    """Solve three hours of a 1 kW load on a grid or a half full 10 kWh battery, which has a buffer."""
    network = Network(name="buffers", periods=np.ones(3), relax_infeasible=True)
    network.add({"element_type": "node", "name": "Grid", "is_source": True, "is_sink": False})
    network.add({"element_type": "node", "name": "Load", "is_source": False, "is_sink": True})
    network.add(
        {
            "element_type": "battery",
            "name": "Battery",
            "capacity": 10.0,
            "initial_charge": 5.0,
            "salvage_value": salvage_value,
        }
    )
    network.add(
        {
            "element_type": "connection",
            "name": "Grid:import",
            "source": "Grid",
            "target": "Load",
            "tags": {0},
            "segments": {
                "pricing": {"segment_type": "pricing", "price": grid_price},
                "power_limit": {"segment_type": "power_limit", "max_power": max_import},
            },
        }
    )
    network.add(
        {
            "element_type": "connection",
            "name": "Battery:discharge",
            "source": "Battery",
            "target": "Load",
            "tags": {0},
            "segments": {"power_limit": {"segment_type": "power_limit", "max_power": np.array(max_discharge)}},
        }
    )
    network.add(
        {
            "element_type": "connection",
            "name": "Battery:charge",
            "source": "Load",
            "target": "Battery",
            "tags": {0},
            "segments": {"power_limit": {"segment_type": "power_limit", "max_power": max_charge}},
        }
    )
    network.add({"element_type": "node", "name": "House", "is_source": False, "is_sink": True})
    network.add(
        {
            "element_type": "connection",
            "name": "House:connection",
            "source": "Load",
            "target": "House",
            "tags": {0},
            "segments": {"power_limit": {"segment_type": "power_limit", "max_power": 1.0, "fixed": True}},
        }
    )
    network.add(
        {
            "element_type": "buffer",
            "name": "Backup",
            "kind": kind,
            "loads": [],
            "generation": [],
            "storage": ["Battery"],
            "window": 1.0,
            "level": np.array(level),
            "price": 5.0,
        }
    )
    network.optimize()
    return network


def _explanation(hours: int) -> PlanExplanation:
    return PlanExplanation(_START, _START + timedelta(hours=hours), "$", (), ())


def _limits(network: Network) -> list[BufferLimit]:
    """Return the buffers that decide the first hour."""
    return [limit for find in buffer_limits(network, _TIMES, _explanation(1)) if (limit := find()) is not None]


def _found(network: Network) -> tuple[float, float, float, TimeSpan | None] | None:
    """Return the level, what is charged and discharged more, and the time of a buffer that decides the first hour."""
    limits = _limits(network)
    if not limits:
        return None
    (limit,) = limits
    assert (limit.element, limit.storage) == ("Backup", ("Battery",))
    return round(limit.level, 3), round(limit.charged, 3), round(limit.discharged, 3), limit.span


_AT_TWO = TimeSpan(_START + timedelta(hours=2), _START + timedelta(hours=2))


@pytest.mark.parametrize(
    ("level", "max_discharge", "expected"),
    [
        pytest.param((0.5, 0.5, 0.5, 0.5), (5.0, 5.0, 5.0), (50.0, 0.0, -1.0, None), id="holds_now"),
        pytest.param((0.0, 0.0, 0.5, 0.5), (5.0, 5.0, 5.0), (50.0, 0.0, -1.0, _AT_TWO), id="needs_the_energy_later"),
        pytest.param((0.1, 0.1, 0.1, 0.1), (5.0, 5.0, 5.0), None, id="never_reached"),
        pytest.param((0.0, 0.0, 0.5, 0.5), (0.0, 5.0, 5.0), None, id="the_same_without_it"),
    ],
)
def test_reserve_shows_only_where_it_decides(
    level: tuple[float, ...],
    max_discharge: tuple[float, ...],
    expected: tuple[float, float, float, TimeSpan | None] | None,
) -> None:
    """A reserve shows where the battery keeps more than it would without it, with how much and when it needs it."""
    network = _network(level=level, max_discharge=max_discharge)

    assert _found(network) == expected


def test_reserve_shows_both_ways_the_battery_changes() -> None:
    """A battery that charges for a reserve instead of discharging does more of one and less of the other."""
    network = _network(level=(0.0, 0.6, 0.6, 0.6), max_charge=5.0)

    assert _found(network) == (60.0, 1.0, -1.0, None)


@pytest.mark.parametrize(
    ("level", "grid_price", "expected"),
    [
        pytest.param((1.0, 0.4, 0.4, 0.4), 0.3, (40.0, 0.0, 1.0, None), id="holds_now"),
        pytest.param((1.0, 1.0, 0.3, 0.3), 0.3, (30.0, 0.0, 1.0, _AT_TWO), id="needs_the_space_later"),
        pytest.param((0.9, 0.9, 0.9, 0.9), 0.3, None, id="never_reached"),
        pytest.param((1.0, 0.4, 0.4, 0.4), 0.9, None, id="the_same_without_it"),
    ],
)
def test_headroom_shows_only_where_it_decides(
    level: tuple[float, ...], grid_price: float, expected: tuple[float, float, float, TimeSpan | None] | None
) -> None:
    """Headroom shows where the battery keeps less than without it, as energy left at the end is worth 0.5."""
    network = _network(level=level, kind="headroom", grid_price=grid_price, salvage_value=0.5)

    assert _found(network) == expected


@pytest.mark.parametrize(
    ("grid_price", "shown"),
    [pytest.param(0.302, True, id="cheap_but_different"), pytest.param(0.3004, False, id="costs_about_the_same")],
)
def test_reserve_shows_when_it_moves_energy_for_little_money(grid_price: float, shown: bool) -> None:
    """What the reserve costs can be small while the battery does something else, but not smaller than a price shows."""
    network = _network(level=(0.5, 0.5, 0.5, 0.5), grid_price=grid_price, salvage_value=0.3)

    assert bool(_limits(network)) is shown


def test_plan_stays_as_it_is() -> None:
    """Solving without a buffer gives what it saves and stores, and leaves the solved plan unchanged."""
    network = _network(level=(0.5, 0.5, 0.5, 0.5))
    buffer = network.elements["Backup"]
    assert isinstance(buffer, Buffer)
    prices, stored = buffer.requirement_prices(), buffer.buffer_energy_available()

    # Without the reserve the battery serves the load of 1 kWh, which the grid does for 0.3 per hour
    for hours in (1, 3):
        without = network.plan_without(buffer, 0, hours)()
        assert without is not None
        assert without.saving == pytest.approx(0.3 * hours, abs=1e-4)
        assert without.planned == pytest.approx(0.0, abs=1e-4)
        assert without.otherwise == pytest.approx(-1.0 * hours, abs=1e-4)
    assert buffer.requirement_prices().tolist() == prices.tolist()
    assert buffer.buffer_energy_available() == stored


def test_buffer_is_found_in_the_plan_it_was_asked_of() -> None:
    """Changing and solving the network again before the search runs does not change what it finds."""
    network, unchanged = (_network(level=(0.5, 0.5, 0.5, 0.5)) for _ in range(2))
    (find,) = buffer_limits(network, _TIMES, _explanation(1))
    buffer = network.elements["Backup"]
    assert isinstance(buffer, Buffer)

    buffer.level = np.zeros(4)
    network.update_periods(np.full(3, 0.5))
    network.optimize()

    assert _limits(network) == []
    assert [find()] == _limits(unchanged)


def test_plan_with_relaxed_constraints_has_none_without_the_buffer() -> None:
    """A plan that breaks a constraint is not one of the model's, so there is nothing to compare it with."""
    network = _network(level=(0.5, 0.5, 0.5, 0.5), max_discharge=(0.0, 0.0, 0.0), max_import=0.5)
    buffer = network.elements["Backup"]
    assert isinstance(buffer, Buffer)

    assert network.relaxations
    assert network.plan_without(buffer, 0, 1)() is None


def test_buffer_without_a_solution_has_no_requirement_prices() -> None:
    """A buffer whose requirement is not in the model yet holds nothing back."""
    network = Network(name="unsolved", periods=np.ones(3))
    network.add({"element_type": "battery", "name": "Battery", "capacity": 10.0, "initial_charge": 5.0})
    buffer = network.add(
        {
            "element_type": "buffer",
            "name": "Backup",
            "kind": "reserve",
            "loads": [],
            "generation": [],
            "storage": ["Battery"],
            "window": 1.0,
            "level": 0.5,
            "price": 5.0,
        }
    )

    assert buffer.requirement_prices().tolist() == [0.0, 0.0, 0.0, 0.0]
