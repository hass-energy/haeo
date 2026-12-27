"""Find the policy rule that decides most of what a plan does."""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from custom_components.haeo.core.model import OutputData, OutputType
from custom_components.haeo.core.model.elements.policy_pricing import PolicyPricing
from custom_components.haeo.core.model.network import Network
from custom_components.haeo.core.schema.elements import ElementConfigData
from custom_components.haeo.core.schema.elements.policy import PolicyRuleData, is_policy_config_data

from .analysis import ENERGY_THRESHOLD, moment
from .buffers import SAVING_THRESHOLD
from .types import PlanExplanation, PolicyLimit, PriceRange, TimeSpan


def policy_limit[DeviceName: str, OutputName: str](
    network: Network,
    element_outputs: Mapping[str, Mapping[DeviceName, Mapping[OutputName, OutputData]]],
    participants: Mapping[str, ElementConfigData],
    times: Sequence[float],
    explanation: PlanExplanation,
    *,
    period: int = 0,
) -> Callable[[], PolicyLimit | None]:
    """Look for the rule without which the plan would save most by doing something else in an explanation's range.

    Several rules can change the same plan, and the one that saves most is the
    one that decides it. ``period`` is the one the explanation starts in. The
    function returned solves the plan without each rule, and gives None when no
    rule changes the plan. The network is only read before it is returned.
    """
    pricing: dict[int, list[PolicyPricing]] = {}
    for element in network.elements.values():
        if isinstance(element, PolicyPricing) and np.any(element.price[period:]):
            pricing.setdefault(element.rule, []).append(element)
    if not pricing:
        return lambda: None
    rules = [rule for config in participants.values() if is_policy_config_data(config) for rule in config["rules"]]
    end = next(at for at, time in enumerate(times) if moment(time) == explanation.end)
    groups = {member: group.name for group in explanation.groups for member in group.elements}
    candidates = [
        (
            network.plan_without_prices(elements, measured, period, end, side=side),
            PolicyLimit(
                rule["name"],
                tuple(
                    dict.fromkeys(groups.get(name, name) for name in (*rule.get("source", []), *rule.get("target", [])))
                ),
                tuple(_power_outputs(element_outputs, measured, direction)),
                0.0,
                *_price(elements[0].price, times, period, end),
            ),
        )
        for index, elements in pricing.items()
        for rule in (rules[index],)
        for measured, side, direction in (_measured(rule),)
    ]

    def find() -> PolicyLimit | None:
        changes = [
            (without, rule)
            for compare, rule in candidates
            if (without := compare()) is not None and without.saving >= SAVING_THRESHOLD
        ]
        if not changes:
            return None
        without, rule = max(changes, key=lambda change: change[0].saving)
        more = without.planned - without.otherwise
        return replace(rule, energy=more if abs(more) >= ENERGY_THRESHOLD else 0.0)

    return find


def _measured(rule: PolicyRuleData) -> tuple[list[str], Literal["source", "target"], str]:
    """Return the elements whose energy shows what a rule changes, their side of it, and their power's direction.

    They are the rule's targets, or its sources where any element can be the target.
    """
    if targets := rule.get("target", []):
        return targets, "target", "-"
    return rule.get("source", []), "source", "+"


def _price(
    prices: NDArray[np.float64], times: Sequence[float], start: int, end: int
) -> tuple[PriceRange, TimeSpan | None]:
    """Return a rule's price in a range of periods, or where it has none there, its next price and when that holds."""
    span = None
    if not np.any(prices[start:end]):
        start = end + int(np.flatnonzero(prices[end:])[0])
        end = next((at for at in range(start, len(prices)) if not prices[at]), len(prices))
        span = TimeSpan(moment(times[start]), moment(times[end]) if end < len(prices) else None)
    return PriceRange(float(prices[start:end].min()), float(prices[start:end].max())), span


def _power_outputs[DeviceName: str, OutputName: str](
    element_outputs: Mapping[str, Mapping[DeviceName, Mapping[OutputName, OutputData]]],
    elements: Iterable[str],
    direction: str,
) -> Iterable[str]:
    """Return the outputs with the power of elements in a direction."""
    return (
        str(name)
        for element in elements
        for device in element_outputs.get(element, {}).values()
        for name, data in device.items()
        if data.type == OutputType.POWER and data.direction == direction
    )
