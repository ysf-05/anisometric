"""Target-independent composition identity and explicitly provisional family tags."""

import json
import math
from fractions import Fraction

from pymatgen.core import Composition, Element


def composition_parts(formula: str) -> dict[str, Fraction]:
    """Canonical atomic fractions, rationalised to denominator <= 10**8.

    Fractions prevent formula-unit multiples and element order creating new identities.
    Rationalisation is checked to 1e-10 atomic fraction; no approximate stoichiometry merging.
    Pymatgen supplies element validation and chemical-formula parsing.
    """
    if not isinstance(formula, str) or not formula.strip():
        raise ValueError("Expected a nonempty chemical formula")
    composition = Composition(formula, strict=True)
    amounts = composition.get_el_amt_dict()
    if not amounts or any(not math.isfinite(v) or v <= 0 for v in amounts.values()):
        raise ValueError(f"Nonpositive or nonfinite stoichiometry: {formula}")
    for symbol in amounts:
        Element(symbol)  # reject dummy species
    rational = {e: Fraction(str(v)).limit_denominator(10**8) for e, v in amounts.items()}
    total = sum(rational.values())
    fractions = {e: v / total for e, v in sorted(rational.items())}
    if any(
        abs(float(v) - composition.get_atomic_fraction(e)) > 1e-10 for e, v in fractions.items()
    ):
        raise ValueError(f"Stoichiometry rationalisation exceeds tolerance: {formula}")
    return fractions


def canonicalise(formula: str) -> dict:
    parts = composition_parts(formula)
    return {
        "canonical_id": "|".join(f"{e}:{v}" for e, v in parts.items()),
        "reduced_formula": Composition(formula).reduced_formula,
        "chemical_system": "-".join(parts),
        "n_elements": len(parts),
        "elements": json.dumps(list(parts)),
        "atomic_fractions": json.dumps({e: float(v) for e, v in parts.items()}, sort_keys=True),
        "families": ";".join(family_tags(parts)),
    }


def family_tags(parts: dict[str, Fraction]) -> list[str]:
    """Composition proxies only; overlapping, label-independent and not structural classes."""
    elements = set(parts)
    tags = []
    if len(parts) == 2:
        if elements & {"B", "Al", "Ga", "In", "Tl"} and elements & {"N", "P", "As", "Sb", "Bi"}:
            tags.append("III-V_binary")
        if elements & {"Zn", "Cd", "Hg"} and elements & {"O", "S", "Se", "Te"}:
            tags.append("II-VI_binary")
        metals = [e for e in parts if Element(e).is_transition_metal]
        chalcogens = elements & {"S", "Se", "Te"}
        if len(metals) == 1 and len(chalcogens) == 1:
            chalcogen = next(iter(chalcogens))
            if parts[chalcogen] == 2 * parts[metals[0]]:
                tags.append("MX2_transition_metal_chalcogenide")
    if "O" in elements and any(Element(e).is_metal for e in elements - {"O"}):
        tags.append("oxygen_and_metal")
    return tags
