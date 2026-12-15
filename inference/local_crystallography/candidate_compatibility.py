"""Frozen exploratory application filters, not oxidation/neutrality/stability inference."""

import hashlib
import inspect
import json
import math
from importlib.metadata import version
from pathlib import Path

from pymatgen.core import Element

from .contracts import StructureError

CONFIG_PATH = Path(__file__).resolve().parents[2] / 'configs/application_candidate_eligibility.json'
POLICY = json.loads(CONFIG_PATH.read_text())


def verify_tables():
    path = Path(inspect.getfile(Element)).parent / 'periodic_table.json.gz'
    if version('pymatgen') != POLICY['pymatgen_version'] or hashlib.sha256(path.read_bytes()).hexdigest() != POLICY['periodic_table_json_gz_sha256']:
        raise StructureError('chemistry_table_compatibility', 'Pinned candidate-heuristic table/version differs from the frozen application protocol; suggestions are unavailable.', 503)


def compatibility(parts, selected, target):
    """Return explicit rejection or passed table checks. Never assign oxidation states."""
    verify_tables()
    if selected in POLICY['unsupported_substituted_elements'] or target in POLICY['unsupported_substituted_elements']:
        return {'accepted': False, 'code': 'unsupported_hydrogen_substitution', 'qualification': 'Hydrogen/alkali interchange is outside this assessed species-substitution protocol, not proven impossible.'}
    source, replacement = Element(selected), Element(target)
    if not source.common_oxidation_states or not replacement.common_oxidation_states:
        return {'accepted': False, 'code': 'common_states_unavailable', 'qualification': 'Common-state table entries are unavailable; compatibility is unsupported, not disproven.'}
    shared = sorted(set(source.common_oxidation_states) & set(replacement.common_oxidation_states) - {0})
    if not shared:
        return {'accepted': False, 'code': 'no_shared_tabulated_common_state', 'qualification': 'No common nonzero signed tabulated oxidation state is shared; no actual oxidation state was assigned.'}
    values = {symbol: float(Element(symbol).X) for symbol in set(parts) | {target}}
    if not all(math.isfinite(value) for value in values.values()):
        return {'accepted': False, 'code': 'electronegativity_unavailable', 'qualification': 'Required finite tabulated Pauling values are unavailable; chemistry is not verified.'}
    checks = []
    for partner in sorted(set(parts) - {selected}):
        before, after = values[selected]-values[partner], values[target]-values[partner]
        if before == 0 or after == 0:
            return {'accepted': False, 'code': 'electronegativity_order_unresolved', 'qualification': 'Equal tabulated electronegativities do not support this strict-order heuristic.'}
        if (before > 0) != (after > 0):
            return {'accepted': False, 'code': 'electronegativity_order_reversal', 'partner': partner, 'qualification': 'Replacement reverses tabulated electronegativity order versus an unchanged species; outside this heuristic, not proof of chemical impossibility.'}
        checks.append({'unchanged_species': partner, 'source_pauling': values[selected], 'replacement_pauling': values[target], 'partner_pauling': values[partner], 'order': 'greater' if before > 0 else 'less'})
    return {'accepted': True, 'tabulated_common_state_overlap': shared, 'electronegativity_checks': checks, 'actual_oxidation_states_assigned': False,
            'charge_balance_or_stability_verified': False, 'protocol_sha256': hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest(),
            'table_sha256': POLICY['periodic_table_json_gz_sha256'], 'qualification': 'Passed restricted tabulated heuristics only; seed/compound oxidation states, charge balance, bonding, structure, stability and synthesizability remain unverified. Ranking inherits no retrospective performance guarantee.'}
