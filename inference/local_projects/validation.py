"""Application snapshot shape/identity validation, reusing frozen scientific schemas."""

from jsonschema import Draft202012Validator

from .store import digest, require


def validate_state(state):
    from local_scientific_api.server import contract_for
    checked = set()

    def scientific(value, kind):
        require(isinstance(value, dict))
        key = (kind, digest(value))
        if key not in checked:
            contract = contract_for(value)
            require(contract is not None, 'Saved scientific response has an unsupported schema version.')
            require(Draft202012Validator({'$defs': contract['$defs'], '$ref': '#/$defs/'+kind}).is_valid(value), 'Saved scientific response has an incompatible schema.')
            require(value.get('mode') == 'live', 'Synthetic packets cannot enter research projects.')
            checked.add(key)

    def recipe(value):
        require(isinstance(value, dict) and value.get('source') in {'manual', 'generate', 'cod', 'cache'}, 'Incomplete source recipe.')
        for field in ['include', 'exclude', 'system', 'seed', 'replace', 'targets']:
            require(isinstance(value.get(field), str) and len(value[field]) <= 2000)
        for field in ['minimum', 'maximum', 'limit']:
            require(type(value.get(field)) in {int, float})
        require(type(value.get('offline')) is bool)

    def session(value):
        require(isinstance(value, dict) and value.get('property') in {'experimental_bandgap_eV', 'critical_temperature_K'}, 'Incomplete candidate session.')
        require(isinstance(value.get('text'), str) and len(value['text']) <= 2_000_000)
        require(value.get('format') in {'formulas', 'csv'} and value.get('rankingMode') in {'discovery', 'research'})
        require(isinstance(value.get('range'), list) and len(value['range']) == 2 and all(type(v) in {int, float} for v in value['range']))
        require(type(value.get('budget')) in {int, float} and isinstance(value.get('strategy'), str))
        require(value.get('selected') is None or isinstance(value['selected'], str))
        require(value.get('selectedRowIndex') is None or type(value['selectedRowIndex']) is int)
        if value.get('response') is not None:
            scientific(value['response'], 'PredictionResponse')
            require(value['response']['property_id'] == value['property'])
        if value.get('comparison') is not None:
            scientific(value['comparison'], 'ComparisonResponse')
        if value.get('candidates') is not None:
            require(isinstance(value['candidates'], list) and len(value['candidates']) <= 128)
        if value.get('population') is not None:
            require(value['population'].get('contract') == 'anisometric-discovery-v1')

    def material(value):
        require(isinstance(value, dict) and isinstance(value.get('row'), dict))
        scientific(value.get('response'), 'PredictionResponse')
        require(any(row == value['row'] for row in value['response']['results']), 'Saved material must retain its exact original result row.')
        require(not value['row']['error'] and value['row']['point'] is not None)
        require(isinstance(value.get('note', ''), str) and len(value.get('note', '')) <= 2000)

    recipe(state['recipe'])
    session(state['discoverySession'])
    require(state.get('response') is None or isinstance(state['response'], dict))
    if state.get('response') is not None:
        scientific(state['response'], 'PredictionResponse')
        require(any(row['row_index'] == state['analysisIndex'] for row in state['response']['results']))
    for value in state['shortlist'].values():
        material(value)
    for title, items in state['lists'].items():
        require(0 < len(title) <= 120 and isinstance(items, dict) and len(items) <= 1024)
        for value in items.values():
            material(value)
    for inv in state['investigations']:
        scientific(inv['response'], 'PredictionResponse')
        require(isinstance(inv.get('name'), str) and len(inv['name']) <= 2000)
    runs = state.get('screenings', [])
    require(isinstance(runs, list) and len(runs) <= 64)
    for run in runs:
        require(isinstance(run, dict) and all(isinstance(run.get(k), str) for k in ['id', 'name', 'savedAt']))
        recipe(run.get('recipe'))
        session(run.get('session'))
    e = state['exploration']
    require(e.get('tab') in {'space', 'elements', 'analogue'} and isinstance(e.get('system'), str), 'Incomplete exploration context.')
    require(e.get('element') is None or isinstance(e['element'], str))
    require(isinstance(e.get('camera'), dict) and all(type(e['camera'].get(k)) in {int, float} for k in ['x', 'y', 'zoom']))
    require(e.get('colour') in {'property', 'sd'})
    require(isinstance(e.get('cached', {}), dict) and len(e.get('cached', {})) <= 8)
    for packet in e.get('cached', {}).values():
        scientific(packet.get('projection'), 'ProjectionResponse')
        scientific(packet.get('periodic'), 'PeriodicTableResponse')
        # Projection coordinates of different model versions are never paired.
        require(packet['projection']['model_version'] == packet['periodic']['model_version'], 'Cached exploration mixes model versions.')
    for value in state['structures'].values():
        require(isinstance(value, dict))
        if value.get('packet'):
            packet = value['packet']
            require(packet.get('contract') == 'anisometric-structures-v1')
            record = packet.get('record', {})
            require(record.get('kind') in {'user', 'cod'} and record.get('display', {}).get('displayOnly') is True)
            require(record.get('canonical_by_property', {}).get(packet.get('property_id')) == packet.get('canonical_id'))
            source = record.get('source_url')
            require(source is None if record['kind'] == 'user' else source in [f"https://qiserver.ugr.es/cod/{record.get('provider_id')}.html", f"https://www.crystallography.net/cod/{record.get('provider_id')}.html"])
