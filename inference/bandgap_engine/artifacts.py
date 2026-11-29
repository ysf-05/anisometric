"""Hash-bound native models and array/JSON state. No request-time pickle deserialisation."""

import hashlib
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np

from .schemas import RequestError


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stable_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n')


class NativeModel:
    def __init__(self, directory, spec):
        import xgboost as xgb

        self.spec = spec
        self.statistics = np.asarray(spec['imputer']['statistics'], float)
        self.indicators = np.asarray(spec['imputer']['indicator_features'], int)
        if spec['imputer']['strategy'] != 'median' or not spec['imputer']['keep_empty_features']:
            raise RequestError('artifact_schema', 'Unsupported preprocessing policy.')
        self.booster = xgb.Booster(params={'nthread': 2})
        self.booster.load_model(directory / spec['file'])
        self.booster.set_param({'nthread': 2})

    def predict(self, x):
        x = np.asarray(x, float)
        if x.ndim != 2 or x.shape[1] != len(self.statistics) or np.isinf(x).any():
            raise RequestError('feature_shape', 'Invalid model feature shape or infinite feature.')
        missing = np.isnan(x)
        filled = np.where(missing, self.statistics, x)
        if len(self.indicators):
            filled = np.column_stack([filled, missing[:, self.indicators]])
        result = self.booster.inplace_predict(filled)
        if not np.isfinite(result).all():
            raise RequestError('nonfinite_prediction', 'The scientific model returned a nonfinite result.')
        return result if self.spec['classifier'] else np.maximum(0., result.astype(float))


class Bundle:
    def __init__(self, directory, expected_sha256):
        self.directory = Path(directory).resolve()
        if not isinstance(expected_sha256, str) or len(expected_sha256) != 64 or sha(self.directory / 'manifest.json') != expected_sha256:
            raise RequestError('untrusted_manifest', 'Bundle manifest does not match the independently trusted receipt.')
        self.manifest_hash = expected_sha256
        self.manifest = json.loads((self.directory / 'manifest.json').read_text())
        if self.manifest['schema_version'] != '1.0.0':
            raise RequestError('artifact_schema', 'Unsupported serving-bundle schema.')
        for package, expected in self.manifest['runtime_versions'].items():
            if version(package) != expected:
                raise RequestError('runtime_compatibility', f'{package} differs from the verified runtime version.')
        for name, expected in self.manifest['files_sha256'].items():
            path = self.directory / name
            if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(self.directory):
                raise RequestError('artifact_path', 'Bundle contains an unsafe artifact path.')
            if not path.is_file():
                raise RequestError('artifact_missing', 'An allowlisted local artifact is missing; rebuild from the preserved references.')
            if path.suffix not in {'.json', '.npz', '.ubj'} or sha(path) != expected:
                raise RequestError('artifact_checksum', f'Artifact verification failed: {Path(name).name}.')
        self.models = {}
        self.arrays = {}
        for prop, spec in self.manifest['properties'].items():
            listed = self.manifest['files_sha256']
            if spec['arrays'] not in listed or Path(spec['arrays']).suffix != '.npz' or len(spec['ensemble_members']) != 12 or spec['ensemble_ddof'] != 1:
                raise RequestError('artifact_schema', 'Reference arrays or ensemble configuration are incompatible.')
            if any(model['file'] not in listed or Path(model['file']).suffix != '.ubj' for model in spec['models'].values()):
                raise RequestError('artifact_schema', 'A model is outside the native-artifact allowlist.')
            self.models[prop] = {name: NativeModel(self.directory, model) for name, model in spec['models'].items()}
            with np.load(self.directory / spec['arrays'], allow_pickle=False) as array:
                self.arrays[prop] = {name: array[name] for name in array.files}
            arrays = self.arrays[prop]
            n = len(spec['training'])
            if arrays['scaled_training'].shape != (n, 126) or arrays['fractions'].shape != (n, 118) or arrays['pca_components'].shape != (2, 126):
                raise RequestError('artifact_schema', 'Frozen reference-array shapes are incompatible.')
            for array in arrays.values():
                if not np.isfinite(array).all():
                    raise RequestError('artifact_schema', 'Reference arrays contain nonfinite state.')
                array.flags.writeable = False

    def property(self, property_id, model_version=None):
        if not isinstance(property_id, str) or property_id not in self.manifest['properties']:
            raise RequestError('unsupported_property', 'The requested property has no approved model.')
        spec = self.manifest['properties'][property_id]
        if model_version not in [None, spec['model_version']]:
            raise RequestError('unsupported_model_version', 'Requested model version is not available.')
        return spec
