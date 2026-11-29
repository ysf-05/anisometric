"""Real formula-to-property inference; no fitting, raw datasets or protected outcomes."""

import copy

import numpy as np

from .artifacts import Bundle
from .formulas import check_feature_compatibility, features, validate_formula
from .schemas import BANDGAP, DEFAULT_OUTPUTS, OUTPUTS, SCHEMA_VERSION, Limits, RequestError
from .support import Support


class Engine:
    def __init__(self, bundle_directory, *, expected_manifest_sha256, limits=None):
        self.bundle = Bundle(bundle_directory, expected_manifest_sha256)
        check_feature_compatibility(self.bundle.manifest['feature_signature'])
        self.limits = limits or Limits()
        self.support = {prop: Support(spec, self.bundle.arrays[prop]) for prop, spec in self.bundle.manifest['properties'].items()}

    def registry(self):
        entries = []
        for spec in self.bundle.manifest['properties'].values():
            entry = {key: copy.deepcopy(spec[key]) for key in ['property_id', 'display_name', 'units', 'target_estimand', 'model_version', 'dataset_doi',
                                                              'canonicalisation', 'capabilities', 'required_warning', 'licensing', 'projection', 'windows', 'dataset_provenance']}
            entry.update(feature_names=[name for name, _ in self.bundle.manifest['feature_signature']],
                         feature_signature_sha256=self.bundle.manifest['feature_signature_sha256'],
                         serving_manifest_sha256=self.bundle.manifest_hash, research_freeze_sha256=spec['research_freeze_sha256'],
                         preprocessing={'strategy': 'frozen_training_median', 'empty_columns_retained': True, 'missing_indicators': 'per-model frozen feature indices'},
                         ensemble={'members': 12, 'ddof': 1, 'seeds': list(range(20261210, 20261222)), 'sampling': 'complete training chemical systems'},
                         calibration={'compatible_point': 'base', 'levels': [.8, .9, .95], 'adaptive_status': 'secondary_rejected_in_development'} if spec['property_id'] == BANDGAP else None,
                         training_reference={'compositions': len(spec['training']), 'identity_sha256': spec['training_identity_sha256']},
                         native_artifact_hashes={name: self.bundle.manifest['files_sha256'][model['file']] for name, model in spec['models'].items()},
                         runtime_versions=copy.deepcopy(self.bundle.manifest['runtime_versions']),
                         uncertainty_definitions={'ensemble_sd': 'sample SD of nonnegative predictions from 12 system-bootstrap members; model variability only',
                                                  'predicted_error_scale': 'frozen training OOF bin median absolute error, predicted-property input only; not a calibrated interval or probability'})
            entries.append(entry)
        return {'schema_version': SCHEMA_VERSION, 'engine_version': '1.0.0', 'properties': entries,
                'limits': {'max_candidates': self.limits.max_candidates, 'max_formula_chars': self.limits.max_formula_chars, 'max_nesting': self.limits.max_nesting}}

    def predict(self, property_id, candidates, *, model_version=None, requested_outputs=None, interval_level=.9):
        spec = self.bundle.property(property_id, model_version)
        if not isinstance(candidates, list) or len(candidates) > self.limits.max_candidates:
            raise RequestError('batch_limit', f'A list of at most {self.limits.max_candidates} candidate rows is required.')
        if requested_outputs is not None and not isinstance(requested_outputs, (list, tuple)):
            raise RequestError('unsupported_output', 'requested_outputs must be a list of output names.')
        outputs = list(DEFAULT_OUTPUTS if requested_outputs is None else requested_outputs)
        if not all(isinstance(value, str) and value in OUTPUTS for value in outputs) or len(set(outputs)) != len(outputs):
            raise RequestError('unsupported_output', 'Requested outputs must be unique supported schema field names.')
        if not isinstance(interval_level, (int, float)) or isinstance(interval_level, bool) or interval_level not in [.8, .9, .95]:
            raise RequestError('unsupported_interval_level', 'Supported nominal interval levels are 0.8, 0.9 and 0.95; only band gaps have calibrated intervals.')
        rows, unique, mapping = [], {}, {}
        for i, item in enumerate(candidates):
            formula = item.get('formula') if isinstance(item, dict) else None
            user_id = item.get('user_id', str(i)) if isinstance(item, dict) else str(i)
            row = {'row_index': i, 'user_id': user_id if isinstance(user_id, str) else str(i), 'original_formula': formula if isinstance(formula, str) else None,
                   'canonical_id': None, 'chemical_system': None, 'atomic_fractions': None, 'identity_status': None,
                   'point': None, 'uncertainty': None, 'chemical_support': None, 'analogue': None, 'classifiers': None,
                   'projection': None, 'network': None, 'unavailable': {}, 'warnings': [], 'error': None}
            try:
                if not isinstance(item, dict) or set(item) - {'user_id', 'formula'}:
                    raise RequestError('invalid_candidate', 'A candidate accepts only formula and optional user_id fields; targets and model paths are not accepted.')
                if not isinstance(user_id, str) or len(user_id) > self.limits.max_user_id_chars:
                    raise RequestError('invalid_user_id', f'user_id must be a string of at most {self.limits.max_user_id_chars} characters.')
                meta = validate_formula(formula, property_id, self.limits)
                meta['original_formula'] = formula.strip()
                identity = meta['canonical_id']
                row.update(canonical_id=identity, chemical_system=meta['chemical_system'], atomic_fractions={e: float(v) for e, v in meta['parts'].items()})
                unique.setdefault(identity, meta)
                mapping[i] = identity
            except RequestError as exc:
                row['error'] = {'code': exc.code, 'message': str(exc)}
            rows.append(row)
        computed = {}
        if unique:
            # Featurise unique identities only; a bad descriptor row never discards other valid rows.
            identities = list(unique)
            try:
                x = features([unique[key]['original_formula'] if 'original_formula' in unique[key] else next(r['original_formula'] for r in rows if r['canonical_id'] == key) for key in identities], self.bundle.manifest['feature_signature'])
                finite_rows = ~np.isinf(x).any(axis=1)
            except (ValueError, TypeError, KeyError, OverflowError, IndexError) as exc:
                if isinstance(exc, RequestError) and exc.code == 'feature_compatibility':
                    raise
                vectors, finite_rows = [], []
                for key in identities:
                    try:
                        formula = next(r['original_formula'] for r in rows if r['canonical_id'] == key)
                        vector = features([formula], self.bundle.manifest['feature_signature'])[0]
                        okay = not np.isinf(vector).any()
                    except (ValueError, TypeError, KeyError, OverflowError):
                        vector, okay = np.zeros(126), False
                    vectors.append(vector)
                    finite_rows.append(okay)
                x = np.asarray(vectors)
                finite_rows = np.asarray(finite_rows)
            for key, okay in zip(identities, finite_rows, strict=True):
                if not okay:
                    computed[key] = {'error': {'code': 'unfeaturisable_formula', 'message': 'The frozen descriptor method cannot produce a supported feature vector.'}}
            identities = [key for key, okay in zip(identities, finite_rows, strict=True) if okay]
            if identities:
                x = x[finite_rows]
                queries = [unique[key] for key in identities]
                computed.update(self._predict_unique(property_id, spec, queries, x, outputs, interval_level))
        for row in rows:
            if row['error'] is None:
                row.update(copy.deepcopy(computed[mapping[row['row_index']]]))
        valid = [row for row in rows if row['error'] is None]
        return {'schema_version': SCHEMA_VERSION, 'engine_version': '1.0.0', 'mode': 'live', 'property_id': property_id,
                'model_version': spec['model_version'], 'units': spec['units'], 'target_estimand': spec['target_estimand'], 'requested_outputs': outputs,
                'results': rows, 'summary': {'input_rows': len(rows), 'valid_rows': len(valid), 'invalid_rows': len(rows) - len(valid),
                                          'unique_valid_compositions': len({row['canonical_id'] for row in valid}), 'duplicate_valid_rows': len(valid) - len({row['canonical_id'] for row in valid})},
                'provenance': self.provenance(property_id)}

    def provenance(self, property_id):
        spec = self.bundle.property(property_id)
        return {'model_version': spec['model_version'], 'research_freeze_sha256': spec['research_freeze_sha256'],
                'serving_manifest_sha256': self.bundle.manifest_hash, 'dataset_doi': spec['dataset_doi'],
                'feature_signature_sha256': self.bundle.manifest['feature_signature_sha256'], 'canonicalisation': spec['canonicalisation'],
                'training_identity_sha256': spec['training_identity_sha256'], 'scientific_status': 'frozen_research_reference; local_inference',
                'licensing': spec['licensing']}

    def _predict_unique(self, prop, spec, queries, x, outputs, level):
        models = self.bundle.models[prop]
        base = models['base'].predict(x)
        need_ensemble = bool(set(outputs) & {'ensemble', 'members', 'adaptive_intervals'})
        members = np.asarray([models[key].predict(x) for key in spec['ensemble_members']]) if need_ensemble else None
        mean = members.mean(axis=0) if need_ensemble else None
        sd = members.std(axis=0, ddof=1) if need_ensemble else None
        bins = np.searchsorted(spec['error_model']['edges'], base, side='right')
        scales = np.asarray(spec['error_model']['scales'])[bins]
        need_support = bool(set(outputs) & {'support', 'analogue', 'network'})
        fractions = np.asarray([q['fractions'] for q in queries])
        support = self.support[prop].diagnose(queries, x, fractions, self.limits.distance_chunk_size, graph='network' in outputs) if need_support else None
        projected = self.support[prop].project(x) if 'projection' in outputs else None
        classifiers = {key.removeprefix('classifier_'): model.predict(x) for key, model in models.items() if key.startswith('classifier_')} if 'classifiers' in outputs else {}
        result = {}
        for i, query in enumerate(queries):
            identity = query['canonical_id']
            known = identity in self.support[prop].training_ids
            cohorts = spec['cohorts'].get(identity, [])
            flags = {'known_training': known, 'previously_evaluated': any(v != 'train' for v in cohorts), 'cohorts': cohorts,
                     'new_to_dataset': not cohorts, 'familiar_chemical_system': query['chemical_system'] in self.support[prop].systems,
                     'unseen_elements': sorted(set(query['parts']) - self.support[prop].elements)}
            warnings = [{'code': 'property_scope', 'message': spec['required_warning']}]
            if known:
                warnings.append({'code': 'known_training', 'message': 'This composition was in fitting. Prediction is in-sample; analogue correction is disabled.'})
            if flags['unseen_elements']:
                warnings.append({'code': 'unseen_elements', 'message': 'Some query elements were absent from fitting; elemental effects are unsupported.'})
            if flags['previously_evaluated']:
                warnings.append({'code': 'previously_evaluated', 'message': 'This identity belongs to an existing evaluation cohort; it is not a new independent validation.'})
            unavailable = {key: 'Capability was not trained or calibrated for this property.' for key in outputs if key not in spec['capabilities']}
            item = {'point': {'base': float(base[i]), 'ensemble_mean': float(mean[i]) if 'ensemble' in outputs else None,
                              'analogue_corrected': None, 'pure_strict': None}, 'identity_status': flags,
                    'uncertainty': {'ensemble_sd': float(sd[i]) if need_ensemble else None,
                                    'ensemble_members': members[:, i].tolist() if 'members' in outputs else None,
                                    'predicted_error_scale': float(scales[i]) if 'error_scale' in outputs else None,
                                    'predicted_bin': int(bins[i]) if 'error_scale' in outputs else None, 'intervals': []},
                    'unavailable': unavailable, 'warnings': warnings}
            if support:
                diagnostics = support[i]
                item['chemical_support'] = {k: v for k, v in diagnostics.items() if k not in ['anchors', 'known_training', 'previously_evaluated', 'cohorts']}
                item['chemical_support']['outside_training_feature_names'] = [self.bundle.manifest['feature_signature'][j][0] for j in diagnostics['outside_training_feature_indices']]
                if diagnostics['outside_training_feature_indices']:
                    warnings.append({'code': 'outside_numerical_support', 'message': 'Some descriptors lie outside fitting coordinate ranges; this is a diagnostic, not a calibrated domain threshold.'})
                if diagnostics['imputed_feature_indices']:
                    warnings.append({'code': 'missing_features_imputed', 'message': 'Missing elemental descriptors were imputed with the frozen training statistics.'})
                if prop == BANDGAP and set(outputs) & {'analogue', 'network'}:
                    anchors = diagnostics['anchors']
                    selected = anchors[0] if anchors else None
                    state = spec['anchor_state'][selected['training_position']] if selected else None
                    contribution = spec['analogue_alpha'] * state['anchor_residual_eV'] if state else 0.
                    corrected = float(max(0., base[i] + contribution))
                    item['point']['analogue_corrected'] = corrected
                    item['point']['pure_strict'] = float(state['anchor_gap_eV']) if state else spec['pure_fallback']
                    item['analogue'] = {'eligible_count': diagnostics['eligible_anchor_count'], 'selected_anchor': {k: v for k, v in selected.items() if k != 'training_position'} if selected else None,
                                       'alpha': spec['analogue_alpha'], 'residual_contribution': float(contribution), 'applied_point_change': corrected - float(base[i]),
                                       'fallback': selected is None, 'disabled_for_known_training': known,
                                       'relationship': 'same-group non-f-block single substitution preserving fractions; no structure/phase equivalence',
                                       'experimental_anchor_values_exposed': selected is not None, 'anchor_value_policy': 'measurement-derived pure-copy prediction restricted to authorised local use'}
                    if 'network' in outputs:
                        item['network'] = self._network(identity, anchors, spec, query['original_formula'])
            if prop == BANDGAP:
                for method, enabled in [('standard_base', 'intervals' in outputs), ('secondary_adaptive_base', 'adaptive_intervals' in outputs)]:
                    if enabled:
                        radius = spec['standard_radii'][str(level)] if method == 'standard_base' else spec['adaptive_quantiles'][str(level)] * max(spec['adaptive_floor'], sd[i])
                        item['uncertainty']['intervals'].append({'method': method, 'level': level, 'lower': float(max(0., base[i] - radius)),
                                                               'upper': float(base[i] + radius), 'compatible_point': 'base', 'model_version': spec['model_version'],
                                                               'status': 'primary_standard' if method == 'standard_base' else 'secondary_diagnostic_original_development_rejection_retained'})
                if 'classifiers' in outputs:
                    item['classifiers'] = {window: {'score': float(values[i]), 'window': spec['windows'][window], 'calibrated_probability': False} for window, values in classifiers.items()}
            if projected is not None:
                item['projection'] = {'coordinates': projected[i].tolist(), 'method': spec['projection']['method'], 'display_only': True,
                                      'projection_version': spec['model_version'] + '-pca-v1', 'not_a_reliability_score': True}
            result[identity] = item
        return result

    @staticmethod
    def _network(identity, anchors, spec, query_formula):
        nodes = [{'id': identity, 'role': 'query', 'formula': query_formula}] + [{'id': anchor['canonical_id'], 'role': 'training_analogue', 'formula': spec['training'][anchor['training_position']]['formula']} for anchor in anchors]
        edges = [{'source': identity, 'target': anchor['canonical_id'], **{key: value for key, value in anchor.items() if key not in ['canonical_id', 'training_position']}} for anchor in anchors]
        return {'nodes': nodes, 'edges': edges, 'layout': None, 'relationship_only': True}

    def rank(self, property_id, candidates, *, target_range=(.8, 2.5), budget=20, strategy='ensemble_penalty', model_version=None):
        from .ranking import rank_response

        spec = self.bundle.property(property_id, model_version)
        if property_id != BANDGAP:
            raise RequestError('unsupported_screening', 'Tc discovery ranking is unavailable.')
        response = self.predict(property_id, candidates, requested_outputs=['base', 'ensemble', 'analogue', 'classifiers', 'support'])
        return rank_response(response, spec, target_range, budget, strategy)

    def compare(self, property_id, candidates, *, target_range=(.8, 2.5), budget=20, strategies=('point', 'strict_corrected', 'classifier', 'ensemble_penalty')):
        from .ranking import compare_rankings, rank_response

        spec = self.bundle.property(property_id)
        if property_id != BANDGAP:
            raise RequestError('unsupported_screening', 'Tc discovery ranking is unavailable.')
        if not isinstance(strategies, (list, tuple)) or not all(isinstance(s, str) for s in strategies) or len(set(strategies)) != len(strategies) or len(strategies) > 6:
            raise RequestError('invalid_strategies', 'Choose unique supported ranking strategies.')
        response = self.predict(property_id, candidates, requested_outputs=['base', 'ensemble', 'analogue', 'classifiers', 'support'])
        rankings = [rank_response(response, spec, target_range, budget, strategy) for strategy in strategies]
        return {'schema_version': SCHEMA_VERSION, 'mode': 'live', 'rankings': rankings, 'comparison': compare_rankings(rankings), 'provenance': response['provenance']}

    def periodic_table(self, property_id, response=None):
        from .visualisation import periodic_table

        spec = self.bundle.property(property_id)
        if response and response['property_id'] != property_id:
            raise RequestError('incompatible_property', 'Candidate response and periodic training context must use the same property.')
        return periodic_table(self.support[property_id].ids, response, property_id, spec['model_version'], spec['training_identity_sha256'])

    def evidence(self, table=None):
        import json

        from .artifacts import sha

        path = self.bundle.directory / 'evidence.json'
        if sha(path) != self.bundle.manifest['files_sha256']['evidence.json']:
            raise RequestError('artifact_checksum', 'Saved research-evidence artifact changed after startup.')
        document = json.loads(path.read_text())
        if table is not None:
            if not isinstance(table, str) or table not in document['tables']:
                raise RequestError('unsupported_evidence_table', 'Unknown aggregate evidence table.')
            document['tables'] = {table: document['tables'][table]}
        return document
