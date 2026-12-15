"""Composition-only anchors and chemical-system cross-fitted training residuals."""

import time

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold

from .analogues import graph_summary, training_pairs
from .baselines import make_model, nonnegative
from .domains import SupportScaler
from .generalisation_design import ids_hash


def grouped_folds(train, folds, seed):
    if train.chemical_system.nunique() < folds:
        raise ValueError('Insufficient chemical systems for fixed OOF folds')
    splitter = GroupKFold(folds, shuffle=True, random_state=seed)
    return list(splitter.split(train, groups=train.chemical_system))


def crossfit(train, x, baseline_config, config, forbidden=frozenset()):
    if set(train.sample_id) & set(forbidden) or train.sample_id.duplicated().any():
        raise ValueError('Protected/duplicate training source in OOF generation')
    if len(x) != len(train):
        raise ValueError('OOF feature alignment mismatch')
    output, lineage, fits = [], [], []
    for fold, (a, b) in enumerate(grouped_folds(train, config['oof_folds'], config['oof_seed'])):
        fitting, query = train.iloc[a], train.iloc[b]
        if set(fitting.chemical_system) & set(query.chemical_system):
            raise ValueError('OOF system leakage')
        if set(fitting.canonical_id) & set(query.canonical_id):
            raise ValueError('OOF canonical leakage')
        model = make_model('xgboost', config['xgboost_parameters'], baseline_config)
        started = time.perf_counter()
        model.fit(x[a], fitting.gap_eV)
        raw = model.predict(x[b])
        block = query[['sample_id', 'canonical_id', 'chemical_system', 'gap_eV']].copy()
        block['oof_prediction_eV'], block['oof_unclipped_eV'] = nonnegative(raw), raw
        block['residual_eV'] = block.gap_eV - block.oof_prediction_eV
        block['fold'], block['prediction_origin'] = fold, 'system_grouped_OOF'
        block['fitting_ids_sha256'] = ids_hash(fitting.sample_id)
        output.append(block)
        part = train[['sample_id', 'canonical_id', 'chemical_system']].copy()
        part['fold'], part['role'] = fold, np.where(np.isin(np.arange(len(train)), a), 'fit', 'oof')
        lineage.append(part)
        fits.append({'fold': fold, 'fit_records': len(a), 'oof_records': len(b),
                     'fit_compositions': fitting.canonical_id.nunique(),
                     'fit_systems': fitting.chemical_system.nunique(),
                     'fitting_ids_sha256': ids_hash(fitting.sample_id),
                     'oof_ids_sha256': ids_hash(query.sample_id), 'fit_predict_seconds': time.perf_counter() - started})
    predicted = pd.concat(output, ignore_index=True)
    if predicted.sample_id.duplicated().any() or set(predicted.sample_id) != set(train.sample_id):
        raise ValueError('Incomplete OOF residual coverage')
    return predicted, pd.concat(lineage, ignore_index=True), fits


def select_anchors(train, query, train_magpie, query_magpie, train_fraction, query_fraction,
                   pairs, floor=.01):
    """Do not read any targets. Return one strict and generic anchor per query where possible."""
    if set(train.canonical_id) & set(query.canonical_id):
        raise ValueError('Equivalent query composition present in anchor training')
    ti = np.flatnonzero(~train.canonical_id.duplicated().to_numpy())
    qi = np.flatnonzero(~query.canonical_id.duplicated().to_numpy())
    train_ids = train.iloc[ti].canonical_id.to_numpy()
    query_ids = query.iloc[qi].canonical_id.to_numpy()
    # Canonical sort supplies stable final ties independently of source order.
    order = np.argsort(train_ids)
    ti, train_ids = ti[order], train_ids[order]
    imputer = SimpleImputer(strategy='median', keep_empty_features=True)
    a, b = imputer.fit_transform(train_magpie[ti]), imputer.transform(query_magpie[qi])
    scaler = SupportScaler(robust=True, floor_fraction=floor).fit(a)
    rms = cdist(scaler.transform(b), scaler.transform(a)) / np.sqrt(a.shape[1])
    fraction = cdist(query_fraction[qi], train_fraction[ti], metric='cityblock')
    neighbours = {}
    for edge in pairs.itertuples():
        neighbours.setdefault(edge.id_a, {})[edge.id_b] = edge.substitution
        neighbours.setdefault(edge.id_b, {})[edge.id_a] = edge.substitution
    output, candidates = [], []
    for i, identity in enumerate(query_ids):
        allowed = neighbours.get(identity, {})
        strict = [j for j, anchor in enumerate(train_ids) if anchor in allowed]
        for kind, eligible in [('strict', strict), ('generic', list(range(len(train_ids))))]:
            ranked = sorted(eligible, key=lambda j: (rms[i, j], fraction[i, j], train_ids[j]))
            if ranked:
                j = ranked[0]
                output.append({'query_id': identity, 'anchor_id': train_ids[j], 'kind': kind,
                               'distance': rms[i, j], 'fraction_l1': fraction[i, j],
                               'anchor_count': len(ranked), 'substitution': allowed.get(train_ids[j], 'generic')})
            if kind == 'strict':
                candidates.extend({'query_id': identity, 'anchor_id': train_ids[j], 'rank': rank + 1,
                                   'distance': rms[i, j], 'fraction_l1': fraction[i, j],
                                   'substitution': allowed[train_ids[j]]} for rank, j in enumerate(ranked))
    columns = ['query_id', 'anchor_id', 'kind', 'distance', 'fraction_l1', 'anchor_count', 'substitution']
    return pd.DataFrame(output, columns=columns), pd.DataFrame(candidates, columns=['query_id', 'anchor_id', 'rank', 'distance', 'fraction_l1', 'substitution']), {
        'centre': scaler.center_.tolist(), 'scale': scaler.scale_.tolist(), 'floor': scaler.floor_.tolist(),
        'training_unique_compositions': len(ti), 'scaler_training_ids_sha256': ids_hash(train_ids)}


