"""Extract existing committed aggregates only; never fit or recompute outcomes."""

import csv
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = '3772c3c30e5bf5c7f16f0c6cc2e152e0e1bfdb5f'
DEST = ROOT / 'apps/anisometric/src/data/heldoutEvidence.json'


def original(name):
    return (ROOT / name).read_bytes()


def build():
    sources = {name: hashlib.sha256(original(name)).hexdigest() for name in ['results/heldout/metrics.csv', 'results/heldout/conformal.csv', 'configs/heldout.json', 'src/bandgap_atlas/heldout_evaluation.py', 'src/bandgap_atlas/heldout_inference.py']}
    metrics = list(csv.DictReader(io.StringIO(original('results/heldout/metrics.csv').decode())))
    conformal = list(csv.DictReader(io.StringIO(original('results/heldout/conformal.csv').decode())))
    def select(rows, filters, columns):
        found = [row for row in rows if all(row[key] == str(value) for key, value in filters.items())]
        assert len(found) == 1, filters
        return {'selector': filters, 'values': {key: float(found[0][key]) for key in columns}}
    def accuracy(method, subgroup):
        return select(metrics, {'regime': 'chemical_system', 'method': method, 'subgroup': subgroup, 'weighting': 'composition'}, ['compositions', 'systems', 'mae_eV', 'r2'])
    def interval(subgroup):
        return select(conformal, {'regime': 'chemical_system', 'measure': 'constant_scale', 'level': '0.9', 'subgroup': subgroup}, ['compositions', 'systems', 'composition_coverage', 'mean_width_eV'])
    config = json.loads(original('configs/heldout.json'))
    edges = config['predicted_gap_bin_edges_eV']
    assert edges == [0., .25, .75, 1.5, 2.5]
    manifest_digest = json.loads(original('results/inference_v1/bundle_receipt.json'))['manifest_sha256']
    return {'contract': 'anisometric-review1-aggregate-evidence-v1', 'baseline': BASE, 'mode': 'verified_original_aggregate_evidence', 'sources_sha256': sources,
            'property_id': 'experimental_bandgap_eV', 'model_version': 'bandgap-m5-system-v1', 'serving_manifest_sha256': manifest_digest,
            'primary': accuracy('base_xgboost', 'all'), 'operational': accuracy('base_xgboost', 'predicted_window'), 'operational_fractions_same_mask': accuracy('fractions_xgboost', 'predicted_window'),
            'overall_interval': interval('all'), 'operational_interval': interval('predicted_window'),
            'bins': [{'lower': edges[i], 'upper': edges[i+1] if i+1 < len(edges) else None, **interval(f'predicted_bin_{i}')} for i in range(5)],
            'operational_inclusive_range_eV': [.8, 2.5], 'bin_convention': 'lower-inclusive, upper-exclusive; >=2.5 in final bin; frozen nonnegative base prediction',
            'comparison_qualification': 'Same 318 compositions and composition-balanced estimand, selected by Magpie BASE prediction for both models; descriptive ordering only, no new paired subgroup significance test.',
            'coverage_qualification': 'Historical subgroup coverage is descriptive, not conditional conformal calibration or an individual success probability. Chemistry/distribution shift can invalidate coverage. No new quantiles or outcomes were computed.'}


if __name__ == '__main__':
    assert json.loads(DEST.read_text()) == build()
    print('Published aggregate selectors and file digests match.')
