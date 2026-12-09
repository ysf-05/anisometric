"""TEST ONLY: two runtime-local reference queries, never a listing endpoint/catalogue.

No labels are read. Stdout is captured only by the ignored local browser test run.
"""

import json
from fractions import Fraction
from pathlib import Path

from bandgap_engine import Engine
from bandgap_engine.formulas import validate_formula
from bandgap_engine.schemas import BANDGAP
from local_crystallography.identity import hill_formula

ROOT = Path(__file__).resolve().parents[1]


def inputs_v2():
    """Version 2: one training (fit + selection) and one held-out calibration identity."""
    bundle = ROOT / 'results/milestone10c/local/v2_bundle'
    reference = json.loads((ROOT / 'results/milestone10c/local/v2_application/application_reference.json').read_text())['properties']['band_gap']
    training = json.loads((bundle / 'band_gap_training.json').read_text())
    calibration_id = reference['calibration'][0]
    formula = hill_formula({'parts': {symbol: Fraction(amount) for symbol, amount in (piece.split(':') for piece in calibration_id.split('|'))}}).replace(' ', '')
    assert validate_formula(formula, BANDGAP)['canonical_id'] == calibration_id
    first = training[0]
    assert validate_formula(first['formula'], BANDGAP)['canonical_id'] == first['canonical_id'] in reference['training']
    return {'fitting': first['formula'], 'evaluated': formula}


def inputs():
    digest = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())['manifest_sha256']
    engine = Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=digest)
    spec = engine.bundle.property(BANDGAP)
    evaluated_id = next(key for key, roles in spec['cohorts'].items() if any(role != 'train' for role in roles) and key not in engine.support[BANDGAP].training_ids)
    formula = hill_formula({'parts': {symbol: Fraction(amount) for symbol, amount in (piece.split(':') for piece in evaluated_id.split('|'))}}).replace(' ', '')
    assert validate_formula(formula, BANDGAP)['canonical_id'] == evaluated_id
    return {'fitting': spec['training'][0]['formula'], 'evaluated': formula}


if __name__ == '__main__':
    import sys
    print(json.dumps(inputs() if '--v1' in sys.argv else inputs_v2()))
