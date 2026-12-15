"""heldout inference and model preparation. Protected query targets are never accepted."""

import json
import pickle
import time

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import Pipeline

from .baselines import chemical_metadata, make_model, nonnegative, training_development
from .data import audit_rows, load_official, sha256, write_json
from .features import load_features
from .generalisation_design import descriptor_variants, element_mask, ids_hash, matched_control
from .analogy_matching import correction, select_anchors
from .analogy_statistics import dependence_blocks
from .analogy import load_inputs
from .uncertainty import PredictedGapScale

OUTCOME_COLUMNS = {'gap_eV', 'target', 'target_valid', 'actual_zero', 'absolute_error_eV', 'hit'}


def identities_and_features(root):
    raw, provenance = load_official(root)
    # Mask the complete target column before chemistry parsing. It never reaches inference.
    raw = raw[['composition']].assign(**{'gap expt': 0.})
    identities = audit_rows(raw).drop(columns=['gap_eV', 'target_valid'])
    return identities, load_features(root, identities), provenance


def aligned(rows, features, query):
    position = {identity: i for i, identity in enumerate(rows.sample_id)}
    index = [position[identity] for identity in query.sample_id]
    return {name: values[index] for name, values in features.items()}


def trusted_model(root, item):
    path = root / item['path']
    if sha256(path) != item['sha256']:
        raise ValueError('Frozen model checksum mismatch')
    return pickle.loads(path.read_bytes())


