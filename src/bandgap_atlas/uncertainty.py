"""OOF-trained predicted-error bins and composition-unit split conformal arithmetic."""

import math

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit


class PredictedGapScale:
    """Inference input is only predicted gap; no true query targets or residuals."""

    def __init__(self, edges=(0., .25, .75, 1.5, 2.5), minimum=50, floor=.05):
        self.edges, self.minimum, self.floor = list(edges), minimum, floor

    def fit(self, oof):
        if not oof.prediction_origin.eq('system_grouped_OOF').all():
            raise ValueError('Error-scale training requires OOF predictions')
        units = oof.assign(error=np.abs(oof.residual_eV)).groupby('canonical_id').agg(
            prediction=('oof_prediction_eV', 'first'), error=('error', 'mean'))
        self.global_scale_ = max(self.floor, float(units.error.median()))
        indices = np.searchsorted(self.edges[1:], units.prediction, side='right')
        self.bins_ = []
        for index, lower in enumerate(self.edges):
            sub = units.loc[indices == index]
            scale = max(self.floor, float(sub.error.median())) if len(sub) >= self.minimum else self.global_scale_
            self.bins_.append({'bin': index, 'lower_eV': lower,
                               'upper_eV': self.edges[index + 1] if index + 1 < len(self.edges) else None,
                               'training_compositions': len(sub), 'scale_eV': scale,
                               'global_fallback': len(sub) < self.minimum})
        return self

    def predict(self, predicted_gap):
        predicted_gap = np.asarray(predicted_gap, dtype=float)
        if predicted_gap.ndim != 1 or not np.isfinite(predicted_gap).all() or (predicted_gap < 0).any():
            raise ValueError('Only finite nonnegative predicted-gap vectors accepted')
        return np.array([self.bins_[i]['scale_eV'] for i in np.searchsorted(self.edges[1:], predicted_gap, side='right')])


def conformal_quantile(scores, level):
    scores = np.asarray(scores, dtype=float)
    if not len(scores) or not np.isfinite(scores).all() or (scores < 0).any() or not 0 < level < 1:
        raise ValueError('Finite nonnegative calibration scores and valid level required')
    k = math.ceil((len(scores) + 1) * level)
    return (float(np.sort(scores)[k - 1]) if k <= len(scores) else float('inf')), k


def composition_scores(frame):
    """One max-source score per composition; scaling must be identical within each composition."""
    if not np.isfinite(frame[['gap_eV', 'point_eV', 'scale_eV']].to_numpy()).all() or (frame.scale_eV <= 0).any():
        raise ValueError('Finite targets/points and positive scales required')
    if frame.groupby('canonical_id')[['point_eV', 'scale_eV']].nunique().to_numpy().max() > 1:
        raise ValueError('Composition has inconsistent prediction or scale')
    score = frame.assign(score=np.abs(frame.gap_eV - frame.point_eV) / frame.scale_eV)
    return score.groupby('canonical_id', sort=True).score.max()


def intervals(point, scale, quantile):
    point, scale = np.asarray(point, dtype=float), np.asarray(scale, dtype=float)
    if point.shape != scale.shape or not np.isfinite(point).all() or not np.isfinite(scale).all() or (scale <= 0).any() or quantile < 0 or np.isnan(quantile):
        raise ValueError('Invalid point, positive scale or conformal quantile')
    return np.maximum(0., point - quantile * scale), point + quantile * scale


def interval_metrics(frame):
    if not len(frame):
        return {'records': 0, 'compositions': 0, 'systems': 0}
    covered = frame.gap_eV.between(frame.lower_eV, frame.upper_eV, inclusive='both')
    units = frame.assign(covered=covered, width=frame.upper_eV - frame.lower_eV).groupby('canonical_id').agg(
        all_covered=('covered', 'all'), fraction_covered=('covered', 'mean'), width=('width', 'first'))
    return {'records': len(frame), 'compositions': len(units), 'systems': frame.chemical_system.nunique(),
            'composition_coverage': float(units.all_covered.mean()), 'record_coverage': float(covered.mean()),
            'composition_balanced_record_coverage': float(units.fraction_covered.mean()),
            'mean_width_eV': float(units.width.mean()), 'median_width_eV': float(units.width.median()),
            'p90_width_eV': float(units.width.quantile(.9))}


def pseudo_calibration(frame, config, measures):
    records, summaries, assignments = [], [], []
    for seed in config['pseudo_calibration_seeds']:
        splitter = GroupShuffleSplit(n_splits=1, test_size=config['pseudo_calibration_system_fraction'], random_state=seed)
        ev, ca = next(splitter.split(frame, groups=frame.chemical_system))
        if set(frame.iloc[ev].chemical_system) & set(frame.iloc[ca].chemical_system):
            raise ValueError('Pseudo-calibration system leakage')
        part = frame[['sample_id', 'canonical_id', 'chemical_system']].copy()
        part['seed'], part['role'] = seed, np.where(np.isin(np.arange(len(frame)), ca), 'pseudo_calibration', 'interval_evaluation')
        assignments.append(part)
        for measure in measures:
            working = frame.assign(point_eV=frame.predicted_gap_eV, scale_eV=frame[measure])
            calibration, evaluation = working.iloc[ca], working.iloc[ev]
            scores = composition_scores(calibration)
            for level in config['nominal_levels']:
                q, k = conformal_quantile(scores, level)
                lower, upper = intervals(evaluation.point_eV, evaluation.scale_eV, q)
                block = evaluation.copy()
                block['lower_eV'], block['upper_eV'] = lower, upper
                block['measure'], block['level'], block['seed'] = measure, level, seed
                block['calibration_compositions'], block['quantile_rank'], block['quantile'] = len(scores), k, q
                records.append(block)
                masks = {'all': np.ones(len(block), dtype=bool), 'zero': block.gap_eV == 0,
                         'positive': block.gap_eV > 0, 'primary_window': block.gap_eV.between(.8, 2.5),
                         'seen_system': block.seen_system, 'unseen_system': ~block.seen_system,
                         'strict_analogue': block.strict_analogue, 'no_strict_analogue': ~block.strict_analogue}
                for subgroup, mask in masks.items():
                    summaries.append({'seed': seed, 'measure': measure, 'level': level, 'subgroup': subgroup,
                                      'calibration_compositions': len(scores), 'quantile_rank': k, 'quantile': q,
                                      **interval_metrics(block.loc[mask])})
    return pd.concat(records, ignore_index=True), pd.DataFrame(summaries), pd.concat(assignments, ignore_index=True)


def summarise_intervals(frame):
    """Recompute coverage/width only from persisted complementary evaluation intervals."""
    output = []
    for (regime, seed, measure, level), block in frame.groupby(['regime', 'seed', 'measure', 'level'], sort=True):
        strata = {'all': np.ones(len(block), dtype=bool), 'zero': block.gap_eV == 0,
                  'positive': block.gap_eV > 0, 'primary_window': block.gap_eV.between(.8, 2.5),
                  'seen_system': block.seen_system, 'unseen_system': ~block.seen_system,
                  'strict_analogue': block.strict_analogue, 'no_strict_analogue': ~block.strict_analogue}
        for subgroup, mask in strata.items():
            output.append({'regime': regime, 'seed': seed, 'measure': measure, 'level': level,
                           'subgroup': subgroup, 'calibration_compositions': int(block.calibration_compositions.iloc[0]),
                           'quantile_rank': int(block.quantile_rank.iloc[0]), 'quantile': block['quantile'].iloc[0],
                           **interval_metrics(block.loc[mask])})
    return pd.DataFrame(output)
