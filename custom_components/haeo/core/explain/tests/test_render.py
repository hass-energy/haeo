"""Tests for rendering a plan explanation as text."""

from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

import pytest

from custom_components.haeo.core.explain import (
    BufferLimit,
    Difference,
    ElementGroup,
    EnergyFlow,
    ExpectedEnergy,
    ExplanationNames,
    Flow,
    LaterFlow,
    LaterPower,
    LaterValue,
    Limit,
    PlanExplanation,
    PlanItem,
    PolicyLimit,
    PriceRange,
    Reason,
    Shortfall,
    StoredEnergy,
    TextFormat,
    TimeSpan,
    Unused,
    render_plan,
    render_reasons,
)

_TRANSLATIONS = json.loads((Path(__file__).parents[3] / "translations" / "en.json").read_text())
_NAMES = ExplanationNames(
    common=_TRANSLATIONS["common"],
    input_names={
        key: value["name"]
        for platform in ("number", "switch")
        for key, value in _TRANSLATIONS["entity"][platform].items()
    },
    element_types={key: value["entry_type"] for key, value in _TRANSLATIONS["config_subentries"].items()},
)

_FORMAT = TextFormat(UTC)
_START = datetime(2026, 1, 1, 19, 30, tzinfo=UTC)
_END = _START + timedelta(minutes=30)


def _span(start: float, end: float | None = None) -> TimeSpan:
    """Return the time between two hours after the plan starts."""
    return TimeSpan(_START + timedelta(hours=start), None if end is None else _START + timedelta(hours=end))


def _explanation(
    items: tuple[PlanItem, ...] = (),
    reasons: tuple[Reason, ...] = (),
    revises: tuple[Difference, ...] | None = None,
) -> PlanExplanation:
    return PlanExplanation(start=_START, end=_END, unit="€", items=items, reasons=reasons, revises=revises)


_DISCHARGING = PlanItem("Battery", (Flow("battery_power_discharge", 4.2),), (60.0, 55.0))
_LOAD = PlanItem("Load", (Flow("load_power", 0.5),))


@pytest.mark.parametrize(
    ("items", "expected"),
    [
        pytest.param((_DISCHARGING, _LOAD), "Battery: discharging 4.2 kW (60% → 55%) | Load: 0.5 kW", id="flows"),
        pytest.param(
            (
                PlanItem(
                    "Battery",
                    (),
                    (50.2, 50.0),
                    next_discharge=LaterFlow("battery_power_discharge", _span(14.5, 16)),
                ),
            ),
            "Battery: idle (50%), [Fri 10:00-11:30] discharging",
            id="idle_battery_with_its_next_discharge",
        ),
        pytest.param(
            (
                PlanItem(
                    "Battery",
                    (Flow("battery_power_discharge", 0.4, LaterPower(19.2, _span(0.25, 0.5))),),
                    (100.0, 38.0),
                    previous=(),
                ),
            ),
            "Battery: idle → discharging 0.4 kW (100% → 38%), [19:45-20:00] 19.2 kW",
            id="highest_power_with_its_time",
        ),
        pytest.param(
            (
                PlanItem(
                    "Car",
                    (Flow("ev_power_charge", 1.0, LaterPower(3.0, _span(0.25, 0.5))), Flow("ev_power_discharge", 0.5)),
                    (50.0, 55.0),
                ),
            ),
            "Car: charging 1.0 kW, discharging 0.5 kW (50% → 55%), [19:45-20:00] charging 3.0 kW",
            id="highest_power_of_one_of_two_flows",
        ),
        pytest.param(
            (
                PlanItem("Car", (), (75.0, 45.0), previous=("ev_power_charge",), away=True),
                PlanItem("Van", (), (45.0, 45.0), away=True),
                PlanItem("Bus", (Flow("ev_power_charge", 7.0),), (45.0, 60.0), previous=(), previous_away=True),
                PlanItem("Bike", (), (60.0, 50.0), next_away=_span(0.25, 4)),
            ),
            "Car: charging → away (75% → 45%) | Van: away (45%) | Bus: away → charging 7.0 kW (45% → 60%)"
            " | Bike: (60% → 50%), [19:45-23:30] away",
            id="vehicles_on_a_trip",
        ),
        pytest.param(
            (
                PlanItem("Battery", (Flow("battery_power_charge", 3.0),), (40.0, 45.0), previous=()),
                PlanItem("Grid", (Flow("grid_power_import", 3.0),), previous=("grid_power_export",)),
            ),
            "Battery: idle → charging 3.0 kW (40% → 45%) | Grid: exporting → importing 3.0 kW",
            id="changed_decision",
        ),
        pytest.param(
            (
                PlanItem("Grid", (), previous=("grid_power_import",)),
                PlanItem("Solar", (), previous=("solar_power",)),
                PlanItem("Car", (), (75.0, 45.0), previous=("ev_power_charge",)),
            ),
            "Grid: importing → idle | Solar: idle | Car: charging → idle (75% → 45%)",
            id="stopped_flows",
        ),
        pytest.param((PlanItem("Car", (), (40.0, 45.0)),), "Car: (40% → 45%)", id="level_changes_without_flow"),
        pytest.param((PlanItem("Battery", (), (10.6, 11.4)),), "Battery: idle (11%)", id="a_change_that_shows_none"),
    ],
)
def test_render_plan(items: tuple[PlanItem, ...], expected: str) -> None:
    """Each element shows what it does, what it did before an arrow, and what comes later after its time."""
    assert render_plan(_explanation(items), _NAMES, _FORMAT) == f"Plan [19:30-20:00] {expected}"


