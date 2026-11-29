"""Export trusted frozen fits to a separate local native bundle; never fit predictive models."""

import json
import pickle
import tempfile
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from bandgap_engine.artifacts import sha, stable_hash, write_json
from bandgap_engine.schemas import BANDGAP, TC
from sklearn.impute import SimpleImputer

from bandgap_atlas.domains import SupportScaler

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / 'artifacts/local/m7-reference-v1'


def read(path):
    return json.loads((ROOT / path).read_text())


def csv(path):
    return pd.read_csv(ROOT / path, keep_default_na=False, float_precision='round_trip')


def verify_history():
    inventory = read('results/milestone7/historical_inventory.json')
    for name, expected in inventory['sha256'].items():
        if sha(ROOT / name) != expected:
            raise RuntimeError(f'Historical scientific evidence changed: {name}')
    # Verify original nontracked inference dependencies explicitly as well.
    for name, expected in read('results/milestone4/manifest.json')['local_sha256'].items():
        assert sha(ROOT / 'results/milestone4/local' / name) == expected
    for name, expected in read('results/features/quality.json')['cache_sha256'].items():
        assert sha(ROOT / 'results/features/cache' / name) == expected
    design = read('results/superconductivity/design_freeze.json')['specification']
    for name, expected in design['cache_sha256'].items():
        assert sha(ROOT / 'results/superconductivity/local/features' / name) == expected
    for key, filename in [('roles_sha256', 'roles.csv'), ('identities_sha256', 'identities.csv'), ('lineage_sha256', 'measurement_lineage.csv')]:
        assert sha(ROOT / 'results/superconductivity/local' / filename) == design[key]
    for key in ['artifacts_sha256', 'auxiliary_sha256']:
        for name, expected in read('results/milestone5/prediction_commitment.json')[key].items():
            assert sha(ROOT / 'results/milestone5/local' / name) == expected
    m4 = read('results/milestone4/final_method_freeze.json')['specification']
    for name, expected in m4['model_sha256'].items():
        assert sha(ROOT / 'results/milestone4/local' / name) == expected
    for item in read('results/milestone5/model_registry.json')['models'].values():
        assert sha(ROOT / item['path']) == item['sha256']
    tc = read('results/superconductivity/model_manifest.json')['models']
    for item in tc.values():
        assert sha(ROOT / 'results/superconductivity/local' / item['filename']) == item['sha256']
    for name, expected in read('results/superconductivity/method_freeze.json')['specification']['local_sha256'].items():
        assert sha(ROOT / 'results/superconductivity/local' / name) == expected


def trusted(path, expected):
    path = ROOT / path
    if sha(path) != expected:
        raise RuntimeError('Original frozen artifact mismatch')
    return pickle.loads(path.read_bytes())  # Offline allowlisted packaging only, never requests.


def export_model(directory, filename, original_path, expected, classifier=False):
    pipeline = trusted(original_path, expected)
    imputer = pipeline.named_steps['imputer']
    estimator = pipeline.named_steps['model']
    assert isinstance(imputer, SimpleImputer) and imputer.strategy == 'median' and imputer.keep_empty_features
    statistics = imputer.statistics_.tolist()
    assert np.isfinite(statistics).all()
    estimator.get_booster().save_model(directory / filename)
    return {'file': filename, 'classifier': classifier, 'original_sha256': expected,
            'imputer': {'strategy': 'median', 'keep_empty_features': True, 'add_indicator': imputer.add_indicator,
                        'statistics': statistics, 'indicator_features': imputer.indicator_.features_.tolist() if imputer.add_indicator else []}}


def projection_state(scaled):
    # Separate display-only projection; no target/model/ranking changes.
    mean = scaled.mean(axis=0)
    _, singular, vt = np.linalg.svd(scaled - mean, full_matrices=False)
    components = vt[:2].copy()
    for component in components:
        if component[np.abs(component).argmax()] < 0:
            component *= -1
    return mean, components, (singular[:2] ** 2 / (singular ** 2).sum())


