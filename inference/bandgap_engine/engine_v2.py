"""Version 2 formula-to-property inference from the trusted serving serving bundle (schema 2.0.0).

No fitting, recalibration or request-time pickle loading. The scientific path is the frozen
serving runtime (``bandgap_atlas.v2_runtime``): identity validation, D2 featurisation, exported
median-plus-indicator preprocessing, native LightGBM, individual clipping, E1a averaging and
U4 Mondrian intervals. This module adds only batching, bounded memoisation and the versioned
transport contract.

Removed for Version 2 (R3 and the serving capability table): ensemble dispersion, predicted
error scale, Version 1 interval radii, classifiers and numerical analogue correction. Their
fields are present as ``null`` so a Version 2 packet can never be mistaken for one that has them.
"""

from __future__ import annotations

import copy
import json
import threading
from collections import OrderedDict
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from .artifacts import sha, stable_hash
from .formulas import check_feature_compatibility, validate_formula
from .schemas import BANDGAP, Limits, RequestError
from .support import Support

SCHEMA_VERSION = '2.0.0'
ENGINE_VERSION = '2.0.0'
OUTPUTS = ('base', 'intervals', 'support', 'analogue', 'projection', 'network')
DEFAULT_OUTPUTS = ('base', 'intervals', 'support', 'analogue', 'projection')
LEVELS = (.8, .9, .95)
INTERVAL_METHOD = 'u4_mondrian_split_conformal'
REFERENCE_CONTRACT = 'anisometric-v2-application-reference-1'
CONFIG_CONTRACT = 'anisometric-v2-application-config-1'
ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / 'configs/application_v2.json'


class FeatureCache:
    """Bounded LRU memo of finished descriptor rows, keyed by descriptor set and exact formula text.

    It never changes a value: a hit returns the identical array the featuriser produced for the
    same formula string. Rows are stored read-only.
    """

    def __init__(self, entries):
        self.entries = int(entries)
        self.store: OrderedDict = OrderedDict()
        self.lock = threading.Lock()
        self.hits = self.misses = 0

    def get(self, key):
        with self.lock:
            value = self.store.get(key)
            if value is None:
                self.misses += 1
                return None
            self.store.move_to_end(key)
            self.hits += 1
            return value

    def put(self, key, value):
        value = np.array(value, float)
        value.flags.writeable = False
        with self.lock:
            self.store[key] = value
            self.store.move_to_end(key)
            while len(self.store) > self.entries:
                self.store.popitem(last=False)

    def stats(self):
        with self.lock:
            return {'entries': len(self.store), 'capacity': self.entries, 'hits': self.hits, 'misses': self.misses}


def featurise_batch(items, descriptor, magpie_signature, d2_names):
    """D2 rows for validated items ``(formula, parts, canonical_id)``, in one featuriser call.

    Row by row this is identical to ``v2_runtime.featurise`` (same functions, same fraction
    JSON construction); each composition is featurised independently of the others.
    """
    from bandgap_atlas.features import featurize_formulas
    from bandgap_atlas.v2_stage_a import d2_block

    matrices, definitions = featurize_formulas([formula for formula, _, _ in items])
    actual = [(d['name'], d['source_table_sha256']) for d in definitions if 'magpie_safe' in d['active_in']]
    if actual != [tuple(x) for x in magpie_signature]:
        raise RequestError('feature_compatibility', 'Installed Magpie feature definitions differ from the trusted bundle.')
    rows = pd.DataFrame({'canonical_id': [identity for _, _, identity in items],
                         'atomic_fractions': [json.dumps({e: float(v) for e, v in parts.items()}) for _, parts, _ in items]})
    extra, names = d2_block(rows)
    if list(names) != list(d2_names):
        raise RequestError('feature_compatibility', 'Installed D2 descriptor names differ from the trusted bundle.')
    if descriptor == 'band_gap':
        return np.column_stack([matrices['magpie_safe'], extra])
    if descriptor == 'tc':
        return np.column_stack([matrices['magpie_safe'], matrices['fractions'], extra])
    raise RequestError('artifact_schema', 'Unknown descriptor set.')


