"""M10C.2 native -> engine -> HTTP numerical parity and integrity receipt (aggregate only).

Compares, for representative, unusual, zero-gap, cuprate, noble-gas/heavily imputed and invalid
formulas:
  1. the frozen M10C.1 research runtime (v2_runtime.featurise + BundleV2.predict),
  2. the Version 2 engine (batched featurisation, bounded cache),
  3. the running loopback HTTP service (default port 8791),
and, where available, the evaluated-pipeline values recorded locally by M10C.1 (parity.csv).
Writes results/milestone10c/integration_parity_receipt.json with counts, maxima and pass/fail
flags only; no prediction values are written.
"""

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from http.client import HTTPConnection
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'results/milestone10c/local/v2_bundle'
REFERENCE = ROOT / 'results/milestone10c/local/v2_application/application_reference.json'
FORMULAS = {
    'requested_representative': ['MgO', 'ZnO', 'CdSe', 'GaAs', 'TiO2', 'MgB2', 'YBa2Cu3O7'],
    'cuprates': ['La1.85Sr0.15CuO4', 'HgBa2Ca2Cu3O8', 'Bi2Sr2CaCu2O8'],
    'noble_gas_and_heavily_imputed': ['He', 'Ne', 'Xe', 'Kr2', 'Og', 'Es2O3', 'Fm'],
    'zero_gap_and_metallic': ['Cu', 'Al', 'Fe', 'TiN', 'Ag(AuS)2'],
    'unusual_syntax_and_composition': ['Zn0.9Mg0.1O', 'Zn2O2', '[Ca(OH)2]2', 'AlCoCrFeNiTiVZr', 'Bi2Se2.999Te0.001', 'FeSe0.5Te0.5', 'UO2'],
    'invalid_or_unsupported': ['', 'not a formula', 'Xx2O', 'Zn-1O', 'ZnO0', 'Fe1-xSex', '(ZnO', 'Li1.000000000001O', 'H2O·5H2O'],
}
PROPS = {'experimental_bandgap_eV': 'band_gap', 'critical_temperature_K': 'tc'}


def http(port, path, body):
    conn = HTTPConnection('127.0.0.1', port, timeout=120)
    conn.request('POST', path, json.dumps(body).encode(), {'Content-Type': 'application/json'})
    response = conn.getresponse()
    value = json.loads(response.read())
    conn.close()
    assert response.status == 200, value
    return value


