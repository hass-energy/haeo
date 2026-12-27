"""Tests for finding the policy rule that decides most of what a plan does."""

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta

import numpy as np
from numpy.typing import NDArray
import pytest

from custom_components.haeo.core.explain import (
    ElementGroup,
    PlanExplanation,
    PolicyLimit,
    PriceRange,
    TimeSpan,
    policy_limit,
)
from custom_components.haeo.core.model import OutputData, OutputType
from custom_components.haeo.core.model.elements.policy_pricing import PolicyPricing
from custom_components.haeo.core.model.network import Network
from custom_components.haeo.core.schema.elements import ElementConfigData, ElementType
from custom_components.haeo.core.schema.elements.policy import PolicyRuleData

_START = datetime(2026, 1, 1, tzinfo=UTC)
_TIMES = tuple((_START + timedelta(hours=hour)).timestamp() for hour in range(4))
_OUTPUTS: Mapping[str, Mapping[str, Mapping[str, OutputData]]] = {
    "Battery": {
        "battery": {
            "battery_power_charge": OutputData(type=OutputType.POWER, unit="kW", values=(0.0,), direction="-"),
            "battery_power_discharge": OutputData(type=OutputType.POWER, unit="kW", values=(0.0,), direction="+"),
        }
    },
    "Load": {"load": {"load_power": OutputData(type=OutputType.POWER, unit="kW", values=(1.0,), direction="-")}},
}

type _Price = float | tuple[float, float, float]


def _per_hour(price: _Price) -> NDArray[np.float64]:
    """Return a price for each of the three hours."""
    return np.broadcast_to(np.asarray(price, dtype=float), 3).copy()


def _network(
    *,
    discharge: _Price = 0.0,
    supply: _Price = 0.0,
    grid_price: _Price = 0.3,
    initial_charge: float = 5.0,
    max_import: float = 10.0,
    max_discharge: float = 5.0,
) -> Network:
    """Solve three hours of a 1 kW load on a grid, or a battery whose energy is worth 0.25.

    The first rule prices what the battery discharges, and the second what the grid supplies.
    """
    network = Network(name="policies", periods=np.ones(3), relax_infeasible=True)
    network.add({"element_type": "node", "name": "Grid", "is_source": True, "is_sink": False})
    network.add({"element_type": "node", "name": "Load", "is_source": False, "is_sink": True})
    network.add(
        {
            "element_type": "battery",
            "name": "Battery",
            "capacity": 10.0,
            "initial_charge": initial_charge,
            "salvage_value": 0.25,
        }
    )
    network.add({"element_type": "node", "name": "Bus", "is_source": False, "is_sink": False})
    for name, source, target, price, max_power, fixed in (
        ("Grid:import", "Grid", "Bus", grid_price, max_import, False),
        ("Battery:discharge", "Battery", "Bus", 0.0, max_discharge, False),
        ("Load:connection", "Bus", "Load", 0.0, 1.0, True),
    ):
        network.add(
            {
                "element_type": "connection",
                "name": name,
                "source": source,
                "target": target,
                "tags": {0},
                "segments": {
                    "pricing": {"segment_type": "pricing", "price": _per_hour(price)},
                    "power_limit": {"segment_type": "power_limit", "max_power": max_power, "fixed": fixed},
                },
            }
        )
    for rule, (connection, price) in enumerate((("Battery:discharge", discharge), ("Grid:import", supply))):
        network.add(
            {
                "element_type": "policy_pricing",
                "name": f"rule_{rule}",
                "rule": rule,
                "price": _per_hour(price),
                "terms": [{"connection": connection, "tag": 0}],
            }
        )
    network.optimize()
    return network


def _rule(name: str, *, source: list[str] | None = None, target: list[str] | None = None) -> PolicyRuleData:
    rule = PolicyRuleData(name=name, enabled=True, price=0.0)
    if source is not None:
        rule["source"] = source
    if target is not None:
        rule["target"] = target
    return rule