def anchor_values(train, oof):
    if set(train.sample_id) != set(oof.sample_id) or oof.sample_id.duplicated().any():
        raise ValueError('OOF lineage does not cover anchor training records')
    if not oof.prediction_origin.eq('system_grouped_OOF').all():
        raise ValueError('Fitted residuals cannot replace OOF residuals')
    pd.testing.assert_frame_equal(train[['sample_id', 'canonical_id', 'gap_eV']].sort_values('sample_id').reset_index(drop=True),
                                  oof[['sample_id', 'canonical_id', 'gap_eV']].sort_values('sample_id').reset_index(drop=True))
    np.testing.assert_allclose(oof.residual_eV, oof.gap_eV - oof.oof_prediction_eV, rtol=0, atol=1e-12)
    return oof.groupby('canonical_id', sort=True).agg(
        anchor_gap_eV=('gap_eV', 'median'), anchor_min_eV=('gap_eV', 'min'), anchor_max_eV=('gap_eV', 'max'),
        anchor_residual_eV=('residual_eV', 'median'), anchor_records=('sample_id', 'size'),
        anchor_source_ids=('sample_id', lambda x: ';'.join(sorted(x))),
        anchor_folds=('fold', lambda x: ';'.join(str(i) for i in sorted(set(x)))))


def correction(base, residual, alpha):
    if alpha == 0:
        return np.asarray(base, dtype=float).copy()
    return nonnegative(np.asarray(base) + alpha * np.nan_to_num(np.asarray(residual), nan=0.))


def feasibility(train, pairs, config):
    output = []
    populations = [('full', train)] + [(f'oof_fit_{fold}', train.iloc[a]) for fold, (a, _) in enumerate(grouped_folds(train, config['oof_folds'], config['oof_seed']))]
    for name, fitting in populations:
        retained = training_pairs(pairs, set(fitting.canonical_id))
        summary = graph_summary(retained)
        gaps = fitting.groupby('canonical_id').gap_eV.median()
        aa, bb = retained.id_a.map(gaps), retained.id_b.map(gaps)
        summary.update(substitution_types=retained.substitution.nunique(),
                       positive_positive_pairs=int(((aa > 0) & (bb > 0)).sum()),
                       mixed_pairs=int(((aa > 0) ^ (bb > 0)).sum()))
        failures = [key for key, minimum in config['delta_gate'].items() if summary[key] < minimum]
        output.append({'population': name, **{k: v for k, v in summary.items() if k != 'component_sizes'},
                       'passes': not failures, 'failed_gates': ';'.join(failures)})
    return pd.DataFrame(output)


def system_bootstrap_indices(train, seed):
    """Each occurrence of a drawn system retains all records, including all equivalent groups."""
    systems = np.array(sorted(train.chemical_system.unique()))
    rng = np.random.default_rng(seed)
    draw = rng.choice(systems, len(systems), replace=True)
    positions = {system: np.flatnonzero(train.chemical_system.to_numpy() == system) for system in systems}
    return np.concatenate([positions[system] for system in draw]), draw