class EngineV2:
    schema_version = SCHEMA_VERSION

    def __init__(self, bundle_directory, *, expected_manifest_sha256, application_reference, expected_reference_sha256,
                 limits=None, config_path=CONFIG):
        from bandgap_atlas.v2_runtime import BundleError, BundleV2

        try:
            self.bundle = BundleV2(Path(bundle_directory), expected_manifest_sha256)
        except BundleError as exc:
            raise RequestError('untrusted_manifest' if 'trusted receipt' in str(exc) else 'artifact_checksum', str(exc)) from None
        self.manifest_hash = expected_manifest_sha256
        manifest = self.bundle.manifest
        self.config = json.loads(Path(config_path).read_text())
        if (self.config.get('contract') != CONFIG_CONTRACT or self.config['trusted_bundle_manifest_sha256'] != expected_manifest_sha256
                or self.config['trusted_application_reference_sha256'] != expected_reference_sha256):
            raise RequestError('artifact_schema', 'Application configuration is not bound to this trusted bundle and reference.')
        path = Path(application_reference)
        if not isinstance(expected_reference_sha256, str) or not path.is_file() or path.is_symlink() or sha(path) != expected_reference_sha256:
            raise RequestError('untrusted_manifest', 'Application reference does not match its trusted receipt.')
        reference = json.loads(path.read_text())
        if reference.get('contract') != REFERENCE_CONTRACT or reference.get('bundle_manifest_sha256') != expected_manifest_sha256:
            raise RequestError('artifact_schema', 'Application reference belongs to another bundle.')
        self.reference_hash = expected_reference_sha256
        check_feature_compatibility(manifest['magpie_feature_signature'])
        self.limits = limits or Limits(max_candidates=self.config['limits']['max_candidates'])
        self.cache = FeatureCache(self.config['limits']['feature_cache_entries'])
        self.heavy = float(self.config['support_caution']['heavy_imputation_fraction'])
        self.specs, self.support = {}, {}
        for property_id, app in self.config['properties'].items():
            prop = app['bundle_property']
            spec = manifest['properties'][prop]
            roles = reference['properties'][prop]
            training = json.loads((self.bundle.directory / spec['support']['training']).read_text())
            ids = [row['canonical_id'] for row in training]
            if sorted(ids) != roles['training'] or roles['model_version'] != spec['model_version'] or set(ids) & set(roles['calibration']):
                raise RequestError('artifact_schema', 'Application reference differs from the bundle training identities.')
            arrays = {key: value.copy() for key, value in self.bundle.support[prop].items()}
            n = len(training)
            if arrays['scaled_training'].shape != (n, 126) or arrays['fractions'].shape != (n, 118) or arrays['pca_components'].shape != (2, 126):
                raise RequestError('artifact_schema', 'Support array shapes are incompatible.')
            for value in arrays.values():
                if not np.isfinite(value).all():
                    raise RequestError('artifact_schema', 'Support arrays contain nonfinite state.')
                value.flags.writeable = False
            cohorts = {identity: ['train'] for identity in ids} | {identity: ['calibration'] for identity in roles['calibration']}
            support_spec = {'training': training, 'cohorts': cohorts, 'capabilities': app['capabilities']}
            self.support[property_id] = Support(support_spec, arrays)
            self.specs[property_id] = {'app': app, 'prop': prop, 'bundle': spec, 'training': training, 'cohorts': cohorts,
                                       'training_identity_sha256': stable_hash(sorted(ids)),
                                       'calibration_compositions': len(roles['calibration'])}
        self.feature_signature_sha256 = stable_hash({'magpie': manifest['magpie_feature_signature'], 'd2': manifest['d2_block_names']})

    # ---------------------------------------------------------------- metadata
    def property(self, property_id, model_version=None):
        if not isinstance(property_id, str) or property_id not in self.specs:
            raise RequestError('unsupported_property', 'The requested property has no approved model.')
        spec = self.specs[property_id]
        if model_version not in [None, spec['bundle']['model_version']]:
            raise RequestError('unsupported_model_version', 'Requested model version is not available; Version 1 results are historical records and are never recomputed.')
        return spec

    def provenance(self, property_id, model_version=None):
        spec = self.property(property_id, model_version)
        app = spec['app']
        return {'model_version': spec['bundle']['model_version'], 'research_freeze_sha256': self.bundle.manifest['freeze_receipt_sha256'],
                'serving_manifest_sha256': self.manifest_hash, 'dataset_doi': app['dataset_doi'], 'feature_signature_sha256': self.feature_signature_sha256,
                'canonicalisation': app['canonicalisation'], 'training_identity_sha256': spec['training_identity_sha256'],
                'scientific_status': 'version2_serving_bundle_serving; local_inference', 'licensing': app['licensing'],
                'bundle_schema_version': self.bundle.manifest['schema_version'], 'application_reference_sha256': self.reference_hash}

    def registry(self):
        entries = []
        for property_id, spec in self.specs.items():
            app, bundle = spec['app'], spec['bundle']
            interval = bundle.get('interval')
            entries.append({
                'property_id': property_id, 'display_name': app['display_name'], 'units': app['units'], 'target_estimand': app['target_estimand'],
                'model_version': bundle['model_version'], 'dataset_doi': app['dataset_doi'], 'canonicalisation': app['canonicalisation'],
                'capabilities': list(app['capabilities']), 'required_warning': app['required_warning'], 'licensing': app['licensing'],
                'projection': {'dimensions': 2, 'method': 'Version 2 training-only robust-scaled PCA of the 126 Magpie descriptors, display only',
                               'variance_ratio': self.support[property_id].arrays['pca_variance_ratio'].tolist(),
                               'projection_version': bundle['model_version'] + '-pca', 'comparable_with_version1': False},
                'windows': {}, 'strategies': list(app['strategies']), 'feature_names': list(bundle['feature_names']),
                'feature_signature_sha256': self.feature_signature_sha256, 'serving_manifest_sha256': self.manifest_hash,
                'research_freeze_sha256': self.bundle.manifest['freeze_receipt_sha256'], 'dataset_provenance': copy.deepcopy(app['dataset_provenance']),
                'preprocessing': {'strategy': 'frozen training median per model', 'missing_indicators': 'exported per model', 'empty_columns_retained': True},
                'point_estimator': app['point_estimator'],
                'calibration': None if not interval else {'method': INTERVAL_METHOD, 'levels': list(LEVELS), 'compatible_point': 'e1a',
                                                          'group_threshold': interval['group_threshold'], 'calibration_unit': interval['calibration_unit'],
                                                          'calibration_compositions': spec['calibration_compositions'],
                                                          'coverage': 'marginal under exchangeability; not an individual probability'},
                'training_reference': {'compositions': len(spec['training']), 'identity_sha256': spec['training_identity_sha256'],
                                       'calibration_compositions': spec['calibration_compositions'], 'application_reference_sha256': self.reference_hash},
                'native_artifact_hashes': {name: self.bundle.manifest['files_sha256'][model['file']] for name, model in bundle['models'].items()},
                'runtime_versions': copy.deepcopy(self.bundle.manifest['runtime_versions']),
                'uncertainty_definitions': {'u4_interval': 'Mondrian split-conformal interval around the E1a point; two groups split at a predicted 0.1 eV; composition-maximum absolute residuals'} if interval else {'interval': 'none: no confirmed interval procedure is compatible with this point model'},
                'removed_version1_outputs': ['ensemble_sd', 'ensemble_members', 'predicted_error_scale', 'standard_base', 'secondary_adaptive_base', 'classifiers', 'analogue_corrected', 'pure_strict'],
                'qualifications': copy.deepcopy(app['qualifications']), 'evidence': copy.deepcopy(app['evidence'])})
        return {'schema_version': SCHEMA_VERSION, 'engine_version': ENGINE_VERSION, 'properties': entries,
                'limits': {'max_candidates': self.limits.max_candidates, 'max_formula_chars': self.limits.max_formula_chars, 'max_nesting': self.limits.max_nesting}}

    # -------------------------------------------------------------- inference
    def _features(self, spec, items):
        """Descriptor rows for ``(formula, parts, canonical_id)`` items; memoised by exact formula text."""
        descriptor = spec['prop']
        out, todo = [None] * len(items), []
        for i, (formula, _, _) in enumerate(items):
            hit = self.cache.get((descriptor, formula))
            if hit is None:
                todo.append(i)
            else:
                out[i] = hit
        if todo:
            manifest = self.bundle.manifest
            try:
                computed = featurise_batch([items[i] for i in todo], descriptor, manifest['magpie_feature_signature'], manifest['d2_block_names'])
            except RequestError:
                raise
            except (ValueError, TypeError, KeyError, OverflowError, IndexError, ZeroDivisionError):
                computed = []
                for i in todo:  # one bad composition must not discard the rest of a batch
                    try:
                        computed.append(featurise_batch([items[i]], descriptor, manifest['magpie_feature_signature'], manifest['d2_block_names'])[0])
                    except RequestError:
                        raise
                    except (ValueError, TypeError, KeyError, OverflowError, IndexError, ZeroDivisionError):
                        computed.append(None)
            for i, vector in zip(todo, computed, strict=True):
                if vector is not None and not np.isinf(vector).any() and len(vector) == len(spec['bundle']['feature_names']):
                    self.cache.put((descriptor, items[i][0]), vector)
                    out[i] = self.cache.get((descriptor, items[i][0]))
        return out

    def predict(self, property_id, candidates, *, model_version=None, requested_outputs=None, interval_level=.9):
        spec = self.property(property_id, model_version)
        if not isinstance(candidates, list) or len(candidates) > self.limits.max_candidates:
            raise RequestError('batch_limit', f'A list of at most {self.limits.max_candidates} candidate rows is required.')
        if requested_outputs is not None and not isinstance(requested_outputs, (list, tuple)):
            raise RequestError('unsupported_output', 'requested_outputs must be a list of output names.')
        outputs = list(DEFAULT_OUTPUTS if requested_outputs is None else requested_outputs)
        if not all(isinstance(value, str) and value in OUTPUTS for value in outputs) or len(set(outputs)) != len(outputs):
            raise RequestError('unsupported_output', 'Version 2 supports base, intervals, support, analogue, projection and network outputs only; ensemble, error-scale and classifier outputs were removed.')
        if not isinstance(interval_level, (int, float)) or isinstance(interval_level, bool) or interval_level not in LEVELS:
            raise RequestError('unsupported_interval_level', 'Supported nominal interval levels are 0.8, 0.9 and 0.95; only band gaps have calibrated intervals.')
        rows, unique, mapping = [], {}, {}
        for i, item in enumerate(candidates):
            formula = item.get('formula') if isinstance(item, dict) else None
            user_id = item.get('user_id', str(i)) if isinstance(item, dict) else str(i)
            row = {'row_index': i, 'user_id': user_id if isinstance(user_id, str) else str(i), 'original_formula': formula if isinstance(formula, str) else None,
                   'canonical_id': None, 'chemical_system': None, 'atomic_fractions': None, 'identity_status': None, 'point': None, 'uncertainty': None,
                   'chemical_support': None, 'analogue': None, 'classifiers': None, 'projection': None, 'network': None, 'unavailable': {}, 'warnings': [], 'error': None}
            try:
                if not isinstance(item, dict) or set(item) - {'user_id', 'formula'}:
                    raise RequestError('invalid_candidate', 'A candidate accepts only formula and optional user_id fields; targets and model paths are not accepted.')
                if not isinstance(user_id, str) or len(user_id) > self.limits.max_user_id_chars:
                    raise RequestError('invalid_user_id', f'user_id must be a string of at most {self.limits.max_user_id_chars} characters.')
                meta = validate_formula(formula, property_id, self.limits)
                meta['original_formula'] = formula.strip()
                identity = meta['canonical_id']
                row.update(canonical_id=identity, chemical_system=meta['chemical_system'], atomic_fractions={e: float(v) for e, v in meta['parts'].items()})
                unique.setdefault(identity, meta)  # equivalent compositions share the first row's formula, as in Version 1
                mapping[i] = identity
            except RequestError as exc:
                row['error'] = {'code': exc.code, 'message': str(exc)}
            rows.append(row)
        computed = {}
        if unique:
            identities = list(unique)
            vectors = self._features(spec, [(unique[key]['original_formula'], unique[key]['parts'], key) for key in identities])
            for key, vector in zip(identities, vectors, strict=True):
                if vector is None:
                    computed[key] = {'error': {'code': 'unfeaturisable_formula', 'message': 'The frozen descriptor method cannot produce a supported feature vector.'}}
            ready = [(key, vector) for key, vector in zip(identities, vectors, strict=True) if vector is not None]
            if ready:
                x = np.vstack([vector for _, vector in ready])
                computed.update(self._predict_unique(property_id, spec, [unique[key] for key, _ in ready], x, outputs, interval_level))
        for row in rows:
            if row['error'] is None:
                value = copy.deepcopy(computed[mapping[row['row_index']]])
                if 'error' in value:
                    row['error'] = value['error']
                else:
                    row.update(value)
        valid = [row for row in rows if row['error'] is None]
        bundle = spec['bundle']
        return {'schema_version': SCHEMA_VERSION, 'engine_version': ENGINE_VERSION, 'mode': 'live', 'property_id': property_id,
                'model_version': bundle['model_version'], 'units': spec['app']['units'], 'target_estimand': spec['app']['target_estimand'], 'requested_outputs': outputs,
                'interval_level': interval_level if 'intervals' in outputs and bundle.get('interval') else None,
                'results': rows, 'summary': {'input_rows': len(rows), 'valid_rows': len(valid), 'invalid_rows': len(rows) - len(valid),
                                          'unique_valid_compositions': len({row['canonical_id'] for row in valid}), 'duplicate_valid_rows': len(valid) - len({row['canonical_id'] for row in valid})},
                'provenance': self.provenance(property_id, bundle['model_version'])}

    def _native(self, spec, queries, x):
        """Point and interval arrays for one batch. The atlas-assisted engine overrides this step only."""
        return self.bundle.predict(spec['prop'], x)

    def _interval_group(self, interval, level, point):
        below = bool(point < interval['group_threshold'])
        return {'group': 'predicted_below_threshold' if below else 'predicted_at_or_above_threshold', 'group_threshold': float(interval['group_threshold']),
                'quantile': float(interval['quantiles'][str(level)]['predicted_zero' if below else 'predicted_positive'])}

    def _predict_unique(self, property_id, spec, queries, x, outputs, level):
        prop, bundle, app = spec['prop'], spec['bundle'], spec['app']
        native = self._native(spec, queries, x)  # members clipped individually, then averaged; U4 bounds per level
        point = native['point']
        interval = bundle.get('interval')
        magpie = x[:, :126]
        need_support = bool(set(outputs) & {'support', 'analogue', 'network'})
        support = self.support[property_id]
        fractions = np.asarray([q['fractions'] for q in queries])
        analogues = 'analogue' in app['capabilities'] and bool(set(outputs) & {'analogue', 'network'})
        diagnostics = support.diagnose(queries, magpie, fractions, self.limits.distance_chunk_size, graph='network' in outputs) if need_support else None
        projected = support.project(magpie) if 'projection' in outputs else None
        names = bundle['feature_names']
        elemental = [j for j, name in enumerate(names) if not name.startswith('fraction_Z')]  # fractions are never missing
        result = {}
        for i, query in enumerate(queries):
            identity = query['canonical_id']
            cohorts = spec['cohorts'].get(identity, [])
            known = cohorts == ['train']
            missing = np.flatnonzero(np.isnan(x[i][elemental]))
            missing = np.asarray(elemental)[missing]
            familiar = query['chemical_system'] in support.systems or query['chemical_system'] in spec.get('added_systems', ())
            unseen = sorted(set(query['parts']) - support.elements)
            flags = {'known_training': known, 'previously_evaluated': cohorts == ['calibration'], 'cohorts': cohorts, 'new_to_dataset': not cohorts,
                     'familiar_chemical_system': familiar, 'unseen_elements': unseen}
            imputation = 'none' if not len(missing) else 'heavy' if len(missing) >= self.heavy * len(elemental) else 'partial'
            warnings = [{'code': 'property_scope', 'message': app['required_warning']}]
            if known:
                warnings.append({'code': 'known_training', 'message': 'This composition was used to fit this model, so the prediction is in-sample.'})
            elif flags['previously_evaluated']:
                warnings.append({'code': 'calibration_cohort', 'message': 'This composition belongs to the held-out calibration cohort; it is not new independent validation.'})
            if unseen:
                warnings.append({'code': 'unseen_elements', 'message': f"{', '.join(unseen)} never occurs in the training compositions; the model has no direct evidence about its effect."})
            if imputation != 'none':
                warnings.append({'code': 'missing_features_imputed', 'message': f'{len(missing)} of {len(elemental)} elemental descriptors were unavailable for these elements and were filled with training medians.'})
            cautions = (['unseen_elements'] if unseen else []) + (['heavily_imputed'] if imputation == 'heavy' else ['imputed_descriptors'] if imputation == 'partial' else [])
            item = {'point': {'base': float(point[i]), 'ensemble_mean': None, 'analogue_corrected': None, 'pure_strict': None},
                    'identity_status': flags, 'classifiers': None,
                    'uncertainty': {'ensemble_sd': None, 'ensemble_members': None, 'predicted_error_scale': None, 'predicted_bin': None, 'intervals': []},
                    'unavailable': {}, 'warnings': warnings}
            if prop == 'band_gap' and 'intervals' in outputs and interval:
                lower, upper = native['intervals'][str(level)]
                item['uncertainty']['intervals'].append({'method': INTERVAL_METHOD, 'level': level, 'lower': float(lower[i]), 'upper': float(upper[i]),
                                                         'compatible_point': 'e1a', 'model_version': bundle['model_version'], 'status': 'primary_composition_level',
                                                         **self._interval_group(interval, level, point[i])})
            if prop == 'tc' and 'intervals' in outputs:
                item['unavailable']['intervals'] = 'No confirmed interval procedure is compatible with the Version 2 Tc model.'
            if not analogues and set(outputs) & {'analogue', 'network'}:
                for key in {'analogue', 'network'} & set(outputs):
                    item['unavailable'][key] = 'Composition-substitution relationships are offered for band gaps only.'
            if diagnostics:
                d = diagnostics[i]
                item['chemical_support'] = {'familiar_system': familiar, 'unseen_elements': d['unseen_elements'],
                                            'outside_training_feature_indices': d['outside_training_feature_indices'],
                                            'outside_training_feature_names': [names[j] for j in d['outside_training_feature_indices']],
                                            'imputed_feature_indices': missing.tolist(), 'imputed_feature_names': [names[j] for j in missing],
                                            'imputed_descriptor_count': int(len(missing)), 'descriptor_count': len(elemental), 'imputation': imputation,
                                            'cautions': cautions, 'fraction_L1': d['fraction_L1'], 'robust_RMS': d['robust_RMS'],
                                            'eligible_anchor_count': d['eligible_anchor_count'] if analogues else 0,
                                            'reference': 'Version 2 training compositions (fit + selection); descriptive, not a calibrated confidence'}
                if d['outside_training_feature_indices']:
                    warnings.append({'code': 'outside_numerical_support', 'message': 'Some descriptors lie outside the training range; this is descriptive, not a calibrated domain threshold.'})
                if analogues:
                    anchors = d['anchors']
                    selected = anchors[0] if anchors else None
                    item['analogue'] = {'eligible_count': d['eligible_anchor_count'],
                                        'selected_anchor': {k: v for k, v in selected.items() if k != 'training_position'} if selected else None,
                                        'alpha': None, 'residual_contribution': None, 'applied_point_change': None, 'fallback': selected is None,
                                        'disabled_for_known_training': known, 'numerical_correction': False,
                                        'relationship': 'same-group non-f-block single substitution preserving fractions; descriptive composition relationship only, no structure or phase equivalence',
                                        'experimental_anchor_values_exposed': False, 'anchor_value_policy': 'Relationships only; Version 2 applies no analogue correction and exposes no anchor values.'}
                    if 'network' in outputs:
                        item['network'] = {'nodes': [{'id': identity, 'role': 'query', 'formula': query['original_formula']}] +
                                           [{'id': a['canonical_id'], 'role': 'training_analogue', 'formula': spec['training'][a['training_position']]['formula']} for a in anchors],
                                           'edges': [{'source': identity, 'target': a['canonical_id'], **{k: v for k, v in a.items() if k not in ['canonical_id', 'training_position']}} for a in anchors],
                                           'layout': None, 'relationship_only': True}
            if projected is not None:
                item['projection'] = {'coordinates': projected[i].tolist(), 'method': 'Version 2 training-only robust-scaled PCA, display only', 'display_only': True,
                                      'projection_version': bundle['model_version'] + '-pca', 'not_a_reliability_score': True}
            result[identity] = item
        return result

    # ------------------------------------------------------------- screening
    def rank(self, property_id, candidates, *, target_range=(.8, 2.5), budget=20, strategy='point', model_version=None, interval_level=.9):
        from .ranking_v2 import rank_response

        spec = self.property(property_id, model_version)
        if property_id != BANDGAP:
            raise RequestError('unsupported_screening', 'Tc discovery ranking is unavailable.')
        response = self.predict(property_id, candidates, requested_outputs=['base', 'intervals', 'support', 'analogue'], interval_level=interval_level)
        return rank_response(response, spec, target_range, budget, strategy)

    def compare(self, property_id, candidates, *, target_range=(.8, 2.5), budget=20, strategies=('point', 'random'), interval_level=.9):
        from .ranking_v2 import compare_rankings, rank_response

        spec = self.property(property_id)
        if property_id != BANDGAP:
            raise RequestError('unsupported_screening', 'Tc discovery ranking is unavailable.')
        if not isinstance(strategies, (list, tuple)) or not all(isinstance(s, str) for s in strategies) or len(set(strategies)) != len(strategies) or not 0 < len(strategies) <= 2:
            raise RequestError('invalid_strategies', 'Choose unique supported Version 2 ranking strategies (point, random).')
        response = self.predict(property_id, candidates, requested_outputs=['base', 'intervals', 'support', 'analogue'], interval_level=interval_level)
        rankings = [rank_response(response, spec, target_range, budget, strategy) for strategy in strategies]
        return {'schema_version': SCHEMA_VERSION, 'mode': 'live', 'rankings': rankings, 'comparison': compare_rankings(rankings), 'provenance': response['provenance']}

    def periodic_table(self, property_id, response=None):
        from .visualisation import periodic_table

        spec = self.property(property_id)
        if response and (response['property_id'] != property_id or response['schema_version'] != SCHEMA_VERSION):
            raise RequestError('incompatible_property', 'Candidate response and periodic training context must use the same property and model version.')
        value = periodic_table(self.support[property_id].ids, response, property_id, spec['bundle']['model_version'], spec['training_identity_sha256'])
        value['schema_version'] = SCHEMA_VERSION
        value['metadata_source'] = 'Pinned Pymatgen Element metadata; counts from Version 2 training identities (fit + selection) and user candidate formulas'
        return value

    def projection(self, response):
        return {'schema_version': SCHEMA_VERSION, 'mode': response['mode'], 'property_id': response['property_id'], 'model_version': response['model_version'],
                'provenance': response['provenance'], 'units': response['units'], 'display_only': True,
                'projection_version': response['model_version'] + '-pca', 'comparable_with_version1': False,
                'points': [{'canonical_id': row['canonical_id'], 'user_id': row['user_id'], 'chemical_system': row['chemical_system'], 'coordinates': row['projection']['coordinates'],
                            'base_prediction': row['point']['base'], 'ensemble_sd': None, 'analogue': row['analogue'], 'selection_status': None}
                           for row in {r['canonical_id']: r for r in response['results'] if r['error'] is None and r['projection'] is not None}.values()],
                'warning': 'Version 2 training-fitted display projection; not comparable with Version 1 coordinates. Two-dimensional proximity is not a confidence score.'}

    def runtime_status(self):
        return {'feature_cache': self.cache.stats(), 'lightgbm': version('lightgbm')}


