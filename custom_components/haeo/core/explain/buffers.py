"""Find the buffers that make batteries hold energy, or keep space, the plan would otherwise use."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import replace
from functools import partial
from typing import Final

import numpy as np

from custom_components.haeo.core.model.elements.buffer import Buffer
from custom_components.haeo.core.model.network import Network, PlanWithout

from .analysis import ENERGY_THRESHOLD, LIMIT_THRESHOLD, moment, participant_name
from .types import BufferLimit, PlanExplanation, TimeSpan

# Smallest saving, in the currency's main unit, for which a plan without a buffer counts as a different one.
# It is the smallest step a price shows, and a buffer can move much energy for little more.
SAVING_THRESHOLD: Final = 0.001


def buffer_limits(
    network: Network, times: Sequence[float], explanation: PlanExplanation, *, period: int = 0
) -> Iterator[Callable[[], BufferLimit | None]]:
    """Look for the buffers that decide what their batteries do in an explanation's range, and what they change.

    A battery at the level of a buffer can be there for other reasons, so a
    buffer decides only when the plan would save by using the batteries
    differently without it. ``period`` is the one the explanation starts in.
    Each function given solves the plan without one buffer, and returns None when
    that one does not decide. The network is only read before it is given.
    """
    elements = [item.element for item in explanation.items]
    for name, element in network.elements.items():
        if not isinstance(element, Buffer):
            continue
        holding = np.flatnonzero(element.requirement_prices()[period + 1 :] > LIMIT_THRESHOLD)
        if not len(holding):
            continue
        end = next(at for at, time in enumerate(times) if moment(time) == explanation.end)
        # The batteries can stay at the level for a while, of which the solver may price only the last boundary
        at = period + 1 + int(holding[0])
        spare = np.subtract(element.buffer_energy_available().values, element.buffer_energy_required().values)
        while at > period + 1 and spare[at - 1] <= ENERGY_THRESHOLD:
            at -= 1
        reached = moment(times[at])
        yield partial(
            _limit,
            network.plan_without(element, period, end),
            BufferLimit(
                name,
                tuple(dict.fromkeys(participant_name(battery, elements) for battery in element.storage_names)),
                float(element.buffer_state_of_charge().values[at]) * 100.0,
                charged=0.0,
                discharged=0.0,
                span=None if at == period + 1 else TimeSpan(reached, reached),
            ),
        )


def _limit(compare: Callable[[], PlanWithout | None], buffer: BufferLimit) -> BufferLimit | None:
    """Return a buffer with what it changes, or None when the plan would do the same without it."""
    without = compare()
    if without is None or without.saving < SAVING_THRESHOLD:
        return None
    return replace(
        buffer,
        charged=_more(without.planned, without.otherwise),
        discharged=_more(-without.planned, -without.otherwise),
    )


def _more(energy: float, without: float) -> float:
    """Return how much more energy moves one way than without a buffer, or zero when that is too little to show."""
    more = max(energy, 0.0) - max(without, 0.0)
    return more if abs(more) >= ENERGY_THRESHOLD else 0.0
