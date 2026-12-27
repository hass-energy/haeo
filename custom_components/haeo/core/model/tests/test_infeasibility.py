"""Tests for naming and listing the rows of an infeasible model."""

import numpy as np
import pytest

from custom_components.haeo.core.model.infeasibility import (
    MAX_LISTED_ROWS,
    RowLabel,
    conflicting_rows,
    listing,
    row_labels,
)
from custom_components.haeo.core.model.linear import INF
from custom_components.haeo.core.model.network import SolveOptions
from custom_components.haeo.core.model.solver import Solver


def test_row_labels_give_periods_to_whole_blocks_and_mark_balance_rows() -> None:
    """Rows keep their constraint's name, get a period in whole-horizon blocks, and only balance rows are marked."""
    labels = row_labels(
        {
            "battery:charge": {"power_limit_power_limit": np.array([0, 1, 2, 3], dtype=np.int32)},
            "battery": {
                "energy": np.array([4, 5, 6], dtype=np.int32),
                "element_power_balance": np.array([7, 8, 9, 10], dtype=np.int32),
                "battery_soc_max": np.array([11, 12], dtype=np.int32),
            },
        },
        n_periods=2,
        balance_rows={7, 8},
    )

    assert labels == {
        0: RowLabel("battery:charge", "power_limit_power_limit", 0),
        1: RowLabel("battery:charge", "power_limit_power_limit", 1),
        2: RowLabel("battery:charge", "power_limit_power_limit", 0),
        3: RowLabel("battery:charge", "power_limit_power_limit", 1),
        4: RowLabel("battery", "energy", None),
        5: RowLabel("battery", "energy", None),
        6: RowLabel("battery", "energy", None),
        7: RowLabel("battery", "element_power_balance", 0, balance=True),
        8: RowLabel("battery", "element_power_balance", 1, balance=True),
        9: RowLabel("battery", "element_power_balance", 0),
        10: RowLabel("battery", "element_power_balance", 1),
        11: RowLabel("battery", "battery_soc_max", 0),
        12: RowLabel("battery", "battery_soc_max", 1),
    }


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        pytest.param(2, "row0, row1", id="short"),
        pytest.param(MAX_LISTED_ROWS, ", ".join(f"row{i}" for i in range(MAX_LISTED_ROWS)), id="at_the_limit"),
        pytest.param(
            MAX_LISTED_ROWS + 3,
            ", ".join(f"row{i}" for i in range(MAX_LISTED_ROWS)) + ", and 3 more",
            id="past_the_limit",
        ),
    ],
)
def test_listing_counts_the_rows_past_the_limit(count: int, expected: str) -> None:
    """A listing names its first rows and counts the rest."""
    assert listing(f"row{i}" for i in range(count)) == expected


_LABELS = {row: RowLabel(name, "row", None) for row, name in enumerate(("low", "high", "sum", "other"))}


def _solver(low: float, high: float) -> Solver:
    """Return a solved model where one variable is at least ``low`` and at most ``high``, beside rows that hold."""
    solver = Solver()
    solver.setOptionValue("output_flag", False)  # HiGHS takes the value by position
    SolveOptions().apply(solver)
    solver.add_variables(2, name="x")
    solver.addRows(
        4,
        np.array([low, -INF, 0.0, 0.0]),
        np.array([INF, high, 10.0, 5.0]),
        5,
        np.array([0, 1, 2, 4], dtype=np.int32),
        np.array([0, 0, 0, 1, 1], dtype=np.int32),
        np.ones(5),
    )
    solver.run()
    return solver


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [
        pytest.param(3.0, 2.0, {"low", "high"}, id="only_the_rows_that_conflict"),
        pytest.param(3.0, -1.0, {"high"}, id="a_row_that_conflicts_without_the_others"),
        pytest.param(1.0 + 1e-8, 1.0, {"low", "high"}, id="as_strict_as_the_plan"),
        pytest.param(1.0, 2.0, set(), id="no_conflict"),
    ],
)
def test_conflicting_rows_are_the_ones_that_cannot_hold_together(low: float, high: float, expected: set[str]) -> None:
    """Rows that hold beside the conflict are not named, and a model that can be solved has none."""
    assert {row.element for row in conflicting_rows(_solver(low, high), _LABELS)} == expected


def test_search_for_conflicting_rows_stops_at_the_time_limit() -> None:
    """A search that runs out of time names no rows."""
    solver = _solver(3.0, 2.0)
    solver.time_limit = 0.0

    assert conflicting_rows(solver, _LABELS) == ()
