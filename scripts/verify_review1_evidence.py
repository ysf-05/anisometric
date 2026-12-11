"""Extract existing committed aggregates only; never fit or recompute outcomes."""

import argparse
import csv
import hashlib
import io
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = '3772c3c30e5bf5c7f16f0c6cc2e152e0e1bfdb5f'
DEST = ROOT / 'apps/anisometric/src/data/review1Evidence.json'


def original(name):
    raw = subprocess.check_output(['git', 'show', f'{BASE}:{name}'], cwd=ROOT)
    assert (ROOT / name).read_bytes() == raw, 'Original evidence changed: '+name
    return raw


def build():
    sources = {name: hashlib.sha256(original(name)).hexdigest() for name in ['results/milestone5/metrics.csv', 'results/milestone5/conformal.csv', 'configs/milestone5.json', 'src/bandgap_atlas/m5_evaluation.py', 'src/bandgap_atlas/m5_inference.py']}
    metrics = list(csv.DictReader(io.StringIO(original('results/milestone5/metrics.csv').decode())))
    conformal = list(csv.DictReader(io.StringIO(original('results/milestone5/conformal.csv').decode())))
    def select(rows, filters, columns):
        found = [row for row in rows if all(row[key] == str(value) for key, value in filters.items())]
        assert len(found) == 1, filters
        return {'selector': filters, 'values': {key: float(found[0][key]) for key in columns}}
    def accuracy(method, subgroup):
        return select(metrics, {'regime': 'chemical_system', 'method': method, 'subgroup': subgroup, 'weighting': 'composition'}, ['compositions', 'systems', 'mae_eV', 'r2'])
    def interval(subgroup):
        return select(conformal, {'regime': 'chemical_system', 'measure': 'constant_scale', 'level': '0.9', 'subgroup': subgroup}, ['compositions', 'systems', 'composition_coverage', 'mean_width_eV'])
    config = json.loads(original('configs/milestone5.json'))
    edges = config['predicted_gap_bin_edges_eV']
    assert edges == [0., .25, .75, 1.5, 2.5]
    manifest_digest = json.loads(original('results/milestone7/bundle_receipt.json'))['manifest_sha256']
    return {'contract': 'anisometric-review1-aggregate-evidence-v1', 'baseline': BASE, 'mode': 'verified_original_aggregate_evidence', 'sources_sha256': sources,
            'property_id': 'experimental_bandgap_eV', 'model_version': 'bandgap-m5-system-v1', 'serving_manifest_sha256': manifest_digest,
            'primary': accuracy('base_xgboost', 'all'), 'operational': accuracy('base_xgboost', 'predicted_window'), 'operational_fractions_same_mask': accuracy('fractions_xgboost', 'predicted_window'),
            'overall_interval': interval('all'), 'operational_interval': interval('predicted_window'),
            'bins': [{'lower': edges[i], 'upper': edges[i+1] if i+1 < len(edges) else None, **interval(f'predicted_bin_{i}')} for i in range(5)],
            'operational_inclusive_range_eV': [.8, 2.5], 'bin_convention': 'lower-inclusive, upper-exclusive; >=2.5 in final bin; frozen nonnegative base prediction',
            'comparison_qualification': 'Same 318 compositions and composition-balanced estimand, selected by Magpie BASE prediction for both models; descriptive ordering only, no new paired subgroup significance test.',
            'coverage_qualification': 'Historical subgroup coverage is descriptive, not conditional conformal calibration or an individual success probability. Chemistry/distribution shift can invalidate coverage. No new quantiles or outcomes were computed.'}


def mask_audit():
    commitment = json.loads(original('results/milestone5/prediction_commitment.json'))
    paths = {name: ROOT / 'results/milestone5/local' / name for name in ['predictions.csv', 'quantities.csv']}
    for name, path in paths.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == commitment['artifacts_sha256'][name]
    metadata = {(row['regime'], row['sample_id']): row for row in csv.DictReader(paths['quantities.csv'].open())}
    populations = {}
    for row in csv.DictReader(paths['predictions.csv'].open()):
        if row['regime'] == 'chemical_system' and row['method'] in {'base_xgboost', 'fractions_xgboost'} and .8 <= float(metadata[(row['regime'], row['sample_id'])]['base_eV']) <= 2.5:
            populations.setdefault(row['method'], set()).add((row['sample_id'], row['canonical_id']))
    assert populations['base_xgboost'] == populations['fractions_xgboost'] and len(populations['base_xgboost']) == 318
    return {'passed': True, 'identical_compositions': 318, 'same_sample_and_canonical_sets': True, 'labels_read_or_metrics_recomputed': False, 'committed_input_hashes': {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()},
            'population_digest_sha256': hashlib.sha256(json.dumps(sorted(populations['base_xgboost']), separators=(',', ':')).encode()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--mask-audit-output', type=Path)
    args = parser.parse_args()
    value = build()
    if args.write:
        DEST.write_text(json.dumps(value, indent=2, sort_keys=True)+'\n')
    else:
        assert json.loads(DEST.read_text()) == value
    if args.mask_audit_output:
        args.mask_audit_output.parent.mkdir(parents=True, exist_ok=True)
        args.mask_audit_output.write_text(json.dumps(mask_audit(), indent=2)+'\n')
    print('Original aggregate selectors/hashes verified: primary, operational, same-mask baseline and seven standard-interval contexts; no new outcome statistics or quantiles.')


if __name__ == '__main__':
    main()
