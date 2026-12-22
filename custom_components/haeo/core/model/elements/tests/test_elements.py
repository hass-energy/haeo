"""Model element output tests covering reporting and validation helpers."""

# The scenario helper drives heterogeneous element types dynamically (reads
# per-element attributes, monkeypatches methods), which a static base type
# cannot express.
from typing import Any  # noqa: TID251

import numpy as np
import pytest

from custom_components.haeo.core.model import Network
from custom_components.haeo.core.model.const import SHADOW_PRICE_TYPES
from custom_components.haeo.core.model.elements.battery import Battery, BatteryElementConfig
from custom_components.haeo.core.model.elements.node import Node
from custom_components.haeo.core.model.linear import LinearArray, total
from custom_components.haeo.core.model.solver import Solver
from custom_components.haeo.core.model.tests import test_data
from custom_components.haeo.core.model.tests.test_data import minimize, solution_value
from custom_components.haeo.core.model.tests.test_data.element_types import (
    ElementTestCase,
    ElementTestCaseInputs,
    ExpectedOutput,
)
from custom_components.haeo.core.model.util import broadcast_to_sequence
from custom_components.haeo.core.model.util.solver_rows import add_rows


def _solve_element_scenario(
    element: Any, inputs: ElementTestCaseInputs | None
) -> tuple[dict[str, ExpectedOutput], float | None]:
    """Set up and solve an optimization scenario for an element.

    Args:
        element: The element to test (must have _solver set)
        inputs: Configuration dict with power values and parameters, or None for no optimization

    Returns:
        Dict mapping output names to {type, unit, values}, and the cost of the solution when one was solved for

    """
    if inputs is not None:
        # Get n_periods and periods from element
        n_periods = element.n_periods
        periods = element.periods

        # Use the element's solver instance (set in constructor)
        h = element._solver

        # Regular elements (Battery, Grid, PV, Load)
        power = inputs.get("power", [None] * n_periods)

        # Create LinearArray variables to inject power
        max_power = np.asarray(inputs.get("max_power", [np.inf] * n_periods), dtype=np.float64)
        min_power = np.asarray(inputs.get("min_power", [-np.inf] * n_periods), dtype=np.float64)
        power_in_vars = h.add_variables(n_periods, name="power_in_vars", upper=np.maximum(max_power, 0.0))
        power_out_vars = h.add_variables(n_periods, name="power_out_vars", upper=np.maximum(-min_power, 0.0))

        # For fixed values, add constraints to fix the variables
        for i, val in enumerate(power):
            if val is not None:
                # Fixed value - constrain the variables
                add_rows(h, power_in_vars[i] == max(val, 0.0))
                add_rows(h, power_out_vars[i] == max(-val, 0.0))

        # Total power as LinearArray
        total_power = power_in_vars - power_out_vars

        # Mock connection_power() to return the power array for all periods
        # This allows elements to set up their own internal power balance constraints
        def mock_connection_power() -> LinearArray:
            return total_power

        element.connection_power = mock_connection_power

        # Call constraints() to set up power balance with mocked connection_power
        element.constraints()

        # Collect cost from element (aggregates all @cost methods)
        element_cost = element.cost()

        input_cost = broadcast_to_sequence(inputs.get("input_cost", 0.0), n_periods)
        output_cost = broadcast_to_sequence(inputs.get("output_cost", 0.0), n_periods)

        cost_terms = [
            *([element_cost] if element_cost is not None else []),
            *[input_cost[i] * power_in_vars[i] * periods[i] for i in range(n_periods) if input_cost[i] != 0.0],
            *[output_cost[i] * power_out_vars[i] * periods[i] for i in range(n_periods) if output_cost[i] != 0.0],
        ]

        # Minimize
        if cost_terms:
            minimize(h, objective := total(cost_terms))
            cost = solution_value(h, objective)
        else:
            h.run()
            cost = 0.0
    else:
        cost = None

    # Extract and return outputs
    outputs = element.outputs()
    return {
        name: {
            "type": output_data.type,
            "unit": output_data.unit,
            "values": output_data.values,
        }
        for name, output_data in outputs.items()
    }, cost