def prepare_models(root, out, config):
    """Training/development only, including exact historical replay checks before test generation."""
    started = time.perf_counter()
    rows, features, roles, pairs, _, definitions = load_inputs(root)
    baseline = json.loads((root / 'configs/baselines.json').read_text())
    m4 = json.loads((root / 'results/analogy/final_method_freeze.json').read_text())['specification']
    local = out / 'local'
    local.mkdir(parents=True, exist_ok=True)
    registry, fits, classification = {}, [], []
    variants = descriptor_variants(definitions)
    old2 = pd.read_csv(root / 'results/baselines/local/development_predictions.csv')
    old3 = pd.read_csv(root / 'results/generalisation/local/predictions.csv')
    old3_fits = {item['experiment']: item for item in json.loads((root / 'results/generalisation/fits.json').read_text())['fits']}
    old3_partitions = pd.read_csv(root / 'results/generalisation/local/partitions.csv')
    classifier_lineage = []

    def register(key, path, representation, indices=None, **metadata):
        item = {'path': str(path.relative_to(root)), 'sha256': sha256(path), 'representation': representation,
                'indices': indices, **metadata}
        registry[key] = item
        return item

    def refit_verified(name, train, dev, rep, expected, indices=None):
        train_x, dev_x = aligned(rows, features, train)[rep], aligned(rows, features, dev)[rep]
        if indices is not None:
            train_x, dev_x = train_x[:, indices], dev_x[:, indices]
        estimator = make_model('xgboost', {'max_depth': 6}, baseline)
        tick = time.perf_counter()
        estimator.fit(train_x, train.gap_eV)
        actual = nonnegative(estimator.predict(dev_x))
        compare = pd.DataFrame({'sample_id': dev.sample_id, 'predicted_gap_eV': actual}).sort_values('sample_id')
        expected = expected.sort_values('sample_id')
        if compare.sample_id.tolist() != expected.sample_id.tolist():
            raise ValueError('Historical development populations differ')
        np.testing.assert_allclose(compare.predicted_gap_eV, expected.predicted_gap_eV, rtol=1e-12, atol=1e-12)
        path = local / (name + '.pkl')
        path.write_bytes(pickle.dumps(estimator, protocol=5))
        fits.append({'name': name, 'fit_verify_seconds': time.perf_counter() - tick,
                     'train_records': len(train), 'train_compositions': train.canonical_id.nunique(),
                     'train_ids_sha256': ids_hash(train.sample_id), 'development_predictions_verified': True,
                     'maximum_development_prediction_difference_eV': float(np.abs(compare.predicted_gap_eV.to_numpy() - expected.predicted_gap_eV.to_numpy()).max())})
        return register(name, path, rep, indices, training_ids_sha256=ids_hash(train.sample_id), development_verified=True)

    for regime, assignment in roles.groupby('regime', sort=True):
        train, dev = training_development(rows, assignment)
        for name, suffix in [('base_xgboost', 'base'), ('historical_knn', 'knn')]:
            path = root / 'results/analogy/local' / m4['model_files'][f'{regime}__primary__{suffix}']
            register(regime + '__' + name, path, 'magpie_safe', training_ids_sha256=ids_hash(train.sample_id), source='analogy_frozen')
        for rep in ['fractions', 'combined']:
            name = regime + '__' + rep + '_xgboost'
            path = root / 'results/baselines/local' / f'{regime}_{rep}_xgboost_primary.pkl'
            expected = old2[(old2.regime == regime) & (old2.model == 'xgboost') & (old2.representation == rep) & (old2.sensitivity == 'primary')]
            if path.exists():
                selected = next(item for item in json.loads((root / 'results/baselines/search_results.json').read_text())['selected_fits'] if item['regime'] == regime and item['representation'] == rep and item['model'] == 'xgboost' and item['sensitivity'] == 'primary')
                if sha256(path) != selected['model_sha256']:
                    raise ValueError('Historical M2 model bytes differ; investigate before protected generation')
                item = register(name, path, rep, training_ids_sha256=ids_hash(train.sample_id), source='M2_frozen')
                values = nonnegative(trusted_model(root, item).predict(aligned(rows, features, dev)[rep]))
                compare = pd.Series(values, index=dev.sample_id).sort_index()
                np.testing.assert_allclose(compare, expected.set_index('sample_id').predicted_gap_eV.sort_index(), rtol=1e-12, atol=1e-12)
            else:
                refit_verified(name, train, dev, rep, expected)
        for variant in config['secondary_ablation_variants']:
            spec = variants[variant]
            expected = old3[old3.experiment == f'{regime}__ablation__{variant}']
            refit_verified(regime + '__' + variant, train, dev, 'magpie_safe', expected, spec['indices'])
        for element in config['element_holdouts']:
            mask = element_mask(aligned(rows, features, train)['fractions'], element)
            excluded = train.loc[~mask]
            query = dev.loc[element_mask(aligned(rows, features, dev)['fractions'], element)]
            populations = {'excluded': excluded, **{f'control_{seed}': matched_control(train, excluded, seed, held_ids=set(train.loc[mask, 'canonical_id'])) for seed in config['element_control_seeds']}}
            for rep in config['element_representations']:
                prefix = f'{regime}__element_{element}__{rep}__'
                registry[prefix + 'inclusive'] = registry[regime + '__' + ('base_xgboost' if rep == 'magpie_safe' else 'fractions_xgboost')]
                for condition, fitting in populations.items():
                    name = prefix + condition
                    saved_ids = set(old3_partitions.loc[(old3_partitions.experiment == name) & (old3_partitions.role == 'train'), 'sample_id'])
                    if set(fitting.sample_id) != saved_ids or ids_hash(fitting.sample_id) != old3_fits[name]['train_ids_sha256']:
                        raise ValueError('Reconstructed element population differs from generalisation')
                    if condition == 'excluded' and element_mask(aligned(rows, features, fitting)['fractions'], element).any():
                        raise ValueError('Held element present in fitting')
                    refit_verified(name, fitting, query, rep, old3[old3.experiment == name])
        for window, limits in config['windows_eV'].items():
            from xgboost import XGBClassifier

            labels = train.assign(member=train.gap_eV.between(*limits, inclusive='both')).groupby('canonical_id').member.agg(['min', 'max'])
            allowed = labels.index[labels['min'] == labels['max']]
            units = train[train.canonical_id.isin(allowed)].drop_duplicates('canonical_id').sort_values('canonical_id')
            target = labels.loc[units.canonical_id, 'min'].astype(int).to_numpy()
            if len(np.unique(target)) != 2:
                raise ValueError('Window classifier lacks both training classes')
            model = Pipeline([('imputer', SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True)),
                              ('model', XGBClassifier(**config['classifier_parameters']))])
            tick = time.perf_counter()
            model.fit(aligned(rows, features, units)['magpie_safe'], target)
            name = f'{regime}__classifier_{window}'
            path = local / (name + '.pkl')
            path.write_bytes(pickle.dumps(model, protocol=5))
            register(name, path, 'magpie_safe', training_ids_sha256=ids_hash(units.sample_id), source='heldout_unique_composition_classifier')
            fits.append({'name': name, 'fit_verify_seconds': time.perf_counter() - tick, 'train_records': len(units),
                         'train_compositions': len(units), 'excluded_membership_ambiguous_compositions': len(labels) - len(units),
                         'positive_training_compositions': int(target.sum())})
            lineage = units[['sample_id', 'canonical_id', 'chemical_system']].copy()
            lineage['regime'], lineage['window'], lineage['binary_target'] = regime, window, target
            classifier_lineage.append(lineage)
            score = model.predict_proba(aligned(rows, features, dev)['magpie_safe'])[:, 1]
            dv = dev.assign(score=score, member=dev.gap_eV.between(*limits)).groupby('canonical_id').agg(score=('score', 'first'), low=('member', 'min'), high=('member', 'max'))
            dv = dv[dv.low == dv.high]
            y, p = dv.low.astype(int), dv.score
            classification.append({'regime': regime, 'window': window, 'records': len(dv), 'compositions': len(dv),
                                   'average_precision': float(average_precision_score(y, p)), 'roc_auc': float(roc_auc_score(y, p)),
                                   'brier': float(brier_score_loss(y, p)), 'log_loss': float(log_loss(y, p)),
                                   'training_ambiguous_excluded': len(labels) - len(units), 'probability_calibration_claimed': False})
            for threshold in config['classifier_thresholds']:
                chosen = p >= threshold
                tp, fp, fn = int((chosen & y.astype(bool)).sum()), int((chosen & ~y.astype(bool)).sum()), int((~chosen & y.astype(bool)).sum())
                classification.append({'regime': regime, 'window': window, 'threshold': threshold, 'records': len(dv), 'compositions': len(dv),
                                       'precision': tp / (tp + fp) if tp + fp else None, 'recall': tp / (tp + fn) if tp + fn else None,
                                       'selected_compositions': int(chosen.sum())})
    pd.concat(classifier_lineage).to_csv(local / 'classifier_lineage.csv', index=False)
    pd.DataFrame(classification).to_csv(out / 'development_classification.csv', index=False)
    write_json(out / 'model_registry.json', {'models': registry})
    write_json(out / 'preparation.json', {'runtime_seconds': time.perf_counter() - started, 'fits': fits,
               'configuration_sha256': sha256(root / 'configs/heldout.json'), 'protected_labels_used': False})
    return registry