def main():
    from bandgap_engine.engine_v2 import EngineV2
    from bandgap_engine.formulas import validate_formula
    from bandgap_engine.schemas import RequestError
    from jsonschema import Draft202012Validator

    from bandgap_atlas.v2_runtime import BundleV2, featurise

    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8791)
    args = parser.parse_args()
    build = json.loads((ROOT / 'results/milestone10c/receipt_build.json').read_text())
    reference = json.loads((ROOT / 'results/milestone10c/application_reference_receipt.json').read_text())
    digest, reference_digest = build['bundle_manifest_sha256'], reference['application_reference_sha256']
    native = BundleV2(BUNDLE, digest)
    engine = EngineV2(BUNDLE, expected_manifest_sha256=digest, application_reference=REFERENCE, expected_reference_sha256=reference_digest)
    schema = json.loads((ROOT / 'inference/schemas/v2.0.0.json').read_text())
    validator = Draft202012Validator({'$defs': schema['$defs'], '$ref': '#/$defs/PredictionResponse'})
    manifest = json.loads((BUNDLE / 'manifest.json').read_text())
    roles = json.loads(REFERENCE.read_text())['properties']
    formulas = [f for group in FORMULAS.values() for f in group]
    checks, detail = {}, {'formula_groups': {k: len(v) for k, v in FORMULAS.items()}, 'properties': {}}
    for prop, descriptor in PROPS.items():
        spec = manifest['properties'][descriptor]
        candidates = [{'formula': f, 'user_id': str(i)} for i, f in enumerate(formulas)]
        direct = engine.predict(prop, candidates, requested_outputs=['base', 'intervals', 'support'])
        over_http = http(args.port, '/v1/predictions', {'property_id': prop, 'candidates': candidates, 'requested_outputs': ['base', 'intervals', 'support']})
        native_diff, http_diff, interval_diff, refused, predicted, clip_ok, missing_ok, identity_ok, order_ok = 0., 0., 0., 0, 0, True, True, True, True
        for formula, row, row_http in zip(formulas, direct['results'], over_http['results'], strict=True):
            identity_ok &= row['canonical_id'] == row_http['canonical_id'] and row['error'] == row_http['error']
            try:
                meta = validate_formula(formula, prop)
            except RequestError as exc:
                refused += 1
                identity_ok &= row['error'] is not None and row['error']['code'] == exc.code
                continue
            identity_ok &= row['canonical_id'] == meta['canonical_id']
            x = featurise(formula, meta['parts'], meta['canonical_id'], descriptor)
            if np.isinf(x).any():
                identity_ok &= row['error'] is not None and row['error']['code'] == 'unfeaturisable_formula'
                continue
            predicted += 1
            out = native.predict(descriptor, x[None, :])
            native_diff = max(native_diff, abs(row['point']['base'] - float(out['point'][0])))
            http_diff = max(http_diff, abs(row['point']['base'] - row_http['point']['base']))
            members = [native.models[descriptor][m].raw(x[None, :])[0] for m in spec['point']['members']]
            clip_ok &= row['point']['base'] >= 0 and row['point']['base'] == float(np.mean([max(v, 0.) for v in members]))
            elemental = [j for j, n in enumerate(spec['feature_names']) if not n.startswith('fraction_Z')]
            missing_ok &= row['chemical_support']['imputed_descriptor_count'] == int(np.isnan(x[elemental]).sum())
            if descriptor == 'band_gap':
                interval, lower, upper = row['uncertainty']['intervals'][0], out['intervals']['0.9'][0][0], out['intervals']['0.9'][1][0]
                interval_diff = max(interval_diff, abs(interval['lower'] - lower), abs(interval['upper'] - upper))
                interval_diff = max(interval_diff, abs(row_http['uncertainty']['intervals'][0]['upper'] - interval['upper']))
            else:
                identity_ok &= row['uncertainty']['intervals'] == []
        # Feature order and names: engine/native share the frozen manifest column lists.
        order_ok &= len(spec['feature_names']) == (156 if descriptor == 'band_gap' else 274)
        order_ok &= [n for n, _ in manifest['magpie_feature_signature']] == spec['feature_names'][:126]
        cohorts_ok = all((r['canonical_id'] in roles[descriptor]['training']) == (r['identity_status']['cohorts'] == ['train'])
                         for r in direct['results'] if r['error'] is None)
        provenance = over_http['provenance']
        checks[f'{descriptor}_native_engine_exact'] = native_diff == 0.0
        checks[f'{descriptor}_engine_http_exact'] = http_diff == 0.0
        checks[f'{descriptor}_clip_then_mean'] = bool(clip_ok)
        checks[f'{descriptor}_missing_value_reporting'] = bool(missing_ok)
        checks[f'{descriptor}_identity_and_errors'] = bool(identity_ok)
        checks[f'{descriptor}_feature_order'] = bool(order_ok)
        checks[f'{descriptor}_training_membership'] = bool(cohorts_ok)
        checks[f'{descriptor}_schema_2_0_0'] = validator.is_valid(direct) and validator.is_valid(over_http)
        checks[f'{descriptor}_provenance'] = (provenance['serving_manifest_sha256'] == digest and provenance['application_reference_sha256'] == reference_digest
                                              and over_http['model_version'] == spec['model_version'])
        if descriptor == 'band_gap':
            checks['band_gap_u4_interval_exact'] = interval_diff == 0.0
        detail['properties'][descriptor] = {'rows': len(formulas), 'predicted_compositions': predicted, 'refused_or_unfeaturisable': len(formulas) - predicted,
                                            'max_abs_native_vs_engine': native_diff, 'max_abs_engine_vs_http': http_diff,
                                            'max_abs_interval_difference': interval_diff if descriptor == 'band_gap' else None,
                                            'model_version': spec['model_version']}
    table = ROOT / 'results/milestone10c/local/parity.csv'
    if table.is_file():
        frame = pd.read_csv(table)
        frame = frame[frame.formula.notna() & (frame.status == 'predicted')]
        worst = 0.
        for descriptor, prop in [('band_gap', 'experimental_bandgap_eV'), ('tc', 'critical_temperature_K')]:
            part = frame[frame.property == descriptor]
            values = engine.predict(prop, [{'formula': f} for f in part.formula], requested_outputs=['base'])['results']
            worst = max(worst, float(np.max(np.abs(np.array([r['point']['base'] for r in values]) - part.pipeline.to_numpy()))))
        checks['engine_vs_evaluated_pipeline_within_1e-9'] = worst <= 1e-9
        detail['evaluated_pipeline_rows'] = int(len(frame))
        detail['max_abs_engine_vs_evaluated_pipeline'] = worst
    v1 = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())['manifest_sha256']
    checks['version1_bundle_unchanged'] = hashlib.sha256((ROOT / 'artifacts/local/m7-reference-v1/manifest.json').read_bytes()).hexdigest() == v1
    base = '572eaca0a0a06da9a0aab5624cc07063f0b1e367'
    protected = ['inference/schemas/v1.0.0.json', 'inference/schemas/v1.0.0.d.ts', 'inference/fixtures', 'inference/bandgap_engine/engine.py',
                 'inference/bandgap_engine/ranking.py', 'src/bandgap_atlas/v2_runtime.py', 'src/bandgap_atlas/m10c_serving.py',
                 'results/milestone5', 'results/milestone7', 'results/milestone10b', 'results/milestone10c/receipt_build.json',
                 'results/milestone10c/receipt_check.json', 'results/milestone10c/freeze_receipt.json', 'research/MILESTONE_10C1_SERVING_CONSTRUCTION.md']
    changed = subprocess.run(['git', 'diff', '--name-only', base, '--', *protected], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    checks['historical_artifacts_unchanged_since_m10c1'] = not changed
    detail['protected_paths'] = protected
    detail['feature_cache'] = engine.runtime_status()['feature_cache']
    receipt = {'contract': 'anisometric-m10c2-parity-1', 'created_utc': datetime.now(timezone.utc).isoformat(),
               'git_head': subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
               'bundle_manifest_sha256': digest, 'application_reference_sha256': reference_digest, 'http_port': args.port,
               'checks': checks, 'all_passed': all(checks.values()), 'detail': detail}
    path = ROOT / 'results/milestone10c/integration_parity_receipt.json'
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
    print(json.dumps(checks, indent=1))
    if not receipt['all_passed']:
        raise SystemExit('A parity or integrity check failed.')


if __name__ == '__main__':
    main()
