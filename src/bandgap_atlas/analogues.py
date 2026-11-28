"""Strict, label-independent single-element substitutions and descriptive pair summaries."""

import json
from collections import defaultdict
from itertools import combinations

import pandas as pd
from pymatgen.core import Element

from .chemistry import composition_parts

PAIR_COLUMNS = [
    "id_a",
    "id_b",
    "element_a",
    "element_b",
    "substitution",
    "group",
    "system_a",
    "system_b",
    "formula_a",
    "formula_b",
    "families_a",
    "families_b",
]


def match_pairs(materials: pd.DataFrame) -> pd.DataFrame:
    """Use formulas/IDs only. No target access; one unordered edge per material pair.

    Require >=2 elements, identical shared elements and atomic fractions, and replace
    exactly one element by a distinct element of the same IUPAC group. Exclude f-block
    elements because a group-3 rule is not an adequate f-block chemical criterion.
    """
    if materials.canonical_id.duplicated().any():
        raise ValueError("Pair matching requires unique canonical material identities")
    buckets = defaultdict(list)
    rows = materials.set_index("canonical_id").to_dict("index")
    for identity, row in rows.items():
        parts = composition_parts(row["original_formula"])
        if len(parts) < 2:
            continue
        for symbol, amount in parts.items():
            element = Element(symbol)
            if element.is_lanthanoid or element.is_actinoid:
                continue
            signature = (
                tuple((e, str(v)) for e, v in parts.items() if e != symbol),
                str(amount),
                element.group,
            )
            buckets[signature].append((identity, symbol))
    pairs = []
    for signature, entries in buckets.items():
        for (a, ea), (b, eb) in combinations(sorted(entries), 2):
            if ea == eb:
                continue
            ra, rb = rows[a], rows[b]
            pairs.append(
                {
                    "id_a": a,
                    "id_b": b,
                    "element_a": ea,
                    "element_b": eb,
                    "substitution": "-".join(sorted([ea, eb])),
                    "group": signature[-1],
                    "system_a": ra["chemical_system"],
                    "system_b": rb["chemical_system"],
                    "formula_a": ra["reduced_formula"],
                    "formula_b": rb["reduced_formula"],
                    "families_a": ra["families"],
                    "families_b": rb["families"],
                }
            )
    return (
        pd.DataFrame(pairs, columns=PAIR_COLUMNS)
        .sort_values(["id_a", "id_b"])
        .reset_index(drop=True)
    )


def training_pairs(pairs: pd.DataFrame, training_ids: set[str]) -> pd.DataFrame:
    """Both endpoints must be in the training partition, never split at edge level."""
    return pairs[pairs.id_a.isin(training_ids) & pairs.id_b.isin(training_ids)].copy()


def graph_summary(pairs: pd.DataFrame) -> dict:
    """Counts describe support, not independent experimental draws."""
    ids = set(pairs.id_a) | set(pairs.id_b)
    graph = {identity: set() for identity in ids}
    for row in pairs.itertuples():
        graph[row.id_a].add(row.id_b)
        graph[row.id_b].add(row.id_a)
    remaining = set(ids)
    sizes = []
    while remaining:
        queue = [min(remaining)]
        component = set()
        while queue:
            current = queue.pop()
            if current not in component:
                component.add(current)
                queue.extend(graph[current] - component)
        remaining -= component
        sizes.append(len(component))
    return {
        "pairs": len(pairs),
        "matched_materials": len(ids),
        "chemical_systems": len(set(pairs.system_a) | set(pairs.system_b)),
        "connected_components": len(sizes),
        "largest_component": max(sizes, default=0),
        "component_sizes": sorted(sizes, reverse=True),
    }


def pair_summary(pairs: pd.DataFrame, materials: pd.DataFrame) -> dict:
    ids = set(pairs.id_a) | set(pairs.id_b)
    matched = materials[materials.canonical_id.isin(ids)]
    gaps = materials.set_index("canonical_id").gap_eV
    delta = pairs.id_b.map(gaps) - pairs.id_a.map(gaps)
    ambiguous = set(materials.loc[materials.measurement_count > 1, "canonical_id"])
    return {
        **graph_summary(pairs),
        "pairs_touching_ambiguous_nodes": int(
            (pairs.id_a.isin(ambiguous) | pairs.id_b.isin(ambiguous)).sum()
        ),
        "substitution_types": pairs.substitution.value_counts().to_dict(),
        "group_pair_counts": {str(k): int(v) for k, v in pairs.group.value_counts().items()},
        "family_matched_materials": {
            tag: int(matched.families.str.split(";").map(lambda x, tag=tag: tag in x).sum())
            for tag in sorted({t for v in matched.families for t in v.split(";") if t})
        },
        "absolute_gap_change_eV": delta.abs().describe().to_dict() if len(delta) else {},
        "zero_zero_pairs": int(((pairs.id_a.map(gaps) == 0) & (pairs.id_b.map(gaps) == 0)).sum()),
        "positive_positive_pairs": int(
            ((pairs.id_a.map(gaps) > 0) & (pairs.id_b.map(gaps) > 0)).sum()
        ),
        "mixed_zero_positive_pairs": int(
            ((pairs.id_a.map(gaps) == 0) ^ (pairs.id_b.map(gaps) == 0)).sum()
        ),
        "direction": "delta = gap(id_b) - gap(id_a), lexicographic canonical-ID orientation, not a physical trend",
        "independence_warning": "Pairs share endpoints and systems; components are graph blocks, not proven independent experiments",
    }


def duplicate_nodes(rows: pd.DataFrame) -> pd.DataFrame:
    """Descriptive nodes retain all raw IDs; median only used for descriptive pair changes.

    This does NOT define a modelling duplicate-handling policy.
    """
    nodes = rows.sort_values("source_position").drop_duplicates("canonical_id").copy()
    grouped = rows.groupby("canonical_id", sort=True)
    nodes["gap_eV"] = nodes.canonical_id.map(grouped.gap_eV.median())
    nodes["source_sample_ids"] = nodes.canonical_id.map(
        grouped.sample_id.agg(lambda x: json.dumps(list(x)))
    )
    nodes["measurement_count"] = nodes.canonical_id.map(grouped.size())
    return nodes