@pytest.mark.parametrize(
    "case",
    test_data.VALID_ELEMENT_CASES,
    ids=lambda case: case["description"].lower().replace(" ", "_"),
)
def test_element_outputs(case: ElementTestCase, solver: Solver) -> None:
    """Element.get_outputs should report expected series for each element type."""

    # Create element using the factory with the solver
    factory = case["factory"]
    data = case["data"].copy()
    data["solver"] = solver
    element = factory(**data)

    # Run optimization scenario (or get outputs directly if no inputs)
    outputs, cost = _solve_element_scenario(element, case.get("inputs"))
    if "expected_cost" in case:
        assert cost == pytest.approx(case["expected_cost"], abs=1e-9)

    # Validate outputs match expected
    assert "expected_outputs" in case
    expected_outputs = case["expected_outputs"]
    assert set(outputs.keys()) == set(expected_outputs.keys())

    for output_name, expected in expected_outputs.items():
        output = outputs[output_name]
        assert output["type"] == expected["type"]
        assert output["unit"] == expected["unit"]

        # For shadow prices, compare absolute values to handle solver-dependent sign conventions
        # and dual degeneracy (different solvers may distribute duals across binding constraints)
        if output["type"] in SHADOW_PRICE_TYPES:
            actual_abs = tuple(abs(v) for v in output["values"])
            expected_abs = tuple(abs(v) for v in expected["values"])
            assert actual_abs == pytest.approx(expected_abs, rel=1e-6, abs=1e-6), (
                f"{output_name}: absolute values differ\n"
                f"  actual:   {output['values']}\n"
                f"  expected: {expected['values']}"
            )
        else:
            assert output["values"] == pytest.approx(expected["values"], rel=1e-9, abs=1e-9)


def test_extract_values_converts_variables() -> None:
    """Element.extract_values should evaluate variables to floats."""
    h = Solver()
    output_off = False
    h.setOptionValue("output_flag", output_off)

    variables = test_data.fixed_variables(h, 3)

    # Create a simple element to test extract_values
    element = Node(name="test", periods=np.array([1.0, 1.0, 1.0]), solver=h)
    result = element.extract_values(variables)

    assert isinstance(result, tuple)
    assert len(result) == 3
    assert all(isinstance(value, float) for value in result)
    # Values should be 1.0, 2.0, 3.0 (set in fixed_variables)
    assert result == pytest.approx((1.0, 2.0, 3.0))


def test_extract_values_handles_none() -> None:
    """Element.extract_values should return empty tuple for None input."""
    h = Solver()
    element = Node(name="test", periods=np.array([1.0]), solver=h)
    result = element.extract_values(None)

    assert isinstance(result, tuple)
    assert len(result) == 0


@pytest.mark.parametrize(
    ("max_charge", "ceiling"),
    [
        pytest.param(None, 12.0, id="unset_max_follows_capacity"),
        pytest.param(8.0, 8.0, id="set_max_stays"),
    ],
)
def test_battery_charge_ceiling_reads_capacity_live(max_charge: float | None, ceiling: float) -> None:
    """A battery with no max charge fills to its capacity after the capacity changes, and one with a max to it."""
    network = Network(name="test", periods=np.ones(2))
    config: BatteryElementConfig = {
        "element_type": "battery",
        "name": "battery",
        "capacity": 10.0,
        "initial_charge": 5.0,
        "charge_limit_cost": 100.0,
    }
    if max_charge is not None:
        config["max_charge"] = max_charge
    network.add(config)
    network.add({"element_type": "node", "name": "grid", "is_source": True, "is_sink": False})
    network.add(
        {
            "element_type": "connection",
            "name": "grid:charge",
            "source": "grid",
            "target": "battery",
            "tags": {0},
            "segments": {"pricing": {"segment_type": "pricing", "price": -1.0}},
        }
    )
    network.optimize()
    battery = network.elements["battery"]
    assert isinstance(battery, Battery)

    battery.capacity = np.full(3, 12.0)
    network.optimize()

    np.testing.assert_allclose(battery.charge_ceiling, ceiling)
    assert battery.outputs()["battery_energy_stored"].values[-1] == pytest.approx(ceiling)


def test_battery_charge_limit_cost_updates_live() -> None:
    """Lowering the charge limit cost below what discharging earns lets the battery go below its min charge."""
    network = Network(name="test", periods=np.ones(2))
    network.add(
        {
            "element_type": "battery",
            "name": "battery",
            "capacity": 10.0,
            "initial_charge": 5.0,
            "min_charge": 2.0,
            "charge_limit_cost": 100.0,
        }
    )
    network.add({"element_type": "node", "name": "grid", "is_source": False, "is_sink": True})
    network.add(
        {
            "element_type": "connection",
            "name": "battery:discharge",
            "source": "battery",
            "target": "grid",
            "tags": {0},
            "segments": {"pricing": {"segment_type": "pricing", "price": -50.0}},
        }
    )
    network.optimize()
    battery = network.elements["battery"]
    assert isinstance(battery, Battery)
    assert battery.outputs()["battery_energy_stored"].values[-1] == pytest.approx(2.0)

    battery.charge_limit_cost = np.full(2, 10.0)
    network.optimize()

    assert battery.outputs()["battery_energy_stored"].values[-1] == pytest.approx(0.0)
