"""Typed parts of a plan explanation: what the plan does in a period, and why.

Every part names elements and outputs as HAEO's sensors name them, and holds raw
numbers. Text is made only when an explanation is rendered.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Literal


class ReasonType(StrEnum):
    """The kinds of reason a plan explanation gives."""

    ENERGY_FLOW = "energy_flow"
    STORED_ENERGY = "stored_energy"
    LIMIT = "limit"
    BUFFER_LIMIT = "buffer_limit"
    POLICY_LIMIT = "policy_limit"
    UNUSED = "unused"
    SHORTFALL = "shortfall"


@dataclass(frozen=True, slots=True)
class ElementGroup:
    """Elements of one type shown as one, under ``name``, with their power added together.

    They are the elements of ``element_type`` that only produce, following a
    forecast, such as two solar arrays. The type's name stands for them in text.
    """

    name: str
    element_type: str
    elements: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TimeSpan:
    """A stretch of time. ``end`` is None when it lasts beyond the plan, and equals ``start`` for a moment."""

    start: datetime
    end: datetime | None


@dataclass(frozen=True, slots=True)
class PriceRange:
    """The lowest and highest price per kWh over the periods it holds in."""

    lowest: float
    highest: float


@dataclass(frozen=True, slots=True)
class LaterPower:
    """The power, in kW, that an output changes to, and when."""

    power: float
    span: TimeSpan


@dataclass(frozen=True, slots=True)
class Flow:
    """A power output that flows in the period, in kW.

    ``highest`` is the highest power until the end of the range, for a storage
    element whose power at least doubles by then.
    """

    output: str
    power: float
    highest: LaterPower | None = None


@dataclass(frozen=True, slots=True)
class LaterFlow:
    """A power output that does not flow in the period, and when it next does."""

    output: str
    span: TimeSpan


@dataclass(frozen=True, slots=True)
class PlanItem:
    """What the plan has an element do in the period.

    ``charge_level`` is the element's state of charge in percent at the start and
    end of the period, or None for an element without one. ``previous`` holds the
    outputs that flowed when the decision was last reported, empty when the element
    was idle, or None when its decision is unchanged. ``next_discharge`` is when a
    storage element next discharges, or None when it does in the period or not at all.
    ``away`` says that a vehicle is on a trip in the period, ``previous_away`` that it
    was when the decision was last reported, and ``next_away`` is the trip it leaves
    for before the end of the range.
    """

    element: str
    flows: tuple[Flow, ...]
    charge_level: tuple[float, float] | None = None
    previous: tuple[str, ...] | None = None
    next_discharge: LaterFlow | None = None
    away: bool = False
    previous_away: bool = False
    next_away: TimeSpan | None = None


@dataclass(frozen=True, slots=True)
class Limit:
    """A limit reached in the period, with the value of the output it limits."""

    element: str
    output: str
    limited: str
    value: float
    unit: str | None
    type: Literal[ReasonType.LIMIT] = field(default=ReasonType.LIMIT, init=False)


@dataclass(frozen=True, slots=True)
class BufferLimit:
    """A buffer that decides what the elements holding it do, and the state of charge it limits them to, in percent.

    ``charged`` and ``discharged`` are how many kWh more the ``storage`` elements
    charge and discharge until the end of the range than they would without the
    buffer, less where negative. ``span`` is when they reach the limit, or None
    when that is in the period.
    """

    element: str
    storage: tuple[str, ...]
    level: float
    charged: float
    discharged: float
    span: TimeSpan | None = None
    type: Literal[ReasonType.BUFFER_LIMIT] = field(default=ReasonType.BUFFER_LIMIT, init=False)


@dataclass(frozen=True, slots=True)
class PolicyLimit:
    """The policy rule that decides most of what the plan does, and its price per kWh.

    ``elements`` are the ones the rule names. ``energy`` is how many kWh more its
    targets take until the end of the range than without the rule, or its sources
    give where it has no targets, and less where negative. ``outputs`` are the
    power outputs the energy is part of. ``span`` is
    None for a price in the range, and else when the price holds.
    """

    element: str
    elements: tuple[str, ...]
    outputs: tuple[str, ...]
    energy: float
    price: PriceRange
    span: TimeSpan | None = None
    type: Literal[ReasonType.POLICY_LIMIT] = field(default=ReasonType.POLICY_LIMIT, init=False)


@dataclass(frozen=True, slots=True)
class ExpectedEnergy:
    """The energy a forecast expects over a stretch of the plan, in kWh.

    ``charged`` is how much of it charges the storage element, or None where the
    plan does not tell it apart from other energy.
    """

    span: TimeSpan
    energy: float
    charged: float | None = None


@dataclass(frozen=True, slots=True)
class EnergyFlow:
    """Energy from elements to elements, with what decides it.

    Several ``sources`` produce at once where the plan does not tell their energy
    apart. ``price`` is what a kWh costs delivered, or None for energy that is
    free, and ``value`` what a kWh sold earns. ``extra`` belongs to a flow the plan
    does not use: how much more it costs than the one it does, or for charging
    than the energy stored is worth. ``energy`` is the kWh a flow the plan uses
    brings to its destinations until the end of the range. ``expected`` belongs to
    a later flow: when it is, and the energy its sources are forecast to produce then.
    """

    sources: tuple[str, ...]
    destinations: tuple[str, ...]
    price: PriceRange | None = None
    value: PriceRange | None = None
    extra: PriceRange | None = None
    energy: float | None = None
    expected: ExpectedEnergy | None = None
    type: Literal[ReasonType.ENERGY_FLOW] = field(default=ReasonType.ENERGY_FLOW, init=False)


@dataclass(frozen=True, slots=True)
class LaterValue:
    """The value a stored kWh changes to, and when."""

    value: float
    span: TimeSpan


@dataclass(frozen=True, slots=True)
class StoredEnergy:
    """What a kWh kept in a storage element is worth now, and what it is worth next.

    ``later`` is its salvage value from the end of the plan when the value holds
    until then, or None when that is worth the same.
    """

    element: str
    value: float
    later: LaterValue | None
    type: Literal[ReasonType.STORED_ENERGY] = field(default=ReasonType.STORED_ENERGY, init=False)


@dataclass(frozen=True, slots=True)
class Unused:
    """Energy an element is forecast to produce that the plan does not use, in kWh."""

    element: str
    energy: float
    type: Literal[ReasonType.UNUSED] = field(default=ReasonType.UNUSED, init=False)


@dataclass(frozen=True, slots=True)
class Shortfall:
    """Energy an element gets less than it needs, in kWh."""

    element: str
    energy: float
    type: Literal[ReasonType.SHORTFALL] = field(default=ReasonType.SHORTFALL, init=False)


@dataclass(frozen=True, slots=True)
class Difference:
    """An input or charge level of a plan that differs from what the plan it revises had.

    ``input`` is the input's translation key, such as ``grid_price_source_target``,
    and ``item`` the name of the list item it belongs to, such as a policy rule.
    ``input`` is None for an element's power forecast or charge level now. ``span``
    is when the difference is, or None when it is now. Values are in ``unit``, or on
    and off without one.
    """

    element: str
    input: str | None
    value: float | bool
    planned: float | bool
    unit: str | None
    span: TimeSpan | None = None
    item: str | None = None


@dataclass(frozen=True, slots=True)
class PlanExplanation:
    """What the plan does in a period and why, with prices in ``unit`` per kWh.

    ``revises`` holds what differs from the last reported plan when this one
    revises it before the end of its range, empty when nothing differs that the
    text would show. It is None for a plan that revises none.
    """

    start: datetime
    end: datetime
    unit: str
    items: tuple[PlanItem, ...]
    reasons: tuple["Reason", ...]
    groups: tuple[ElementGroup, ...] = ()
    revises: tuple[Difference, ...] | None = None


def decimals(unit: str | None) -> int:
    """Return how many decimals a value in a unit is shown with: none for percent, three for a price."""
    if unit == "%":
        return 0
    if unit is not None and unit.endswith("/kWh"):
        return 3
    return 1


type Reason = EnergyFlow | StoredEnergy | Limit | BufferLimit | PolicyLimit | Unused | Shortfall