def _found(network: Network, *, hours: int = 1, groups: tuple[ElementGroup, ...] = ()) -> PolicyLimit | None:
    """Return the rule that decides the first hours."""
    participants: dict[str, ElementConfigData] = {
        "Policies": {
            "element_type": ElementType.POLICY,
            "name": "Policies",
            "rules": [_rule("Wear", source=["Battery"]), _rule("Supply", source=["Grid"], target=["Load"])],
        }
    }
    explanation = PlanExplanation(_START, _START + timedelta(hours=hours), "$", (), (), groups=groups)
    return policy_limit(network, _OUTPUTS, participants, _TIMES, explanation)()


def test_rule_shows_how_much_less_its_price_applies_to() -> None:
    """A price on discharging that keeps the battery idle shows with what it would discharge without the rule."""
    found = _found(_network(discharge=0.1), hours=2)

    assert found is not None
    assert found.energy == pytest.approx(-2.0, abs=1e-4)
    assert (found.element, found.elements, found.outputs) == ("Wear", ("Battery",), ("battery_power_discharge",))
    assert found.price == PriceRange(0.1, 0.1)
    assert found.span is None


def test_rule_shows_only_its_price_when_its_target_takes_the_same() -> None:
    """A reward on energy from the grid keeps the battery idle, while the load takes what it needs either way."""
    found = _found(_network(supply=-0.2))

    assert found is not None
    assert (found.element, found.elements, found.outputs) == ("Supply", ("Grid", "Load"), ("load_power",))
    assert found.energy == 0.0


@pytest.mark.parametrize(
    ("discharge", "grid_price"),
    [
        pytest.param(0.0, 0.3, id="no_price"),
        pytest.param(0.01, 0.3, id="the_same_without_it"),
        pytest.param(0.1, 0.2504, id="costs_about_the_same"),
    ],
)
def test_rule_that_changes_nothing_does_not_show(discharge: float, grid_price: float) -> None:
    """A rule without which the plan would do the same, or cost about the same, does not decide it."""
    assert _found(_network(discharge=discharge, grid_price=grid_price)) is None


@pytest.mark.parametrize(
    ("discharge", "supply", "expected"),
    [pytest.param(0.04, -0.03, "Wear", id="first"), pytest.param(0.03, -0.04, "Supply", id="second")],
)
def test_only_the_rule_that_saves_most_shows(discharge: float, supply: float, expected: str) -> None:
    """Of two rules that keep the battery idle only together, the one without which the plan saves most shows."""
    found = _found(_network(discharge=discharge, supply=supply))

    assert found is not None
    assert found.element == expected


@pytest.mark.parametrize(
    ("discharge", "span"),
    [
        pytest.param((0.0, -0.2, 0.0), TimeSpan(_START + timedelta(hours=1), _START + timedelta(hours=2)), id="ends"),
        pytest.param((0.0, 0.0, -0.2), TimeSpan(_START + timedelta(hours=2), None), id="until_the_plan_ends"),
    ],
)
def test_rule_with_a_later_price_shows_when_it_has_one(discharge: tuple[float, float, float], span: TimeSpan) -> None:
    """A battery with energy for one hour waits for a later reward instead of the dearest hour, which is now."""
    found = _found(_network(discharge=discharge, grid_price=(0.4, 0.3, 0.3), initial_charge=1.0))

    assert found is not None
    assert found.energy == pytest.approx(-1.0, abs=1e-4)
    assert found.price == PriceRange(-0.2, -0.2)
    assert found.span == span


def test_elements_of_a_group_show_as_the_group() -> None:
    """A rule on an element the plan shows as part of a group is about the group."""
    group = ElementGroup("Storage", "battery", ("Battery", "Second"))

    found = _found(_network(discharge=0.1), groups=(group,))

    assert found is not None
    assert found.elements == ("Storage",)


