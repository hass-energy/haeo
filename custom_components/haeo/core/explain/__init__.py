"""Explain a solved plan: what it does in a period and why, and what differs from a plan it revises.

The explanation is typed data, rendered as text from translations.
"""

from .analysis import Decision, Outputs, decision, explain, participant_name
from .buffers import buffer_limits
from .policies import policy_limit
from .render import ExplanationNames, TextFormat, render_plan, render_reasons
from .revision import PlanInputs, plan_inputs, revision
from .types import (
    BufferLimit,
    Difference,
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
    PolicyLimit,
    PriceRange,
    Reason,
    ReasonType,
    Shortfall,
    StoredEnergy,
    TimeSpan,
    Unused,
)

__all__ = [
    "BufferLimit",
    "Decision",
    "Difference",
    "ElementGroup",
    "EnergyFlow",
    "ExpectedEnergy",
    "ExplanationNames",
    "Flow",
    "LaterFlow",
    "LaterPower",
    "LaterValue",
    "Limit",
    "Outputs",
    "PlanExplanation",
    "PlanInputs",
    "PlanItem",
    "PolicyLimit",
    "PriceRange",
    "Reason",
    "ReasonType",
    "Shortfall",
    "StoredEnergy",
    "TextFormat",
    "TimeSpan",
    "Unused",
    "buffer_limits",
    "decision",
    "explain",
    "participant_name",
    "plan_inputs",
    "policy_limit",
    "render_plan",
    "render_reasons",
    "revision",
]
