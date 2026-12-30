"""Thermodynamic stability from the calculated convex hull.

For any composition the hull answers: what is the lowest energy reachable by splitting into
known phases, and which phases are those? A compound whose formation energy lies above that
value should decompose, at zero kelvin and in the calculation's own terms.

The hull energy at one composition is a small linear programme: choose non-negative amounts of
known stable phases that reproduce the composition at minimum total energy.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import linprog

TOLERANCE = 1e-6


@dataclass(frozen=True)
class Competition:
    """Hull energy (eV/atom) and the phases, as atomic fractions, that reach it."""

    energy: float
    phases: tuple[tuple[int, float], ...]


class Hull:
    """``phases`` needs atomic_fractions (JSON text) and energy (eV/atom)."""

    def __init__(self, atomic_fractions: list[str], energy: np.ndarray):
        self.parts = [json.loads(text) for text in atomic_fractions]
        self.energy = np.asarray(energy, float)
        self.by_element: dict[str, set[int]] = {}
        self.elements = [frozenset(p) for p in self.parts]
        for i, elements in enumerate(self.elements):
            for e in elements:
                self.by_element.setdefault(e, set()).add(i)

    @classmethod
    def from_compositions(cls, table: pd.DataFrame) -> tuple[Hull, pd.DataFrame]:
        """Stable phases only. Elements define zero energy, so each is added at exactly zero."""
        stable = table[(table.e_hull <= TOLERANCE)].reset_index(drop=True)
        return cls(stable.atomic_fractions.tolist(), stable.e_form.to_numpy()), stable

    def candidates(self, elements: frozenset[str]) -> list[int]:
        touching = set().union(*(self.by_element.get(e, set()) for e in elements))
        return sorted(i for i in touching if self.elements[i] <= elements)

    def compete(self, parts: dict[str, float], exclude: int | None = None) -> Competition | None:
        """``None`` when an element has no reference phase. ``exclude`` drops one stable phase."""
        elements = sorted(parts)
        pool = [i for i in self.candidates(frozenset(elements)) if i != exclude]
        if not pool or not all(self.by_element.get(e) for e in elements):
            return None
        a = np.array([[self.parts[i].get(e, 0.0) for i in pool] for e in elements])
        b = np.array([parts[e] for e in elements])
        solution = linprog(self.energy[pool], A_eq=a, b_eq=b, bounds=(0, None), method="highs")
        if not solution.success:
            return None
        phases = tuple((pool[j], float(x)) for j, x in enumerate(solution.x) if x > 1e-6)
        return Competition(float(solution.fun), tuple(sorted(phases, key=lambda p: -p[1])))
