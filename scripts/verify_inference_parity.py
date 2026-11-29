"""Full frozen prediction-only parity; evaluation targets are never loaded."""

import json
import pickle
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from bandgap_engine import Engine
from bandgap_engine.artifacts import sha, write_json
from bandgap_engine.ranking import STRATEGIES, rank_response
from bandgap_engine.schemas import BANDGAP, TC

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/milestone7'
receipt = json.loads((OUT / 'bundle_receipt.json').read_text())
engine = Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=receipt['manifest_sha256'])


def csv(name):
    return pd.read_csv(ROOT / name, keep_default_na=False, float_precision='round_trip')


bandgap = csv('results/milestone5/local/quantities.csv')
bandgap = bandgap[bandgap.regime == 'chemical_system'].reset_index(drop=True)
intervals = csv('results/milestone5/local/intervals.csv')
intervals = intervals[intervals.regime == 'chemical_system']
rankings = csv('results/milestone5/local/rankings.csv')
rankings = rankings[rankings.regime == 'chemical_system']
tc = csv('results/superconductivity/local/predictions.csv')
references = {BANDGAP: bandgap, TC: tc}
member_references = {BANDGAP: np.load(ROOT / 'results/milestone5/local/chemical_system__ensemble_predictions.npy', allow_pickle=False),
                     TC: np.load(ROOT / 'results/superconductivity/local/members.npy', allow_pickle=False)}
assert not {'gap_eV', 'Tc_K', 'median_Tc_K', 'error_K'} & set(bandgap)
assert not {'gap_eV', 'Tc_K', 'median_Tc_K', 'error_K'} & set(tc)


def forbidden(*args, **kwargs):
    raise AssertionError('An inference request attempted to load CSV/targets, deserialize pickle or fit a model')


# Compare native classifier scores to the original trusted pipeline, independently of rounded CSVs.
registry = json.loads((ROOT / 'results/milestone5/model_registry.json').read_text())['models']
index = csv('results/features/cache/row_index.csv').reset_index().set_index('sample_id')['index']
reference_x = np.load(ROOT / 'results/features/cache/magpie_safe.npy', allow_pickle=False)[index.loc[bandgap.sample_id]]
for window in ['primary', 'narrow', 'broad']:
    item = registry['chemical_system__classifier_' + window]
    assert sha(ROOT / item['path']) == item['sha256']
    original = pickle.loads((ROOT / item['path']).read_bytes())
    np.testing.assert_array_equal(original.predict_proba(reference_x)[:, 1], engine.bundle.models[BANDGAP]['classifier_' + window].predict(reference_x))