def test_plan_stays_as_it_is() -> None:
    """Looking for rules leaves the solved plan and its rules unchanged."""
    network = _network(discharge=0.1)
    pricing = network.elements["rule_0"]
    assert isinstance(pricing, PolicyPricing)
    planned = network._solver.column_values().copy()

    without = network.plan_without_prices([pricing], ["Battery"], 0, 3, side="source")()

    assert without is not None
    assert without.saving == pytest.approx(0.15, abs=1e-4)
    assert (without.planned, without.otherwise) == pytest.approx((0.0, 3.0), abs=1e-4)
    assert network._solver.column_values().tolist() == planned.tolist()
    assert pricing.price.tolist() == [0.1, 0.1, 0.1]


def test_plan_with_relaxed_constraints_names_no_rule() -> None:
    """A plan that breaks a constraint has none to compare it with, so no rule shows."""
    network = _network(discharge=0.1, max_import=0.5, max_discharge=0.0)

    assert network.relaxations
    assert _found(network) is None


def _exporting(*, through_battery: bool) -> Network:
    """Solve three hours of selling 2 kW of solar for 0.1, on which the second rule has a price.

    Through a battery, which earns 0.02 more, only its way to the grid has the price.
    """
    network = Network(name="exporting", periods=np.ones(3))
    network.add({"element_type": "node", "name": "Grid", "is_source": True, "is_sink": False, "outbound_tags": {0}})
    network.add({"element_type": "node", "name": "Load", "is_source": False, "is_sink": True})
    ways = [("Direct", "Grid", "Load", -0.1, 0)]
    if through_battery:
        network.add(
            {
                "element_type": "battery",
                "name": "Battery",
                "capacity": 10.0,
                "initial_charge": 0.0,
                "inbound_tags": {0},
                "outbound_tags": {1},
            }
        )
        network.add({"element_type": "node", "name": "Bus", "is_source": False, "is_sink": False})
        ways = [
            ("Supply", "Grid", "Bus", 0.0, 0),
            ("Direct", "Bus", "Load", -0.1, 0),
            ("Charge", "Bus", "Battery", 0.0, 0),
            ("Discharge", "Battery", "Load", -0.12, 1),
        ]
    for name, source, target, price, tag in ways:
        network.add(
            {
                "element_type": "connection",
                "name": name,
                "source": source,
                "target": target,
                "tags": {tag},
                "segments": {
                    "pricing": {"segment_type": "pricing", "price": price},
                    "power_limit": {"segment_type": "power_limit", "max_power": 2.0},
                },
            }
        )
    network.add(
        {
            "element_type": "policy_pricing",
            "name": "rule_1",
            "rule": 1,
            "price": 0.15,
            "terms": [{"connection": ways[-1][0], "tag": ways[-1][-1]}],
        }
    )
    network.optimize()
    return network


def test_rule_shows_in_a_plan_without_a_battery() -> None:
    """A price on selling that is higher than what it brings in shows with what the target takes less."""
    found = _found(_exporting(through_battery=False))

    assert found is not None
    assert found.energy == pytest.approx(-2.0, abs=1e-4)


def test_energy_passed_through_a_battery_is_no_change() -> None:
    """Without the rule the energy goes in and out of the battery at once, and the elements give and take the same."""
    network = _exporting(through_battery=True)
    pricing = network.elements["rule_1"]
    assert isinstance(pricing, PolicyPricing)

    given = network.plan_without_prices([pricing], ["Battery"], 0, 1, side="source")()
    taken = network.plan_without_prices([pricing], ["Battery", "Load"], 0, 1, side="target")()

    assert given is not None
    assert taken is not None
    assert given.saving == pytest.approx(0.04, abs=1e-4)
    assert (given.planned, given.otherwise) == pytest.approx((0.0, 0.0), abs=1e-4)
    assert (taken.planned, taken.otherwise) == pytest.approx((2.0, 2.0), abs=1e-4)