_GRID_TO_LOAD = EnergyFlow(("Grid",), ("Load",), price=PriceRange(0.2104, 0.2996))
_SOLAR_TO_LOAD = EnergyFlow(("Solar",), ("Battery", "Load"), energy=31.9)


@pytest.mark.parametrize(
    ("reasons", "expected"),
    [
        pytest.param(
            (
                _GRID_TO_LOAD,
                EnergyFlow(("Battery",), ("Load",), extra=PriceRange(0.020, 0.070)),
                EnergyFlow(("Grid",), ("Battery",), extra=PriceRange(-0.0001, 0.0001)),
                StoredEnergy("Battery", 0.310, LaterValue(0.280, _span(4, 5))),
            ),
            "Grid → Load: price 0.210~0.300 €/kWh | Battery → Load: +0.020~0.070 €/kWh"
            " | Grid → Battery: +0.000 €/kWh | Battery: value 0.310 €/kWh, [23:30-Fri 00:30] 0.280 €/kWh",
            id="prices_with_what_other_options_cost_more",
        ),
        pytest.param(
            (
                EnergyFlow(("Car",), ("Load",), extra=PriceRange(-0.007, 0.002)),
                EnergyFlow(("Battery",), ("Load",), extra=PriceRange(-0.007, -0.002)),
            ),
            "Car → Load: -0.007~+0.002 €/kWh | Battery → Load: -0.007~-0.002 €/kWh",
            id="an_option_that_costs_less",
        ),
        pytest.param(
            (
                EnergyFlow(("Battery",), ("Grid",), price=PriceRange(0.1, 0.1), value=PriceRange(0.108, 0.108)),
                StoredEnergy("Battery", 0.09, LaterValue(0.05, _span(4.5))),
            ),
            "Battery → Grid: price 0.100 €/kWh, value 0.108 €/kWh"
            " | Battery: value 0.090 €/kWh, [Fri 00:00+] 0.050 €/kWh",
            id="sold_with_the_value_after_the_plan",
        ),
        pytest.param(
            (
                EnergyFlow(("Solar", "Battery"), ("Load",), price=PriceRange(0.2, 0.2)),
                EnergyFlow(("Solar",), ("Battery",), expected=ExpectedEnergy(_span(12.5, 18.5), 22.04, 15.0)),
                EnergyFlow(("Solar",), ("Car",), expected=ExpectedEnergy(_span(12.5, 18.5), 22.04)),
                StoredEnergy("Battery", 0.05, None),
            ),
            "(Solar + Battery) → Load: price 0.200 €/kWh | Solar → Battery: [Fri 08:00-14:00] charging 15.0 kWh,"
            " forecast 22.0 kWh | Solar → Car: [Fri 08:00-14:00] forecast 22.0 kWh | Battery: value 0.050 €/kWh",
            id="sources_together_and_solar_later",
        ),
        pytest.param(
            (_SOLAR_TO_LOAD, Unused("Solar", 3.2), StoredEnergy("Battery", 0.0, None)),
            "Solar → (Battery + Load): 31.9 kWh | Solar: unused 3.2 kWh | Battery: value 0.000 €/kWh",
            id="unused_beside_what_is_used",
        ),
        pytest.param(
            (EnergyFlow(("Solar", "Battery"), ("Load",), energy=4.0), Unused("Solar", 3.2)),
            "(Solar + Battery) → Load | Solar: unused 3.2 kWh",
            id="unused_beside_energy_of_more_than_one_source",
        ),
        pytest.param((_SOLAR_TO_LOAD,), "Solar → (Battery + Load)", id="a_flow_without_details"),
        pytest.param(
            (Unused("Solar", 3.2), Shortfall("Car", 1.25)),
            "Solar: unused 3.2 kWh | Car: shortfall 1.2 kWh",
            id="unused_without_a_flow_and_a_shortfall",
        ),
        pytest.param(
            (
                _GRID_TO_LOAD,
                StoredEnergy("Battery", 0.2, None),
                Limit("Battery", "battery_soc_min", "battery_state_of_charge", 10.0, "%"),
                Limit("Battery", "battery_power_max_discharge_price", "battery_power_discharge", 4.2, "kW"),
                Limit("Grid", "grid_power_max_import_price", "grid_power_import", 5, "kW"),
            ),
            "Grid → Load: price 0.210~0.300 €/kWh | Battery: value 0.200 €/kWh, limit 10%, limit 4.2 kW"
            " | Grid: limit 5.0 kW",
            id="limits_on_their_elements",
        ),
        pytest.param(
            (
                BufferLimit("Backup", ("Battery",), 40.7, 3.56, 0.0, _span(10.5, 10.5)),
                BufferLimit("Outage", ("Battery",), 38.7, 1.0, -2.0),
                BufferLimit("Room", ("Battery",), 90.0, 0.0, 0.0),
            ),
            "Backup: charging 3.6 kWh more, [Fri 06:00] limit 41%"
            " | Outage: charging 1.0 kWh more, discharging 2.0 kWh less, limit 39% | Room: limit 90%",
            id="buffers_with_what_they_change",
        ),
        pytest.param(
            (
                PolicyLimit("Wear", ("Battery",), ("battery_power_discharge",), -2.44, PriceRange(0.02, 0.02)),
                PolicyLimit(
                    "Storage",
                    ("Battery", "Car"),
                    ("battery_power_charge", "ev_power_charge"),
                    1.0,
                    PriceRange(-0.01, 0.0),
                ),
                PolicyLimit("Mixed", ("Load",), ("load_power", "battery_power_charge"), 1.0, PriceRange(0.1, 0.1)),
                PolicyLimit("Peak", ("Grid",), ("grid_power_export",), 0.0, PriceRange(0.3, 0.3), _span(10.5, 11.5)),
            ),
            "Wear: discharging 2.4 kWh less, price 0.020 €/kWh"
            " | Storage: charging 1.0 kWh more, price -0.010~0.000 €/kWh"
            " | Mixed: 1.0 kWh more, price 0.100 €/kWh"
            " | Peak: [Fri 06:00-07:00] price 0.300 €/kWh",
            id="rules_with_what_they_change",
        ),
    ],
)
def test_render_reasons(reasons: tuple[Reason, ...], expected: str) -> None:
    """Each flow and element shows once, with its details after it."""
    assert render_reasons(_explanation(reasons=reasons), _NAMES, _FORMAT) == f"Reason [19:30-20:00] {expected}"


