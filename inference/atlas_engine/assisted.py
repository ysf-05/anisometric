"""Version 3 band gaps: the Version 2 ensemble taught by calculated materials.

The method is Version 2's: the mean of two individually clipped LightGBM models, with
two-group split-conformal intervals. Its inputs gain ten columns from
:meth:`AtlasEngine.assistance`. Critical temperature is untouched. A request that names the
Version 2 model still gets the Version 2 answer, so older clients and saved work keep working.
"""

import copy

import numpy as np
from bandgap_engine.engine_v2 import EngineV2
from bandgap_engine.schemas import BANDGAP

from bandgap_atlas.v2_runtime import NativeLGBM, mondrian_bounds


class AssistedEngine(EngineV2):
    def __init__(self, *args, atlas, **kwargs):
        super().__init__(*args, **kwargs)
        self.atlas = atlas
        served = atlas.manifest['band_gap']
        base = self.specs[BANDGAP]
        text = atlas.config['band_gap']
        self.members = {name: NativeLGBM(atlas.directory, m) for name, m in served['models'].items()}
        self.assisted = base | {
            'bundle': base['bundle'] | {k: served[k] for k in ('model_version', 'interval', 'models')},
            'app': base['app'] | {k: text[k] for k in ('point_estimator', 'qualifications', 'evidence')},
        }

    def property(self, property_id, model_version=None):
        if property_id == BANDGAP and model_version in (None, self.assisted['bundle']['model_version']):
            return self.assisted
        return super().property(property_id, model_version)

    def provenance(self, property_id, model_version=None):
        value = super().provenance(property_id, model_version)
        if value['model_version'] == self.assisted['bundle']['model_version']:
            value |= {'serving_manifest_sha256': self.atlas.manifest_hash, 'scientific_status': 'version3_atlas_assisted; local_inference'}
        return value

    def _native(self, spec, queries, x):
        if spec is not self.assisted:
            return super()._native(spec, queries, x)
        full = np.column_stack([x, [q['fractions'] for q in queries]])
        inputs = np.column_stack([x, self.atlas.assistance(full, [q['canonical_id'] for q in queries], [q['chemical_system'] for q in queries])])
        members = {name: model.predict(inputs) for name, model in self.members.items()}
        point = np.mean(np.column_stack(list(members.values())), axis=1)
        interval = spec['bundle']['interval']
        return {'point': point, 'members': members,
                'intervals': {level: mondrian_bounds(point, q, interval['group_threshold']) for level, q in interval['quantiles'].items()}}

    def registry(self):
        value = super().registry()
        spec, bundle = self.assisted, self.assisted['bundle']
        entry = next(p for p in value['properties'] if p['property_id'] == BANDGAP)
        entry |= {'model_version': bundle['model_version'], 'point_estimator': spec['app']['point_estimator'],
                  'qualifications': copy.deepcopy(spec['app']['qualifications']), 'evidence': copy.deepcopy(spec['app']['evidence']),
                  'serving_manifest_sha256': self.atlas.manifest_hash,
                  'native_artifact_hashes': {name: self.atlas.manifest['files_sha256'][m['file']] for name, m in bundle['models'].items()}}
        entry['calibration'] |= {'group_threshold': bundle['interval']['group_threshold']}
        entry['uncertainty_definitions'] = {'u4_interval': 'Mondrian split-conformal interval around the Version 3 point; two groups split at a predicted 0.1 eV; composition-maximum absolute residuals'}
        return value
