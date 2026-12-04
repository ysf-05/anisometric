"""Bounded application candidate preparation. No models, targets or training catalogue.

Composition validation is frozen Python policy; suggestions are hypothetical only.
"""

import copy
import json
import re
import time
from collections import OrderedDict
from datetime import datetime, timezone
from urllib.parse import urlencode

from bandgap_engine.formulas import validate_formula
from bandgap_engine.schemas import BANDGAP, RequestError
from pymatgen.core import Element

from .candidate_compatibility import POLICY, compatibility
from .contracts import MAX_PROVIDER_JSON, StructureError, encoded, fields, now, sha
from .identity import cod_formula, hill_formula

CONTRACT = 'anisometric-discovery-v1'
METHOD = POLICY['method']
MAX_RECORDS, MAX_CANDIDATES = 512, 128
QUALIFICATION = ('Composition-only candidate preparation, not material discovery. Provider labels are metadata, not proof of experimental validity or CIF consistency. '
                 'Suggestions are hypothetical: no charge balance, stability, synthesis feasibility, structural similarity or novelty is established. '
                 'No external property labels or private training catalogue are used. Ranking scores are not calibrated success probabilities or prospective performance.')


class DiscoveryError(StructureError):
    def as_dict(self):
        return {'contract': CONTRACT, 'error': {'code': self.code, 'message': self.message}}


def fail(code, message, status=422):
    raise DiscoveryError(code, message, status)


def exact(value, required, optional=()):
    try:
        fields(value, required, optional)
    except StructureError:
        fail('request_schema', 'Candidate-preparation fields do not match the local discovery contract.')


def identity(formula):
    try:
        return validate_formula(formula, BANDGAP)
    except RequestError as exc:
        fail(exc.code, str(exc))


def elements(value, maximum):
    if not isinstance(value, list) or len(value) > maximum:
        fail('element_constraints', f'Use at most {maximum} explicit element symbols.')
    try:
        if any(not isinstance(v, str) or not re.fullmatch(r'[A-Z][a-z]?', v) or Element(v).symbol != v for v in value):
            raise ValueError()
    except (ValueError, TypeError):
        fail('element_constraints', 'Supply exact supported element symbols, not formulas, URLs, wildcards or atomic sites.')
    if len(value) != len(set(value)):
        fail('element_constraints', 'Element constraints must not contain duplicates.')
    return sorted(value)


def constraints(body):
    value = body.get('constraints', {})
    exact(value, set(), {'include', 'exclude', 'min_elements', 'max_elements', 'exact_system'})
    include, exclude = elements(value.get('include', []), 8), elements(value.get('exclude', []), 4)
    system = elements(value.get('exact_system', []), 6)
    minimum, maximum = value.get('min_elements', 1), value.get('max_elements', 6)
    if type(minimum) is not int or type(maximum) is not int or not 1 <= minimum <= maximum <= 6:
        fail('element_constraints', 'Distinct-element bounds must be integers from 1 to 6, minimum no greater than maximum.')
    if set(include) & set(exclude) or (system and (not set(include) <= set(system) or set(system) & set(exclude) or not minimum <= len(system) <= maximum)):
        fail('element_constraints', 'Inclusion, exclusion, exact system and element-count bounds conflict.')
    if len(include) > maximum:
        fail('element_constraints', 'Required elements exceed the maximum system size.')
    return {'include': include, 'exclude': exclude, 'min_elements': minimum, 'max_elements': maximum, 'exact_system': system}


def eligible(metadata, query):
    values = set(metadata['parts'])
    return (set(query['include']) <= values and not set(query['exclude']) & values and
            query['min_elements'] <= len(values) <= query['max_elements'] and
            (not query['exact_system'] or values == set(query['exact_system'])))


def boolean(body, name):
    value = body.get(name, False)
    if not isinstance(value, bool):
        fail('request_schema', name + ' must be boolean.')
    return value