def representation(engine, formula):
    """The band-gap D2 descriptor row the Version 2 model receives for one formula (research view).

    Values are deterministic functions of the composition (no labels, no training records).
    They are model inputs, not an explanation of any prediction.
    """
    spec = engine.property(BANDGAP)
    meta = validate_formula(formula, BANDGAP, engine.limits)
    vector = engine._features(spec, [(formula.strip(), meta['parts'], meta['canonical_id'])])[0]
    if vector is None:
        raise RequestError('unfeaturisable_formula', 'The frozen descriptor method cannot produce a supported feature vector.')
    names = spec['bundle']['feature_names']
    return {'contract': 'anisometric-research-representation-1', 'schema_version': SCHEMA_VERSION, 'mode': 'live',
            'formula': formula.strip(), 'canonical_id': meta['canonical_id'], 'chemical_system': meta['chemical_system'],
            'atomic_fractions': {e: float(v) for e, v in meta['parts'].items()},
            'descriptor_set': 'D2: 126 leakage-safe Magpie statistics + 30 Matminer composition descriptors (band-gap model input)',
            'model_version': spec['bundle']['model_version'],
            'features': [{'name': name, 'value': None if not np.isfinite(value) else float(value)} for name, value in zip(names, vector, strict=True)],
            'imputed_count': int(np.isnan(vector).sum()),
            'qualification': 'Descriptor values are what the model receives. They are not causal explanations or per-prediction attributions.'}
