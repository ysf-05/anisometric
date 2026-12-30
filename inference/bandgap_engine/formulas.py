"""Bounded syntax validation followed by the original property-specific identity policies."""

import math
import re

import numpy as np
from bandgap_superconductivity.data import exact_parts, identity
from matminer.featurizers.composition import ElementProperty
from pymatgen.core import Element

from bandgap_atlas.chemistry import canonicalise, composition_parts
from bandgap_atlas.features import feature_definitions, featurize_formulas

from .schemas import BANDGAP, Limits, RequestError

TOKEN = re.compile(r'[A-Z][a-z]?|[0-9]+(?:\.[0-9]*)?|\.[0-9]+|[()\[\]]')


def validate_formula(value, property_id, limits=None):
    limits = limits or Limits()
    if not isinstance(value, str) or not value.strip():
        raise RequestError('invalid_formula', 'A nonempty formula string is required.')
    formula = value.strip()
    if len(formula) > limits.max_formula_chars:
        raise RequestError('formula_too_long', f'Formula exceeds {limits.max_formula_chars} characters.')
    if ''.join(TOKEN.findall(formula)) != formula:
        raise RequestError('unsupported_formula_syntax', 'Use explicit elements and positive decimal coefficients; variables, charges and hydrate separators are unsupported.')
    depth = 0
    for char in formula:
        depth += 1 if char in '([' else -1 if char in ')]' else 0
        if depth > limits.max_nesting:
            raise RequestError('excessive_nesting', f'Formula nesting exceeds {limits.max_nesting}.')
        if depth < 0:
            raise RequestError('invalid_formula', 'Mismatched formula brackets.')
    try:
        exact = exact_parts(formula)  # Reject zero coefficients even if Pymatgen drops them.
        parts = composition_parts(formula) if property_id == BANDGAP else exact
        if set(parts) != set(exact) or any(parts[e] != exact[e] for e in exact):
            # Preserve the legacy parser but refuse newly ambiguous tiny-doping identities.
            raise RequestError('canonical_precision_limit', 'This formula cannot retain its exact stoichiometry under the frozen band-gap identity policy; use a separately validated parser/model version.')
        metadata = canonicalise(formula) if property_id == BANDGAP else identity(formula)
        vector = np.zeros(118)
        for element, amount in parts.items():
            vector[Element(element).Z - 1] = float(amount)
        if not np.isfinite(vector).all() or not math.isclose(vector.sum(), 1., abs_tol=1e-12):
            raise ValueError('Unrepresentable elemental fractions')
        metadata['parts'] = parts
        metadata['fractions'] = vector
        return metadata
    except RequestError:
        raise
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        raise RequestError('invalid_formula', f'Formula parsing failed: {type(exc).__name__}.') from exc


def features(formulas, expected):
    matrices, definitions = featurize_formulas(formulas)
    actual = [d for d in definitions if 'magpie_safe' in d['active_in']]
    signature = [(d['name'], d['source_table_sha256']) for d in actual]
    if signature != [tuple(x) for x in expected]:
        raise RequestError('feature_compatibility', 'Installed Magpie feature definitions or tables differ from the approved bundle.')
    return matrices['magpie_safe']


def check_feature_compatibility(expected):
    featurizer = ElementProperty.from_preset('magpie', impute_nan=False)
    definitions = feature_definitions(featurizer)
    actual = [(d['name'], d['source_table_sha256']) for d in definitions if 'magpie_safe' in d['active_in']]
    if actual != [tuple(x) for x in expected]:
        raise RequestError('feature_compatibility', 'Installed feature order or elemental tables differ from the verified bundle.')