class CodCompositions:
    """Reuse the SAME fixed destination, bounded reader, redirect and pacing state."""
    def __init__(self, structural):
        self.structural = structural

    def fetch(self, query):
        provider = self.structural.provider
        required = query['exact_system'] or query['include']
        if not required:
            fail('unsupported_query', 'COD sourcing requires at least one included element or an exact chemical system. Narrow the query; no unbounded catalogue fetch is permitted.')
        params = {**{f'el{i+1}': v for i, v in enumerate(required)}, **{f'nel{i+1}': v for i, v in enumerate(query['exclude'])},
                  'strictmin': len(required) if query['exact_system'] else query['min_elements'], 'strictmax': len(required) if query['exact_system'] else query['max_elements']}
        count_raw = provider._get('/result?' + urlencode({**params, 'format': 'count'}), 100)
        if not re.fullmatch(rb'\s*\d{1,9}\s*', count_raw):
            fail('provider_schema', 'COD did not return a bounded integer match count.', 503)
        count = int(count_raw)
        if count > MAX_RECORDS:
            fail('query_too_broad', f'COD reports {count} records, above the 512-record retrieval bound. Narrow the elements/system; no metadata population was downloaded.', 422)
        if not count:
            return [], count, sha(count_raw)
        raw = provider._get('/result?' + urlencode({**params, 'format': 'json'}), MAX_PROVIDER_JSON)
        try:
            rows = json.loads(raw, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
            if not isinstance(rows, list) or len(rows) > MAX_RECORDS or any(not isinstance(row, dict) for row in rows):
                raise ValueError()
        except (ValueError, UnicodeError, RecursionError):
            fail('provider_schema', 'COD returned malformed or excessive composition metadata.', 503)
        # The search is not transactional. Preserve both counts, never assume equality.
        allowed = {'file', 'formula', 'mineral', 'chemname', 'commonname', 'authors', 'year', 'title', 'journal', 'doi', 'flags', 'duplicateof'}
        return [{key: str(value)[:1000] for key, value in row.items() if key in allowed and value is not None} for row in rows], count, sha(raw)


class Discovery:
    def __init__(self, structural, source=None, clock=time.monotonic, retained=None):
        self.structural, self.source = structural, source or CodCompositions(structural)
        self.clock, self.populations = clock, OrderedDict()
        self.retained = retained

    def status(self):
        return {'contract': CONTRACT, 'property_id': BANDGAP, 'max_candidates': MAX_CANDIDATES, 'max_provider_records': MAX_RECORDS,
                'generation_method': METHOD, 'supported_substitution_groups': [1, 2, 13, 14, 15, 16, 17], 'population_ttl_seconds': None if self.retained is not None else 3600,
                'cached_populations': 16, 'materials_project': 'future_only_not_configured', 'qualification': QUALIFICATION}

    def register(self, records, query, limit, context):
        if type(limit) is not int or not 1 <= limit <= MAX_CANDIDATES:
            fail('population_limit', 'Candidate limits must be integers from 1 to 128; no independently ranked batching is supported.')
        if len(records) > MAX_RECORDS:
            fail('population_limit', 'Source record population exceeds the 512-record preparation bound.')
        candidates, issues, filtered = OrderedDict(), [], 0
        for index, (formula, source) in enumerate(records):
            try:
                metadata = identity(formula)
            except DiscoveryError as exc:
                issues.append({'source_index': index, 'source_id': source['source_id'], 'formula': str(formula)[:512], 'code': exc.code})
                continue
            if not eligible(metadata, query):
                filtered += 1
                continue
            canonical = metadata['canonical_id']
            if canonical not in candidates:
                candidates[canonical] = {'formula': formula, 'user_id': 'candidate-' + str(len(candidates) + 1).zfill(4), 'canonical_id': canonical, 'chemical_system': metadata['chemical_system'], 'sources': []}
            candidates[canonical]['sources'].append(copy.deepcopy(source))
        values = list(candidates.values())
        payload = {'contract': CONTRACT, 'property_id': BANDGAP, 'constraints': query, 'context': context, 'candidates': values[:limit], 'issues': issues,
                   'summary': {'input_records': len(records), 'invalid_records': len(issues), 'filtered_records': filtered, 'unique_before_limit': len(values),
                               'population_size': min(limit, len(values)), 'truncated_compositions': max(0, len(values)-limit),
                               'merged_equivalent_records': sum(len(row['sources'])-1 for row in values)}, 'qualification': QUALIFICATION}
        return self.remember(payload)

    def remember(self, payload):
        payload = copy.deepcopy(payload)
        payload.pop('population_id', None)
        payload['population_id'] = 'population_' + sha(encoded(payload))
        if len(encoded(payload)) > 1_200_000:
            fail('population_limit', 'Prepared provenance exceeds its bounded local response; narrow the query.')
        if self.retained is not None:
            self.retained.put(payload)
        self.populations[payload['population_id']] = (self.clock(), payload)
        while len(self.populations) > 16:
            self.populations.popitem(last=False)
        return copy.deepcopy(payload)

    def get(self, identifier):
        if not isinstance(identifier, str) or not re.fullmatch(r'population_[0-9a-f]{64}', identifier):
            fail('invalid_population', 'Select a population prepared by this local application.')
        if self.retained is not None:
            saved = self.retained.get(identifier)
            if saved is not None:
                return copy.deepcopy(saved)
        item = self.populations.get(identifier)
        if item is None or self.clock() - item[0] >= 3600:
            self.populations.pop(identifier, None)
            fail('population_expired', 'Prepared source population expired or the local service restarted. Prepare it again; no source association was fabricated.', 404)
        return copy.deepcopy(item[1])

    @staticmethod
    def property(body):
        if body.get('property_id') != BANDGAP:
            fail('unsupported_capability', 'Candidate sourcing/suggestion is band-gap-only. Tc remains conditional manual prediction, not screening or superconductivity discovery.')

    def manual(self, body):
        exact(body, {'property_id', 'candidates'}, {'constraints', 'limit'})
        self.property(body)
        rows = body['candidates']
        if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_CANDIDATES:
            fail('population_limit', 'Review from 1 to 128 original manual rows at once.')
        records = []
        for index, row in enumerate(rows):
            exact(row, {'formula'}, {'user_id'})
            if not isinstance(row['formula'], str) or len(row['formula']) > 2000 or (row.get('user_id') is not None and (not isinstance(row['user_id'], str) or len(row['user_id']) > 1000)):
                fail('request_schema', 'Manual formulas and IDs must be bounded strings.')
            source = {'kind': 'user_composition', 'source_id': f'user-row-{index}', 'input_index': index, 'original_formula': row['formula'], 'original_user_id': row.get('user_id'), 'qualification': 'User-supplied composition; no experimental or structural validity established.'}
            records.append((row['formula'], source))
        return self.register(records, constraints(body), body.get('limit', 128), {'method': 'manual_review', 'original_rows': len(rows)})

    def generate(self, body):
        exact(body, {'property_id', 'seed', 'replace_element', 'replacements'}, {'constraints', 'limit'})
        self.property(body)
        metadata = identity(body['seed'])
        selected = elements([body['replace_element']], 1)[0]
        targets = elements(body['replacements'], 8)
        if selected not in metadata['parts'] or not targets or not 2 <= len(metadata['parts']) <= 6:
            fail('unsupported_generation', 'Select one element species present in a 2–6-element seed and 1–8 explicit replacements.')
        group = Element(selected).group
        if group not in {1, 2, 13, 14, 15, 16, 17}:
            fail('unsupported_generation', 'This assessed heuristic supports main groups 1,2,13–17 only; transition, f-block and noble-gas suggestions are unavailable.')
        for target in targets:
            if target in metadata['parts'] or Element(target).group != group:
                fail('unsupported_generation', 'Replacements must be absent from the seed and in the same supported main group; no merging species or cross-group substitution.')
        records, rejected = [], []
        for target in targets:
            assessment = compatibility(metadata['parts'], selected, target)
            if not assessment['accepted']:
                rejected.append({'replacement': target, **assessment})
                continue
            parts = {target if symbol == selected else symbol: amount for symbol, amount in metadata['parts'].items()}
            formula = hill_formula({'parts': parts}).replace(' ', '')
            source = {'kind': 'hypothetical_suggestion', 'source_id': sha(encoded([METHOD, body['seed'], selected, target])), 'method': METHOD, 'seed_formula': body['seed'],
                      'replace_element': selected, 'replacement': target, 'original_formula': formula, 'compatibility': assessment, 'qualification': 'Hypothetical whole-species same-main-group substitution retaining stoichiometric ratios. Not a site/phase analogue, charge-balance, stability, novelty or synthesis claim.'}
            records.append((formula, source))
        return self.register(records, constraints(body), body.get('limit', 128), {'method': METHOD, 'seed': body['seed'], 'replace_element': selected, 'replacements': targets, 'rejected_suggestions': rejected, 'compatibility_protocol': METHOD})

    def documented(self, body):
        exact(body, {'property_id', 'constraints'}, {'limit', 'offline', 'refresh'})
        self.property(body)
        query, provider = constraints(body), self.structural.provider
        if not query['include'] and not query['exact_system']:
            fail('unsupported_query', 'COD sourcing requires explicit included elements or an exact chemical system.')
        offline, refresh = boolean(body, 'offline'), boolean(body, 'refresh')
        cache_key = 'discovery-v1:' + sha(encoded(query))
        saved = self.structural.cache.get_query(provider.name, BANDGAP, cache_key)
        try:
            age = (datetime.now(timezone.utc)-datetime.fromisoformat(saved['retrieved_at'])).total_seconds() if saved else None
        except (ValueError, TypeError, KeyError):
            fail('cache_corrupt', 'Cached candidate metadata has invalid retrieval provenance.', 503)
        if offline and not saved:
            fail('offline_missing', 'No cached metadata population matches these exact constraints. Offline access makes no provider request.', 404)
        if offline or (saved and 0 <= age < 86400 and not refresh):
            access = 'offline_metadata' if offline else 'cached_metadata'
        else:
            rows, count, digest = self.source.fetch(query)
            saved = {'rows': rows, 'reported_count': count, 'response_sha256': digest, 'retrieved_at': now()}
            self.structural.cache.put_query(provider.name, BANDGAP, cache_key, saved)
            access = 'provider_metadata'
        cached = []
        # Cache validation is deliberate: corrupt verified records are errors, not trusted claims.
        for path in sorted(self.structural.cache.root.glob('structure_*.json'))[:64]:
            record, _ = self.structural.cache.get_record(path.stem)
            if record['kind'] == 'cod':
                cached.append(record)
        records, rejected = [], []
        for index, row in enumerate(sorted(saved['rows'], key=lambda row: str(row.get('file', '')))):
            identifier = row.get('file')
            if not isinstance(identifier, str) or not re.fullmatch(r'[1-9][0-9]{6}', identifier) or row.get('duplicateof') or any(flag in str(row.get('flags', '')).lower() for flag in ['theoretical', 'error']):
                rejected.append({'source_index': index, 'code': 'excluded_record_metadata'})
                continue
            try:
                cod_formula(row.get('formula'), BANDGAP)
                formula = ''.join(row['formula'].strip().removeprefix('-').removesuffix('-').split())
            except StructureError as exc:
                formula = str(row.get('formula', ''))[:512]
                rejected.append({'source_index': index, 'code': exc.code, 'provider_id': identifier})
                continue
            canonical = identity(formula)['canonical_id']
            verified = next((record for record in cached if record['provider_id'] == identifier and record['canonical_by_property'][BANDGAP] == canonical), None)
            source = {'kind': 'cod_metadata', 'source_id': provider.name+':'+identifier, 'provider': provider.name, 'provider_id': identifier,
                      'original_formula': row['formula'], 'source_url': provider.base+'/'+identifier+'.html', 'retrieved_at': saved['retrieved_at'],
                      'reference': ' '.join(str(row.get(key, ''))[:1000] for key in ['authors', 'year', 'title', 'journal']).strip(), 'doi': row.get('doi'),
                      'licence': 'COD public-domain/CC0 dedication; acknowledge original structural authors. Original publication rights separate.',
                      'verification': 'cif_composition_verified' if verified else 'provider_metadata_only',
                      'cif_sha256': verified['cif_sha256'] if verified else None, 'cif_retrieved_at': verified['retrieved_at'] if verified else None,
                      'qualification': 'Provider-reported composition metadata; actual structure/experimental validity not established by this search. Matching independently parsed cached CIF, if stated, does not establish phase stability or measurement linkage.'}
            records.append((formula, source))
        return self.register(records, query, body.get('limit', 128), {'method': 'cod_composition_metadata', 'provider': provider.name, 'access': access,
                            'retrieved_at': saved['retrieved_at'], 'reported_count': saved['reported_count'], 'metadata_rows_received': len(saved['rows']),
                            'rejected_metadata': rejected, 'response_sha256': saved['response_sha256'], 'pagination': 'No pagination or bulk download; count preflight refuses >512 records. Population limit/truncation is explicit.'})

    def cached(self, body):
        exact(body, {'property_id'}, {'constraints', 'limit'})
        self.property(body)
        records = []
        for path in sorted(self.structural.cache.root.glob('structure_*.json'))[:64]:
            record, _ = self.structural.cache.get_record(path.stem)
            formula = ''.join(record['display']['formulaLabel'].split())
            source = {'kind': 'cod_cif' if record['kind'] == 'cod' else 'user_cif', 'source_id': path.stem, 'provider_id': record['provider_id'],
                      'original_formula': record['display']['formulaLabel'], 'source_url': record['source_url'], 'retrieved_at': record['retrieved_at'],
                      'reference': record['metadata']['reference'], 'licence': record['metadata']['licence'], 'cif_sha256': record['cif_sha256'],
                      'verification': 'cif_composition_verified', 'qualification': 'Locally parsed and composition-checked CIF, independent of model inference. User CIF rights/experimental status are unverified; no stable phase or measurement assignment.'}
            records.append((formula, source))
        return self.register(records, constraints(body), body.get('limit', 128), {'method': 'verified_local_cif_compositions', 'access': 'offline', 'cached_records': len(records)})

    def review(self, body):
        exact(body, {'property_id', 'population_id', 'keep_ids'})
        self.property(body)
        pool = self.get(body['population_id'])
        ids = body['keep_ids']
        if not isinstance(ids, list) or len(ids) > 128 or any(not isinstance(v, str) for v in ids) or len(ids) != len(set(ids)) or not set(ids) <= {row['user_id'] for row in pool['candidates']}:
            fail('invalid_population', 'Review must select unique original row IDs from this complete prepared population.')
        original = pool['population_id']
        pool['candidates'] = [row for row in pool['candidates'] if row['user_id'] in ids]
        pool['summary']['population_size'] = len(ids)
        pool['context'] = {**pool['context'], 'parent_population_id': original, 'manually_removed': pool['summary'].get('reviewed_removals', 0) + len(self.get(original)['candidates'])-len(ids)}
        pool['summary']['reviewed_removals'] = pool['context']['manually_removed']
        return self.remember(pool)

    def export(self, body):
        exact(body, {'property_id', 'population_id'}, {'canonical_ids'})
        self.property(body)
        pool = self.get(body['population_id'])
        if 'canonical_ids' in body:
            ids = body['canonical_ids']
            if not isinstance(ids, list) or not 1 <= len(ids) <= 128 or any(not isinstance(v, str) for v in ids) or not set(ids) <= {row['canonical_id'] for row in pool['candidates']}:
                fail('invalid_population', 'Provenance export must reference compositions in the retained source population.')
            pool['export_selection'] = ids
            pool['candidates'] = [row for row in pool['candidates'] if row['canonical_id'] in ids]
        return pool