checks, responses = {}, {}
with patch('bandgap_atlas.data.load_official', forbidden), patch('bandgap_superconductivity.data.labels', forbidden), patch('pandas.read_csv', forbidden), patch('pickle.loads', forbidden), patch('sklearn.impute.SimpleImputer.fit', forbidden), patch('xgboost.XGBRegressor.fit', forbidden), patch('xgboost.XGBClassifier.fit', forbidden):
    for prop, reference in references.items():
        rows = []
        for start in range(0, len(reference), 1000):
            response = engine.predict(prop, [{'formula': f, 'user_id': str(i + start)} for i, f in enumerate(reference.original_formula.iloc[start:start + 1000])],
                                      requested_outputs=['base', 'ensemble', 'members', 'error_scale', 'analogue', 'intervals', 'adaptive_intervals', 'classifiers', 'support', 'projection', 'network'])
            assert response['summary']['invalid_rows'] == 0
            rows.extend(response['results'])
        assert [row['canonical_id'] for row in rows] == reference.canonical_id.tolist()
        response['results'] = rows
        response['summary'] = {'input_rows': len(rows), 'valid_rows': len(rows), 'invalid_rows': 0, 'unique_valid_compositions': len(rows), 'duplicate_valid_rows': 0}
        responses[prop] = response
        maxima = {}

        def equal(name, actual, expected, tolerance=1e-12, maxima=maxima):
            actual, expected = np.asarray(actual, float), np.asarray(expected, float)
            np.testing.assert_allclose(actual, expected, rtol=tolerance, atol=tolerance, err_msg=name)
            maxima[name] = float(np.abs(actual - expected).max())

        equal('base', [r['point']['base'] for r in rows], reference.base_eV if prop == BANDGAP else reference.base_K)
        equal('members', np.asarray([r['uncertainty']['ensemble_members'] for r in rows]).T, member_references[prop])
        equal('ensemble_sd', [r['uncertainty']['ensemble_sd'] for r in rows], reference.ensemble_sd)
        equal('error_scale', [r['uncertainty']['predicted_error_scale'] for r in rows], reference.predicted_gap_scale if prop == BANDGAP else reference.error_scale)
        equal('fraction_distance', [r['chemical_support']['fraction_L1'] for r in rows], reference.fraction_distance if prop == BANDGAP else reference.fraction_L1)
        equal('robust_distance', [r['chemical_support']['robust_RMS'] for r in rows], reference.robust_distance if prop == BANDGAP else reference.robust_RMS)
        if prop == BANDGAP:
            equal('strict_corrected', [r['point']['analogue_corrected'] for r in rows], reference.strict_selected_eV)
            equal('pure_strict', [r['point']['pure_strict'] for r in rows], reference.pure_strict_eV)
            actual_anchors = [r['analogue']['selected_anchor']['canonical_id'] if r['analogue']['selected_anchor'] else '' for r in rows]
            assert actual_anchors == reference.strict_anchor_id.tolist()
            assert [r['analogue']['eligible_count'] for r in rows] == reference.strict_anchor_count.tolist()
            for window in ['primary', 'narrow', 'broad']:
                # Historical quantities serialize float32 scores to shorter decimal strings; count/rank parity below is exact.
                equal('classifier_' + window, [r['classifiers'][window]['score'] for r in rows], reference['classifier_' + window], tolerance=1e-7)
            for level in [.8, .9, .95]:
                level_rows = rows if level == .9 else engine.predict(prop, [{'formula': f} for f in reference.original_formula], requested_outputs=['base', 'adaptive_intervals', 'intervals'], interval_level=level)['results']
                for method, research in [('standard_base', 'constant_scale'), ('secondary_adaptive_base', 'secondary_ensemble_scale')]:
                    actual = {r['canonical_id']: next(v for v in r['uncertainty']['intervals'] if v['method'] == method) for r in level_rows}
                    expected = intervals[(intervals.measure == research) & (intervals.level == level)]
                    equal(f'{method}_{level}_lower', [actual[c]['lower'] for c in expected.canonical_id], expected.lower_eV)
                    equal(f'{method}_{level}_upper', [actual[c]['upper'] for c in expected.canonical_id], expected.upper_eV)
            for window, bounds in engine.bundle.property(prop)['windows'].items():
                for method in STRATEGIES:
                    actual = rank_response(response, engine.bundle.property(prop), bounds, 20, method)
                    expected = rankings[(rankings.window == window) & (rankings.method == method)].sort_values('rank')
                    assert [r['canonical_id'] for r in actual['rankings']] == expected.canonical_id.tolist(), (window, method)
                    for budget in [10, 20, 50]:
                        assert {r['canonical_id'] for r in actual['rankings'][:budget]} == set(expected.loc[expected[f'selected_K{budget}'], 'canonical_id'])
        for i in [0, len(reference) // 4, len(reference) // 2, len(reference) - 1]:
            single = engine.predict(prop, [{'formula': reference.original_formula.iloc[i]}], requested_outputs=['base', 'ensemble', 'members', 'error_scale', 'analogue', 'support', 'projection'])['results'][0]
            assert single['point'] == rows[i]['point']
            assert single['uncertainty']['ensemble_members'] == rows[i]['uncertainty']['ensemble_members']
        checks[prop] = {'compositions': len(rows), 'maximum_absolute_differences': maxima, 'all_enabled_frozen_capabilities_passed': True,
                        'anchors_complete_rankings_and_K10_K20_K50_exact': prop == BANDGAP, 'single_batch_parity_verified': True}
write_json(OUT / 'parity.json', {'passed': True, 'properties': checks, 'target_CSV_loaders_pickle_and_fit_methods_blocked': True,
                               'protected_outcomes_loaded': False, 'scientific_evaluation_repeated': False, 'script_sha256': sha(Path(__file__)),
                               'bundle_manifest_sha256': receipt['manifest_sha256'], 'classifier_CSV_tolerance': 1e-7, 'other_rtol_atol': 1e-12,
                               'native_classifier_scores_exact_to_trusted_original': True,
                               'engine_code_sha256': {p.name: sha(p) for p in (ROOT / 'inference/bandgap_engine').glob('*.py')},
                               'ranking_identity_tolerance': 'exact; no tolerance for anchors, order or selected identities'})
print(json.dumps(checks, indent=2))