def test_reasons_follow_the_order_of_the_plan() -> None:
    """All reasons about an element come together where the plan has it, and those about none it has come last.

    A buffer and a policy rule come before the other reasons there.
    """
    explanation = _explanation(
        (_DISCHARGING, PlanItem("Grid", (Flow("grid_power_import", 1.0),)), _LOAD),
        (
            _GRID_TO_LOAD,
            EnergyFlow(("Battery",), ("Load",), price=PriceRange(0.2, 0.2)),
            Limit("Inverter", "inverter_max_power", "inverter_power", 5.0, "kW"),
            Shortfall("Load", 1.0),
            EnergyFlow(("Grid",), ("Battery",), extra=PriceRange(0.1, 0.1)),
            StoredEnergy("Battery", 0.2, None),
            BufferLimit("Backup", ("Battery",), 50.0, 0.0, -1.0),
            PolicyLimit("Import", ("Grid",), ("grid_power_import",), 0.0, PriceRange(0.1, 0.1)),
        ),
    )

    assert render_reasons(explanation, _NAMES, _FORMAT) == (
        "Reason [19:30-20:00] Backup: discharging 1.0 kWh less, limit 50% | Battery → Load: price 0.200 €/kWh"
        " | Grid → Battery: +0.100 €/kWh"
        " | Battery: value 0.200 €/kWh | Import: price 0.100 €/kWh"
        " | Grid → Load: price 0.210~0.300 €/kWh | Load: shortfall 1.0 kWh"
        " | Inverter: limit 5.0 kW"
    )


def test_a_plan_without_reasons_has_no_reason_line() -> None:
    """An explanation without reasons gives no line for them."""
    assert render_reasons(_explanation((_LOAD,)), _NAMES, _FORMAT) is None


