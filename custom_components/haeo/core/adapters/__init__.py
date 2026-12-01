"""HAEO adapter package for element data transformations."""

from typing import Literal

# Whether an element's connection point carries alternating or direct current
type BusKind = Literal["ac", "dc"]

__all__ = ["BusKind"]