def build():
    verify_history()
    directory = Path(tempfile.mkdtemp(prefix='serving-export-', dir=ROOT / '.cache'))
    definitions = read('results/features/feature_manifest.json')['features']
    feature_signature = [[d['name'], d['source_table_sha256']] for d in definitions if 'magpie_safe' in d['active_in']]
    m4 = read('results/milestone4/final_method_freeze.json')['specification']
    m5 = read('results/milestone5/model_registry.json')['models']
    tc_manifest = read('results/superconductivity/model_manifest.json')['models']
    seeds = m4['configuration']['ensemble_seeds']
    properties = {}
    for prop in [BANDGAP, TC]:
        prefix = 'bandgap' if prop == BANDGAP else 'tc'
        models = {}
        if prop == BANDGAP:
            entries = {'base': m5['chemical_system__base_xgboost']}
            entries.update({f'ensemble_{seed}': {'path': 'results/milestone4/local/' + m4['model_files'][f'chemical_system__primary__ensemble_{seed}'],
                           'sha256': m4['model_sha256'][m4['model_files'][f'chemical_system__primary__ensemble_{seed}']]} for seed in seeds})
            entries.update({f'classifier_{window}': m5[f'chemical_system__classifier_{window}'] for window in ['primary', 'narrow', 'broad']})
            for name, item in entries.items():
                models[name] = export_model(directory, f'{prefix}_{name}.ubj', item['path'], item['sha256'], name.startswith('classifier'))
            index = csv('results/features/cache/row_index.csv')
            metadata = pd.read_csv(ROOT / 'data/processed/audited_compositions.csv', usecols=['sample_id', 'original_formula'], keep_default_na=False)
            roles = csv('results/baselines/local/active_roles.csv')
            roles = roles[roles.regime == 'chemical_system']
            known = roles.merge(metadata[['sample_id', 'original_formula']], on='sample_id', validate='one_to_one')
            units = known[known.role == 'train'].drop_duplicates('canonical_id').sort_values('canonical_id')
            position = index.reset_index().set_index('sample_id')['index']
            magpie = np.load(ROOT / 'results/features/cache/magpie_safe.npy')[position.loc[units.sample_id]]
            fractions = np.load(ROOT / 'results/features/cache/fractions.npy')[position.loc[units.sample_id]]
            # Export the original training-only anchor transform, with its saved centre/scale checked exactly.
            imputer = SimpleImputer(strategy='median', keep_empty_features=True).fit(magpie)
            filled = imputer.transform(magpie)
            scaler = SupportScaler(robust=True, floor_fraction=.01).fit(filled)
            original_scale = read('results/milestone5/local/chemical_system__anchor_scale.json')
            np.testing.assert_array_equal(scaler.center_, original_scale['centre'])
            np.testing.assert_array_equal(scaler.scale_, original_scale['scale'])
            anchors = csv('results/milestone4/local/anchor_values.csv')
            anchors = anchors[(anchors.regime == 'chemical_system') & (anchors.sensitivity == 'primary')].set_index('canonical_id').loc[units.canonical_id]
            anchor_state = anchors[['anchor_gap_eV', 'anchor_min_eV', 'anchor_max_eV', 'anchor_residual_eV', 'anchor_records']].to_dict('records')
            scale = read('results/milestone4/local/chemical_system__primary__error_bins.json')
            error_model = {'edges': [.25, .75, 1.5, 2.5], 'scales': [b['scale_eV'] for b in scale['bins']], 'floor': .05}
            quantiles = csv('results/milestone4/reserved_calibration_quantiles.csv')
            adaptive = csv('results/milestone5/secondary_calibration_quantiles.csv')
            radius = {str(row.level): row.quantile for row in quantiles[quantiles.regime == 'chemical_system'].itertuples()}
            adaptive_radius = {str(row.level): row.quantile for row in adaptive[adaptive.regime == 'chemical_system'].itertuples()}
            config = read('configs/milestone5.json')
            standard_receipt = read('results/milestone4/reserved_calibration.json')
            assert sha(ROOT / 'results/milestone4/reserved_calibration_quantiles.csv') == standard_receipt['quantiles_sha256']
            assert sha(ROOT / 'results/milestone5/secondary_calibration_quantiles.csv') == read('results/milestone5/secondary_calibration_receipt.json')['quantiles_sha256']
            extras = {'analogue_alpha': .5, 'anchor_state': anchor_state, 'pure_fallback': 0., 'standard_radii': radius, 'adaptive_quantiles': adaptive_radius,
                      'adaptive_floor': config['adaptive_scale_floor_eV'], 'windows': config['windows_eV'], 'screening_lambda': 2.,
                      'capabilities': ['base', 'ensemble', 'members', 'error_scale', 'analogue', 'intervals', 'adaptive_intervals', 'classifiers', 'support', 'projection', 'network', 'ranking']}
            # The pure-analogue median is an original training-only quantity, not recomputed from any held-out labels.
            raw_fallback = csv('results/milestone4/local/anchor_values.csv')
            assert (raw_fallback[(raw_fallback.regime == 'chemical_system') & (raw_fallback.sensitivity == 'primary')].anchor_gap_eV.median()) == 0.
            unit, display, estimand = 'eV', 'Experimental electronic band gap', 'reported experimental band gap; retained source-measurement fitting'
            dataset, freeze_path = '10.1021/acs.jpclett.8b00124', 'results/milestone5/method_freeze.json'
            warning = 'Composition alone does not determine phase, structure or conductivity; retrospective screening performance is not guaranteed for a new pool.'
        else:
            for name in ['base', *[f'ensemble_{seed}' for seed in seeds]]:
                item = tc_manifest[name]
                models[name] = export_model(directory, f'{prefix}_{name}.ubj', 'results/superconductivity/local/' + item['filename'], item['sha256'])
            known = csv('results/superconductivity/local/identities.csv').merge(csv('results/superconductivity/local/roles.csv')[['canonical_id', 'role']], on='canonical_id', validate='one_to_one')
            training = csv('results/superconductivity/local/training_units.csv')
            units = known.set_index('canonical_id').loc[training.canonical_id].reset_index()
            reference_item = tc_manifest['distance_reference']
            reference = trusted('results/superconductivity/local/' + reference_item['filename'], reference_item['sha256'])
            imputer, scaler = reference['imputer'], reference['scaler']
            position = known.reset_index().set_index('canonical_id')['index']
            magpie = np.load(ROOT / 'results/superconductivity/local/features/magpie_safe.npy')[position.loc[training.canonical_id]]
            filled = imputer.transform(magpie)
            fractions = reference['fractions']
            np.testing.assert_array_equal(scaler.transform(filled), reference['scaled_training'])
            fitted = read('results/superconductivity/local/error_scale.json')
            error_model = {'edges': fitted['edges_K'], 'scales': [b['scale_K'] for b in fitted['bins']], 'floor': fitted['floor_K']}
            extras = {'capabilities': ['base', 'ensemble', 'members', 'error_scale', 'support', 'projection'], 'windows': {}}
            unit, display, estimand = 'K', 'Superconducting critical temperature', 'median reported critical temperature within known-superconductor sampling'
            dataset, freeze_path = '10.24432/C53P47', 'results/superconductivity/method_freeze.json'
            warning = 'Known-superconductor conditional regression. A predicted critical temperature does not establish superconductivity; structure and pressure metadata are absent.'
        scaled = scaler.transform(filled)
        mean, components, explained = projection_state(scaled)
        arrays_file = f'{prefix}_reference.npz'
        np.savez(directory / arrays_file, fractions=fractions, scaled_training=scaled, imputer=imputer.statistics_, centre=scaler.center_, scale=scaler.scale_,
                 minimum=filled.min(axis=0), maximum=filled.max(axis=0), pca_mean=mean, pca_components=components, pca_variance_ratio=explained)
        identities = [{'canonical_id': row.canonical_id, 'formula': row.original_formula, 'chemical_system': row.chemical_system} for row in units.itertuples()]
        cohort = known.groupby('canonical_id', sort=True).role.agg(lambda s: sorted(set(s))).to_dict()
        model_version = 'bandgap-m5-system-v1' if prop == BANDGAP else 'tc-m6-system-v1'
        properties[prop] = {'property_id': prop, 'display_name': display, 'units': unit, 'target_estimand': estimand, 'dataset_doi': dataset,
                            'model_version': model_version,
                            'dataset_provenance': {'dataset_id': 'matbench_expt_gap' if prop == BANDGAP else 'uci_superconductivity_464',
                                'source_url': 'https://hackingmaterials.lbl.gov/matminer/dataset_summary.html#matbench-expt-gap' if prop == BANDGAP else 'https://archive.ics.uci.edu/dataset/464/superconductivty+data',
                                'attribution': 'Zhuo, Mansouri Tehrani and Brgoch (2018); Matbench/Matminer curation' if prop == BANDGAP else 'Hamidieh, K. (2018), Superconductivty Data, UCI Machine Learning Repository, DOI 10.24432/C53P47',
                                'source_licence': 'Upstream record/model/service rights unresolved' if prop == BANDGAP else 'CC BY 4.0 as stated by UCI; original source-chain/model/service review remains',
                                'licence_url': None if prop == BANDGAP else 'https://creativecommons.org/licenses/by/4.0/',
                                'raw_sha256': read('results/features/quality.json')['raw_sha256'] if prop == BANDGAP else read('configs/superconductivity.json')['raw_sha256'],
                                'adaptations': 'Canonical grouping, separate scientific roles, fixed feature generation, frozen trained models and local inference; Tc uses composition-median fitting. No endorsement.'},
                            'canonicalisation': 'legacy-rational-1e8' if prop == BANDGAP else 'exact-decimal-rational',
                            'models': models, 'arrays': arrays_file, 'training': identities, 'cohorts': cohort, 'ensemble_members': [f'ensemble_{seed}' for seed in seeds],
                            'ensemble_ddof': 1, 'error_model': error_model, 'research_freeze_sha256': sha(ROOT / freeze_path),
                            'training_identity_sha256': stable_hash([x['canonical_id'] for x in identities]), 'required_warning': warning,
                            'licensing': 'Local authorised inference only; restricted bundles/reference data excluded from Git; no public model/service clearance.',
                            'projection': {'method': 'training-only robust-scaled PCA, display only', 'dimensions': 2, 'variance_ratio': explained.tolist()}, **extras}
    evidence = read('results/milestone7/research_evidence.json')
    write_json(directory / 'evidence.json', evidence)
    files = {p.name: sha(p) for p in directory.iterdir()}
    manifest = {'schema_version': '1.0.0', 'engine_version': '1.0.0', 'bundle_version': 'm7-reference-v1', 'properties': properties,
                'feature_signature': feature_signature, 'feature_signature_sha256': stable_hash(feature_signature), 'files_sha256': files,
                'runtime_versions': {p: version(p) for p in ['numpy', 'pandas', 'xgboost', 'scikit-learn', 'matminer', 'pymatgen', 'pymatgen-core']}}
    write_json(directory / 'manifest.json', manifest)
    if DESTINATION.exists():
        if (DESTINATION / 'manifest.json').read_bytes() != (directory / 'manifest.json').read_bytes():
            raise RuntimeError(f'Existing bundle differs; preserve it and inspect scratch export {directory}')
    else:
        DESTINATION.parent.mkdir(parents=True, exist_ok=True)
        directory.rename(DESTINATION)
    for name, expected in manifest['files_sha256'].items():
        if sha(DESTINATION / name) != expected:
            raise RuntimeError('Existing serving artifact differs from the verified export; preserve and investigate it.')
    receipt = {'bundle_version': manifest['bundle_version'], 'manifest_sha256': sha(DESTINATION / 'manifest.json'),
               'models_exported': sum(len(p['models']) for p in properties.values()), 'native_models_and_state_exported_without_predictor_refit': True,
               'bundle_bytes': sum(p.stat().st_size for p in DESTINATION.iterdir()), 'files_sha256': {p.name: sha(p) for p in DESTINATION.iterdir()},
               'research_freezes': {prop: spec['research_freeze_sha256'] for prop, spec in properties.items()},
               'package_code_sha256': {p.name: sha(p) for p in (ROOT / 'inference/bandgap_engine').glob('*.py')}}
    write_json(ROOT / 'results/milestone7/bundle_receipt.json', receipt)
    print(json.dumps({k: receipt[k] for k in ['models_exported', 'bundle_bytes', 'manifest_sha256']}))


if __name__ == '__main__':
    build()
