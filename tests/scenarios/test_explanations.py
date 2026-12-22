"""Check the plan explanation of every period of every scenario against the plan it explains."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
import itertools
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from custom_components.haeo.core.adapters.network_builder import build_network
from custom_components.haeo.core.adapters.registry import ELEMENT_TYPES
from custom_components.haeo.core.const import CONF_RELAX_INFEASIBLE, HUB_SECTION_ADVANCED
from custom_components.haeo.core.data.loader.config_loader import load_element_configs
from custom_components.haeo.core.data.loader.extractors.utils.parse_datetime import parse_datetime_to_timestamp
from custom_components.haeo.core.explain import (
    EnergyFlow,
    ExplanationNames,
    Limit,
    Outputs,
    PlanExplanation,
    StoredEnergy,
    TextFormat,
    decision,
    explain,
    plan_inputs,
    render_plan,
    render_reasons,
    revision,
)
from custom_components.haeo.core.explain.analysis import PRICE_TOLERANCE
from custom_components.haeo.core.schema.elements import ElementConfigData, ElementConfigSchema
from custom_components.haeo.core.schema.elements.conformance import is_element_config_schema
from tools.diag.cli import (
    DiagnosticsData,
    DiagnosticsStateProvider,
    _preset_timeline,
    migrate_participants_for_diag,
    normalize_participant_config_for_diag,
)

_SCENARIOS = sorted(path for path in Path(__file__).parent.glob("scenario*/") if (path / "config.json").exists())
_TRANSLATIONS = json.loads(
    (Path(__file__).parents[2] / "custom_components" / "haeo" / "translations" / "en.json").read_text()
)
_NAMES = ExplanationNames(
    common=_TRANSLATIONS["common"],
    sensor_names={key: value["name"] for key, value in _TRANSLATIONS["entity"]["sensor"].items()},
    input_names={
        key: value["name"]
        for platform in ("number", "switch")
        for key, value in _TRANSLATIONS["entity"][platform].items()
    },
    element_types={key: value["entry_type"] for key, value in _TRANSLATIONS["config_subentries"].items()},
)


@dataclass(frozen=True, slots=True)
class _Solved:
    """A scenario's plan explained in each period, with what it was solved from."""

    explanations: list[PlanExplanation]
    time_zone: ZoneInfo
    outputs: Outputs
    participants: Mapping[str, ElementConfigData]
    times: tuple[float, ...]


def _solved(scenario: Path) -> _Solved:
    """Solve a scenario as the diag tool does and explain each period, each after the one before."""
    diagnostics = DiagnosticsData.from_split_files(scenario)
    config, environment = diagnostics.config, diagnostics.environment
    time_zone_name, start, horizon_start = (
        environment["timezone"],
        environment["optimization_start_time"],
        environment.get("horizon_start"),
    )
    assert isinstance(time_zone_name, str)
    assert isinstance(start, str)
    time_zone = ZoneInfo(time_zone_name)
    recorded = environment.get("forecast_timestamps")
    if isinstance(recorded, list):
        # A horizon entity is reproduced only by the boundaries it gave
        times = tuple(float(value) for value in recorded if isinstance(value, int | float))
        periods = [round(end - begin) for begin, end in itertools.pairwise(times)]
    else:
        periods, times = _preset_timeline(
            config,
            None,
            datetime.fromisoformat(horizon_start) if isinstance(horizon_start, str) else None,
            parse_datetime_to_timestamp(start, time_zone),
        )
    raw_participants = config["participants"]
    assert isinstance(raw_participants, dict)
    normalized: dict[str, dict[str, object]] = {}
    for name, element_config in raw_participants.items():
        assert isinstance(element_config, dict)
        normalized[name] = normalize_participant_config_for_diag(dict(element_config))
    participants: dict[str, ElementConfigSchema] = {}
    for name, element_config in migrate_participants_for_diag(config, normalized).items():
        assert is_element_config_schema(element_config)
        participants[name] = element_config
    loaded = load_element_configs(participants, DiagnosticsStateProvider(diagnostics.inputs, time_zone), times)
    advanced = config.get(HUB_SECTION_ADVANCED)
    relax_infeasible = isinstance(advanced, dict) and advanced.get(CONF_RELAX_INFEASIBLE) is True
    network = build_network("scenario", loaded, periods, relax_infeasible=relax_infeasible)
    network.optimize()
    model_outputs = {name: element.outputs() for name, element in network.elements.items()}
    outputs = {
        name: ELEMENT_TYPES[element_config["element_type"]].outputs(
            name=name, model_outputs=model_outputs, config=element_config, periods=network.periods
        )
        for name, element_config in loaded.items()
    }
    explanations: list[PlanExplanation] = []
    for period in range(len(times) - 1):
        previous = decision(explanations[-1]) if explanations else None
        explanations.append(explain(network, outputs, loaded, times, "$", period=period, previous=previous))
    return _Solved(explanations, time_zone, outputs, loaded, tuple(times))


