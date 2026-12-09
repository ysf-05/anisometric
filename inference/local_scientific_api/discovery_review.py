"""Application eligibility only. Frozen ScientificService/model/ranking logic untouched."""

import hashlib
import json

from bandgap_engine.io import export_rankings_csv
from bandgap_engine.schemas import BANDGAP, RequestError

from .server import MAX_ROWS, Application, validate

CONTRACT = 'anisometric-discovery-review-v1'
POLICY = 'exclude-all-reference-known-v1'
POLICY_V2 = 'exclude-all-reference-known-v2'
QUALIFICATION_V2 = ('Identity flags concern only these supplied queries and the Version 2 reference populations: fitting means the Version 2 training '
                    'compositions (fit + selection); evaluated means the held-out Version 2 calibration cohort. Not identified is not novelty, temporal '
                    'independence or chemical validity. Default discovery excludes both; research mode intentionally includes valid known compounds. '
                    'Scientific scores and methods are unchanged.')
ROUTES = {'/v1/discovery/eligibility', '/v1/discovery/comparisons', '/v1/discovery/exports/rankings'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def category(row):
    if row['error'] is not None:
        return 'invalid'
    flags = row.get('identity_status')
    if not isinstance(flags, dict) or not all(type(flags.get(key)) is bool for key in ['known_training', 'previously_evaluated', 'new_to_dataset']) or not isinstance(flags.get('cohorts'), list):
        return 'unresolved'
    if flags['known_training']:
        return 'fitting'
    if flags['previously_evaluated']:
        return 'evaluated'
    if flags['cohorts'] or not flags['new_to_dataset']:
        return 'other_benchmark'
    return 'not_identified'


def eligibility(response, candidates, mode):
    if not isinstance(mode, str) or mode not in {'discovery', 'research'}:
        raise RequestError('eligibility_mode', 'Choose discovery eligibility or explicit unrestricted research comparison.')
    rows, identities = [], {}
    for row in response['results']:
        kind = category(row)
        identifier = row['canonical_id']
        if identifier:
            if identifier in identities and identities[identifier] != kind:
                raise RequestError('service_failure', 'Equivalent input rows returned inconsistent identity flags.')
            identities[identifier] = kind
        selected = kind == 'not_identified' or (mode == 'research' and kind not in {'invalid', 'unresolved'})
        rows.append({key: row[key] for key in ['row_index', 'user_id', 'original_formula', 'canonical_id', 'error']} |
                    {'category': kind, 'eligible': selected, 'identity_status': row.get('identity_status')})
    if len(rows) != len(candidates) or any(row['row_index'] != i or row['original_formula'] != candidate['formula'] or row['user_id'] != candidate.get('user_id', str(i)) for i, (row, candidate) in enumerate(zip(rows, candidates, strict=True))):
        raise RequestError('service_failure', 'Identity review does not match the complete original input mapping.')
    eligible_candidates = [dict(candidates[i]) for i, row in enumerate(rows) if row['eligible']]
    kinds = ['fitting', 'evaluated', 'other_benchmark', 'not_identified', 'invalid', 'unresolved']
    version2 = response.get('schema_version') == '2.0.0'
    report = {'contract': CONTRACT, 'policy': POLICY_V2 if version2 else POLICY, 'mode': mode, 'property_id': response['property_id'], 'model_version': response['model_version'],
              'serving_manifest_sha256': response['provenance']['serving_manifest_sha256'], 'source_input_sha256': digest(candidates), 'rows': rows,
              'eligible_candidates': eligible_candidates, 'eligible_input_mapping': [{'eligible_row_index': i, 'original_row_index': row['row_index'], 'user_id': row['user_id'], 'canonical_id': row['canonical_id']} for i, row in enumerate(row for row in rows if row['eligible'])], 'summary': {'input_rows': len(rows), 'input_valid_compositions': len(identities),
                  'frozen_flag_rows_may_overlap': {key: sum(bool((row['identity_status'] or {}).get(key)) for row in rows) for key in ['known_training', 'previously_evaluated', 'new_to_dataset']}, 'eligible_rows': len(eligible_candidates), 'eligible_compositions': len({row['canonical_id'] for row in rows if row['eligible']}),
                  'excluded_rows': sum(not row['eligible'] for row in rows), 'categories': {kind: {'rows': sum(row['category'] == kind for row in rows), 'compositions': len({row['canonical_id'] for row in rows if row['category'] == kind and row['canonical_id']})} for kind in kinds}},
              'qualification': QUALIFICATION_V2 if version2 else 'Identity flags concern only these supplied queries and available frozen benchmark references. Not identified is not novelty, temporal independence or chemical validity. Default discovery excludes fitting/evaluated/other reference-known identities; research mode intentionally includes valid known compounds. Scientific scores/methods are unchanged.'}
    report['review_sha256'] = digest(report)
    return report


class ReviewedApplication(Application):
    def review(self, body):
        self.service._fields(body, {'property_id', 'candidates'}, {'model_version', 'eligibility_mode'})
        request = {key: body[key] for key in ['property_id', 'candidates', 'model_version'] if key in body}
        validate(request, 'PredictionRequest', self.schema)
        if body['property_id'] != BANDGAP:
            raise RequestError('unsupported_screening', 'Discovery eligibility/ranking is band-gap-only; no Tc screening is supported.')
        if not 1 <= len(body['candidates']) <= MAX_ROWS:
            raise RequestError('workload_limit', 'Review one complete population of 1–128 original rows; never combine independently ranked batches.')
        response = self.service.predict({**request, 'requested_outputs': ['base']})
        validate(response, 'PredictionResponse', self.schema)
        if response['mode'] != 'live':
            raise RequestError('service_failure', 'Identity review requires a genuine frozen-service response.')
        return eligibility(response, body['candidates'], body.get('eligibility_mode', 'discovery'))

    def dispatch(self, method, path, body=None):
        if path not in ROUTES:
            return super().dispatch(method, path, body)
        if self.service is None:
            raise RequestError('service_unavailable', 'Verified scientific artifacts/runtime are unavailable; no identity catalogue or fixture fallback is used.')
        if method != 'POST':
            raise RequestError('not_found', 'Use a bounded POST for candidate eligibility; no identity catalogue route exists.')
        if path == '/v1/discovery/eligibility':
            return self.review(body), 'application/json'
        exporting = path.endswith('/exports/rankings')
        required = {'property_id', 'candidates', 'target_range', 'budget', 'review_sha256'} | ({'strategy'} if exporting else {'strategies'})
        self.service._fields(body, required, {'model_version', 'eligibility_mode'})
        report = self.review({key: body[key] for key in ['property_id', 'candidates', 'model_version', 'eligibility_mode'] if key in body})
        if body['review_sha256'] != report['review_sha256']:
            raise RequestError('eligibility_changed', 'The candidate eligibility population has changed or was not acknowledged. Review the complete population before ranking/export.')
        if not report['eligible_candidates']:
            raise RequestError('empty_eligible_population', 'No eligible compositions remain. Supply other inputs or explicitly choose unrestricted research comparison; no population was substituted.')
        request = {key: value for key, value in body.items() if key not in {'eligibility_mode', 'review_sha256'}}
        request['candidates'] = report['eligible_candidates']
        validate(request, 'RankingRequest' if exporting else 'ComparisonRequest', self.schema)
        result = self.service.rank(request) if exporting else self.service.compare(request)
        validate(result, 'RankingResponse' if exporting else 'ComparisonResponse', self.schema)
        if result['mode'] != 'live':
            raise RequestError('service_failure', 'Ranked response must remain genuine.')
        if exporting:
            return export_rankings_csv(result), 'text/csv'
        return {'contract': CONTRACT, 'eligibility': report, 'comparison': result}, 'application/json'