@pytest.mark.parametrize(
    ("revises", "expected"),
    [
        pytest.param(
            (Difference("Load", None, 0.5, 0.4, "kW"), Difference("Battery", None, 60.0, 62.0, "%")),
            "Battery: discharging 4.2 kW (60% → 55%), planned 62% | Load: 0.5 kW, planned 0.4 kW",
            id="beside_the_value_it_replaces",
        ),
        pytest.param(
            (
                Difference("Load", None, 0.9, 0.4, "kW"),
                Difference("Load", "load_curtailment", value=True, planned=False, unit=None),
                Difference("Grid", "grid_price_source_target", 0.4228, 0.2228, "€/kWh", _span(11.5, 12.5)),
                Difference("Policies", "policy_price", 0.02, 0.0, "€/kWh", _span(1, 1), item="Night export"),
            ),
            "Battery: discharging 4.2 kW (60% → 55%)"
            " | Load: 0.5 kW, forecast 0.9 kW, planned 0.4 kW, Shedding on, planned off"
            " | Grid: [Fri 07:00-08:00] Import price 0.423 €/kWh, planned 0.223 €/kWh"
            " | Policies: [20:30] Night export price 0.020 €/kWh, planned 0.000 €/kWh",
            id="with_its_name_where_the_plan_does_not_show_it",
        ),
        pytest.param((), "Battery: discharging 4.2 kW (60% → 55%) | Load: 0.5 kW", id="nothing_differs"),
    ],
)
def test_render_revision(revises: tuple[Difference, ...], expected: str) -> None:
    """A plan that revises another is a revision, with what was planned for each value that differs."""
    explanation = _explanation((_DISCHARGING, _LOAD), revises=revises)

    assert render_plan(explanation, _NAMES, _FORMAT) == f"Revision [19:30-20:00] {expected}"


def test_a_group_shows_under_the_name_of_its_type() -> None:
    """Elements shown as one show as their type in every part of both lines."""
    explanation = replace(
        _explanation(
            (PlanItem("South, West", (Flow("solar_power", 0.3),)),),
            (EnergyFlow(("South, West",), ("Load",), energy=1.0), Unused("South, West", 2.0)),
            (Difference("South, West", None, 0.3, 0.5, "kW"),),
        ),
        groups=(ElementGroup("South, West", "solar", ("South", "West")),),
    )

    assert render_plan(explanation, _NAMES, _FORMAT) == "Revision [19:30-20:00] Solar: 0.3 kW, planned 0.5 kW"
    assert (
        render_reasons(explanation, _NAMES, _FORMAT)
        == "Reason [19:30-20:00] Solar → Load: 1.0 kWh | Solar: unused 2.0 kWh"
    )


def test_translations_change_only_the_words() -> None:
    """Another language replaces each word where it stands, and changes no sign, order or number."""
    dutch: Mapping[str, str] = {
        "explain_plan": "Plan",
        "explain_reason": "Reden",
        "explain_idle": "inactief",
        "explain_price": "prijs",
        "explain_value": "waarde",
        "explain_weekday_5": "vr",
        "plan_battery_power_discharge": "ontladen",
    }
    names = replace(_NAMES, common=dutch)
    later = LaterFlow("battery_power_discharge", _span(14.5, 16))
    explanation = _explanation(
        (PlanItem("Accu", (), (20.0, 20.0), next_discharge=later),),
        (EnergyFlow(("Net",), ("Huis",), price=PriceRange(0.2, 0.3)), StoredEnergy("Accu", 0.25, None)),
    )

    assert render_plan(explanation, names, _FORMAT) == (
        "Plan [19:30-20:00] Accu: inactief (20%), [vr 10:00-11:30] ontladen"
    )
    assert render_reasons(explanation, names, _FORMAT) == (
        "Reden [19:30-20:00] Accu: waarde 0.250 €/kWh | Net → Huis: prijs 0.200~0.300 €/kWh"
    )


@pytest.mark.parametrize(
    ("text_format", "expected"),
    [
        pytest.param(
            TextFormat(UTC, decimal_sign=","),
            "Plan [19:30-20:00] Battery: idle (50%), [Fri 11:30-12:30] discharging | Load: 0,5 kW",
            id="decimal_comma",
        ),
        pytest.param(
            TextFormat(UTC, twelve_hours=True),
            "Plan [7:30 PM-8:00 PM] Battery: idle (50%), [Fri 11:30 AM-12:30 PM] discharging | Load: 0.5 kW",
            id="twelve_hours",
        ),
    ],
)
def test_numbers_and_times_follow_the_format(text_format: TextFormat, expected: str) -> None:
    """Numbers show the format's decimal sign, and times its clock."""
    later = LaterFlow("battery_power_discharge", _span(16, 17))
    explanation = _explanation(
        (PlanItem("Battery", (), (50.0, 50.0), next_discharge=later), _LOAD),
        (EnergyFlow(("Battery",), ("Load",), extra=PriceRange(0.098, 0.156)),),
    )

    assert render_plan(explanation, _NAMES, text_format) == expected
    sign = text_format.decimal_sign
    reasons = render_reasons(explanation, _NAMES, text_format)
    assert reasons is not None
    assert reasons.endswith(f"Battery → Load: +0{sign}098~0{sign}156 €/kWh")