def _limited(explanation: PlanExplanation) -> bool:
    """Return whether an explanation lists a limit, on a flow or an element."""
    return any(isinstance(reason, Limit) or getattr(reason, "limits", ()) for reason in explanation.reasons)


def _flow_errors(explanation: PlanExplanation, covered: list[PlanExplanation]) -> list[str]:
    """Return how the flows of an explanation disagree with a plan that costs least.

    Energy the plan pays for costs no more than the cheapest source it does not
    use, energy it stores costs no more than it is worth, and energy it sells
    earns no less than it costs. Where one does not hold, a limit does, which the
    explanation of a period of the range must list. ``covered`` holds the
    explanations of the range's periods.
    """
    values: dict[str, list[float]] = {}
    for reason in (reason for period in covered for reason in period.reasons if isinstance(reason, StoredEnergy)):
        values.setdefault(reason.element, []).append(reason.value)
    limited = any(_limited(period) for period in covered)
    errors: list[str] = []
    for flow in (reason for reason in explanation.reasons if isinstance(reason, EnergyFlow)):
        name = f"{flow.sources} to {flow.destinations}"
        if not (flow.price or flow.value or flow.extra or flow.expected) and set(flow.sources) != {"Solar"}:
            errors.append(f"{name} has no price")
        if flow.extra is not None and flow.extra.lowest < -PRICE_TOLERANCE and not limited:
            errors.append(f"{name} is not used though it costs less, without a limit listed")
        if flow.price is not None:
            errors.extend(
                f"{name} costs {flow.price.highest}, more than it is worth stored"
                for destination in flow.destinations
                if destination in values and flow.price.highest > max(values[destination]) + PRICE_TOLERANCE
            )
            if flow.value is not None and flow.value.highest < flow.price.lowest - PRICE_TOLERANCE:
                errors.append(f"{name} earns less than it costs")
    return errors


def _next_discharge(explanations: list[PlanExplanation], period: int, element: str) -> datetime | None:
    """Return when the plan next discharges an element, or None when it does in the period or not at all."""
    discharging = [
        any(owner == element and output.endswith("power_discharge") for owner, output in decision(explanation))
        for explanation in explanations[period:]
    ]
    return None if discharging[0] or True not in discharging else explanations[period + discharging.index(True)].start


@pytest.mark.scenario
@pytest.mark.timeout(60)
@pytest.mark.parametrize("scenario", _SCENARIOS, ids=[scenario.name for scenario in _SCENARIOS])
def test_explanations_agree_with_plan(scenario: Path) -> None:
    """Every period's flows are the cheapest or held by a limit, and its next discharge is when the plan has it."""
    solved = _solved(scenario)
    explanations, text_format = solved.explanations, TextFormat(solved.time_zone)

    errors: list[str] = []
    for period, explanation in enumerate(explanations):
        render_plan(explanation, _NAMES, text_format)
        assert render_reasons(explanation, _NAMES, text_format) is not None
        covered = [other for other in explanations[period:] if other.start < explanation.end]
        errors.extend(f"period {period}: {error}" for error in _flow_errors(explanation, covered))
        errors.extend(
            f"period {period}: {item.element} next discharges at {expected}, not {item.next_discharge}"
            for item in explanation.items
            if item.charge_level is not None
            and (expected := _next_discharge(explanations, period, item.element))
            != (item.next_discharge and item.next_discharge.span.start)
        )

    assert errors == []


@pytest.mark.scenario
@pytest.mark.timeout(60)
@pytest.mark.parametrize("scenario", _SCENARIOS, ids=[scenario.name for scenario in _SCENARIOS])
def test_plan_revised_with_its_own_inputs_differs_in_nothing(scenario: Path) -> None:
    """Every input of every element type compares equal to itself, so a revision shows only what changed."""
    solved = _solved(scenario)
    inputs = plan_inputs(solved.explanations[0], solved.outputs, solved.participants, solved.times)

    revised = revision(inputs, inputs)

    assert revised == ()
    assert inputs.inputs
