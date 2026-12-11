"""Bounded CSV import, explicitly requested exports and spreadsheet-safe text cells."""

import csv
import io
import json
import math
from numbers import Real

from .schemas import Limits, RequestError

DEFAULT_LIMITS = Limits()


def read_candidates_csv(text, limits=DEFAULT_LIMITS):
    if not isinstance(text, str) or len(text.encode()) > limits.max_csv_bytes:
        raise RequestError('csv_size_limit', 'CSV input exceeds the permitted byte count.')
    reader = csv.DictReader(io.StringIO(text), strict=True)
    try:
        fields = reader.fieldnames
    except csv.Error as exc:
        raise RequestError('csv_parse', 'Malformed CSV quoting or field size.') from exc
    if not fields or 'formula' not in fields or len(fields) != len(set(fields)) or set(fields) - {'formula', 'user_id'}:
        raise RequestError('csv_schema', 'CSV requires a formula column and optional user_id; duplicate or extra columns are not accepted.')
    candidates = []
    try:
        for i, row in enumerate(reader):
            if i >= limits.max_candidates:
                raise RequestError('batch_limit', 'CSV has too many candidate rows.')
            if None in row:
                raise RequestError('csv_schema', 'CSV row has more fields than its header.')
            candidates.append({'formula': row['formula'], 'user_id': row.get('user_id', str(i))})
    except csv.Error as exc:
        raise RequestError('csv_parse', 'Malformed CSV quoting or field size.') from exc
    return candidates


def safe_cell(value):
    if isinstance(value, Real):
        if not math.isfinite(value):
            raise RequestError('nonfinite_export', 'Nonfinite numerical export is unsupported.')
        return str(value)
    text = str(value) if value is not None else ''
    stripped = text.lstrip(' \t\r\n')
    if text.startswith(('\t', '\r', '\n')) or stripped.startswith(('=', '+', '-', '@')):
        return "'" + text
    return text


V2_INTERVAL_NOTE = 'U4 split-conformal interval for the E1a point; marginal coverage under exchangeability, not a probability for this material'


def export_csv_v2(response):
    """Version 2 rows: E1a/LightGBM-D3 point, compatible U4 interval, cautions and full provenance."""
    output = io.StringIO(newline='')
    fields = ['row_index', 'user_id', 'formula', 'canonical_id', 'property_id', 'units', 'prediction', 'interval_level', 'interval_lower', 'interval_upper',
              'interval_group', 'interval_note', 'identity_cohorts', 'support_cautions', 'imputed_descriptor_count', 'error_code', 'warnings_json',
              'schema_version', 'model_version', 'dataset_doi', 'serving_manifest_sha256', 'application_reference_sha256']
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for row in response['results']:
        interval = next(iter(row['uncertainty']['intervals']), None) if row['uncertainty'] else None
        support = row['chemical_support'] or {}
        values = {'row_index': row['row_index'], 'user_id': row['user_id'], 'formula': row['original_formula'], 'canonical_id': row['canonical_id'],
                  'property_id': response['property_id'], 'units': response['units'], 'prediction': row['point']['base'] if row['point'] else None,
                  'interval_level': interval['level'] if interval else None, 'interval_lower': interval['lower'] if interval else None,
                  'interval_upper': interval['upper'] if interval else None, 'interval_group': interval['group'] if interval else '',
                  'interval_note': V2_INTERVAL_NOTE if interval else ('No calibrated interval for this model' if response['units'] == 'K' and row['point'] else ''),
                  'identity_cohorts': ';'.join(row['identity_status']['cohorts']) if row['identity_status'] else '',
                  'support_cautions': ';'.join(support.get('cautions', [])), 'imputed_descriptor_count': support.get('imputed_descriptor_count'),
                  'error_code': row['error']['code'] if row['error'] else '', 'warnings_json': json.dumps(row['warnings']),
                  'schema_version': response['schema_version'], 'model_version': response['model_version'], 'dataset_doi': response['provenance']['dataset_doi'],
                  'serving_manifest_sha256': response['provenance']['serving_manifest_sha256'],
                  'application_reference_sha256': response['provenance']['application_reference_sha256']}
        writer.writerow({key: safe_cell(value) for key, value in values.items()})
    return output.getvalue()


def export_rankings_csv_v2(response):
    output = io.StringIO(newline='')
    fields = ['user_id', 'formula', 'canonical_id', 'rank', 'selected', 'prediction', 'interval_level', 'interval_lower', 'interval_upper', 'score', 'strategy',
              'scientific_status', 'support_cautions', 'schema_version', 'model_version', 'serving_manifest_sha256', 'pool_hash']
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for row in response['rankings']:
        interval = row['interval']
        values = {key: row[key] for key in ['user_id', 'formula', 'canonical_id', 'rank', 'selected', 'prediction', 'score']}
        values.update(interval_level=interval['level'] if interval else None, interval_lower=interval['lower'] if interval else None,
                      interval_upper=interval['upper'] if interval else None, strategy=response['strategy'], scientific_status=response['scientific_status'],
                      support_cautions=';'.join(row['cautions']), schema_version=response['schema_version'], model_version=response['model_version'],
                      serving_manifest_sha256=response['provenance']['serving_manifest_sha256'], pool_hash=response['candidate_pool_sha256'])
        writer.writerow({key: safe_cell(values.get(key)) for key in fields})
    return output.getvalue()


def export_csv(response):
    if response.get('schema_version') == '2.0.0':
        return export_csv_v2(response)
    output = io.StringIO(newline='')
    fields = ['row_index', 'user_id', 'formula', 'canonical_id', 'property_id', 'units', 'base_prediction', 'analogue_corrected', 'ensemble_sd', 'predicted_error_scale',
              'intervals_json', 'error_code', 'warnings_json', 'model_version', 'dataset_doi', 'serving_manifest_sha256']
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for row in response['results']:
        values = {'row_index': row['row_index'], 'user_id': row['user_id'], 'formula': row['original_formula'], 'canonical_id': row['canonical_id'],
                  'property_id': response['property_id'], 'units': response['units'], 'model_version': response['model_version'],
                  'dataset_doi': response['provenance']['dataset_doi'], 'serving_manifest_sha256': response['provenance']['serving_manifest_sha256'],
                  'error_code': row['error']['code'] if row['error'] else '', 'warnings_json': json.dumps(row['warnings']),
                  'base_prediction': row['point']['base'] if row['point'] else None,
                  'analogue_corrected': row['point']['analogue_corrected'] if row['point'] else None,
                  'ensemble_sd': row['uncertainty']['ensemble_sd'] if row['uncertainty'] else None,
                  'predicted_error_scale': row['uncertainty']['predicted_error_scale'] if row['uncertainty'] else None,
                  'intervals_json': json.dumps(row['uncertainty']['intervals']) if row['uncertainty'] else ''}
        writer.writerow({key: safe_cell(value) for key, value in values.items()})
    return output.getvalue()


def export_rankings_csv(response):
    if response.get('schema_version') == '2.0.0':
        return export_rankings_csv_v2(response)
    output = io.StringIO(newline='')
    fields = ['user_id', 'formula', 'canonical_id', 'rank', 'selected', 'prediction', 'ensemble_sd', 'score', 'strategy', 'scientific_status', 'model_version', 'pool_hash']
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for row in response['rankings']:
        values = {key: row[key] for key in fields if key in row}
        values.update(strategy=response['strategy'], scientific_status=response['scientific_status'], model_version=response['model_version'], pool_hash=response['candidate_pool_sha256'])
        writer.writerow({key: safe_cell(values.get(key)) for key in fields})
    return output.getvalue()