def predict_queries(root, regime, query, query_features, train, train_features, pairs, registry, config):
    if OUTCOME_COLUMNS & set(query.columns):
        raise ValueError('Outcome-bearing query rejected by prediction interface')
    if set(query.canonical_id) & set(train.canonical_id) or set(query.sample_id) & set(train.sample_id):
        raise ValueError('Canonical/source overlap between query and fitting population')
    if any(len(x) != len(query) for x in query_features.values()):
        raise ValueError('Query-feature alignment failure')
    m4 = json.loads((root / 'results/analogy/final_method_freeze.json').read_text())['specification']
    metadata = chemical_metadata(query, train, pairs)
    outputs, predicted = [], {}
    for method in ['base_xgboost', 'fractions_xgboost', 'combined_xgboost', 'historical_knn', *config['secondary_ablation_variants']]:
        item = registry[f'{regime}__{method}']
        x = query_features[item['representation']]
        if item['indices'] is not None:
            x = x[:, item['indices']]
        raw = trusted_model(root, item).predict(x)
        predicted[method] = nonnegative(raw)
        block = metadata.copy()
        block['method'], block['regime'] = method, regime
        block['predicted_gap_eV'], block['unclipped_gap_eV'] = predicted[method], raw
        outputs.append(block)
    links, candidates, scale = select_anchors(train, query, train_features['magpie_safe'], query_features['magpie_safe'], train_features['fractions'], query_features['fractions'], pairs)
    strict, generic = links[links.kind == 'strict'].set_index('query_id'), links[links.kind == 'generic'].set_index('query_id')
    values = pd.read_csv(root / 'results/analogy/local/anchor_values.csv')
    values = values[(values.regime == regime) & (values.sensitivity == 'primary')].set_index('canonical_id')
    sa, ga = query.canonical_id.map(strict.anchor_id), query.canonical_id.map(generic.anchor_id)
    base = predicted['base_xgboost']
    predicted['pure_strict'] = nonnegative(sa.map(values.anchor_gap_eV).fillna(float(train.gap_eV.median())))
    predicted['generic_one'] = nonnegative(ga.map(values.anchor_gap_eV))
    selected = m4['selected_methods']['correction'][regime]
    predicted['strict_selected'] = correction(base, sa.map(values.anchor_residual_eV), selected['strict_alpha'])
    predicted['generic_selected'] = correction(base, ga.map(values.anchor_residual_eV), selected['generic_alpha'])
    members = []
    for seed in m4['configuration']['ensemble_seeds']:
        path = root / 'results/analogy/local' / m4['model_files'][f'{regime}__primary__ensemble_{seed}']
        if sha256(path) != m4['model_sha256'][path.name]:
            raise ValueError('Frozen ensemble member changed')
        members.append(nonnegative(pickle.loads(path.read_bytes()).predict(query_features['magpie_safe'])))
    members = np.asarray(members)
    predicted['ensemble_mean'] = members.mean(axis=0)
    for method in ['pure_strict', 'generic_one', 'strict_selected', 'generic_selected', 'ensemble_mean']:
        block = metadata.copy()
        block['method'], block['regime'] = method, regime
        block['predicted_gap_eV'], block['unclipped_gap_eV'] = predicted[method], predicted[method]
        outputs.append(block)
    quantities = metadata.copy()
    quantities['regime'], quantities['base_eV'] = regime, base
    quantities['pure_strict_eV'], quantities['strict_selected_eV'] = predicted['pure_strict'], predicted['strict_selected']
    quantities['strict_anchor_id'], quantities['generic_anchor_id'] = sa, ga
    quantities['strict_anchor_count'] = query.canonical_id.map(strict.anchor_count).fillna(0).astype(int)
    quantities['ensemble_sd'] = members.std(axis=0, ddof=1)
    quantities['fraction_distance'] = cdist(query_features['fractions'], train_features['fractions'][~train.canonical_id.duplicated()], metric='cityblock').min(axis=1)
    quantities['robust_distance'] = query.canonical_id.map(generic.distance).to_numpy()
    quantities['predicted_gap_proxy'] = base
    fitted = json.loads((root / 'results/analogy/local' / f'{regime}__primary__error_bins.json').read_text())
    scale_model = PredictedGapScale()
    scale_model.bins_, scale_model.global_scale_ = fitted['bins'], fitted['global_scale_eV']
    quantities['predicted_gap_scale'] = scale_model.predict(base)
    quantities['predicted_bin'] = np.searchsorted(config['predicted_gap_bin_edges_eV'][1:], base, side='right')
    for window in config['windows_eV']:
        item = registry[f'{regime}__classifier_{window}']
        quantities[f'classifier_{window}'] = trusted_model(root, item).predict_proba(query_features['magpie_safe'])[:, 1]
    blocks = []
    for kind, combine in [('analogue_graph', False), ('systems_and_anchors', True)]:
        assignment = dependence_blocks(train, query, pairs, links, combine)
        blocks.extend({'regime': regime, 'kind': kind, 'canonical_id': identity, 'block_id': value} for identity, value in assignment.items())
    links['regime'], candidates['regime'] = regime, regime
    return pd.concat(outputs, ignore_index=True), quantities, links, candidates, pd.DataFrame(blocks), members, scale


def element_predictions(root, regime, query, query_features, registry, config):
    if OUTCOME_COLUMNS & set(query):
        raise ValueError('Element query carries outcomes')
    output = []
    for element in config['element_holdouts']:
        mask = element_mask(query_features['fractions'], element)
        selected = query.loc[mask]
        for rep in config['element_representations']:
            for condition in ['inclusive', 'excluded', *[f'control_{s}' for s in config['element_control_seeds']]]:
                name = f'{regime}__element_{element}__{rep}__{condition}'
                item = registry[name]
                raw = trusted_model(root, item).predict(query_features[rep][mask])
                block = selected.copy()
                block['regime'], block['element'], block['representation'], block['condition'] = regime, element, rep, condition
                block['predicted_gap_eV'], block['unclipped_gap_eV'] = nonnegative(raw), raw
                output.append(block)
    return pd.concat(output, ignore_index=True)
