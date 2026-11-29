"""Inventory actual frozen reference artifacts and installed licence notices; no application."""

import json
import re
from importlib.metadata import distribution
from pathlib import Path

from bandgap_atlas.data import sha256, write_json

root = Path(__file__).resolve().parents[1]
out = root / 'results/superconductivity'
primary = 'chemical_system'
old = json.loads((root / 'results/milestone4/final_method_freeze.json').read_text())['specification']
m5 = json.loads((root / 'results/milestone5/model_registry.json').read_text())['models']
bundles = {}
bandgap = [root / m5[f'{primary}__base_xgboost']['path']]
bandgap += [root / m5[f'{primary}__classifier_{window}']['path'] for window in ['primary', 'narrow', 'broad']]
bandgap += [root / 'results/milestone4/local' / old['model_files'][f'{primary}__primary__ensemble_{seed}'] for seed in old['configuration']['ensemble_seeds']]
tc = json.loads((out / 'model_manifest.json').read_text())['models']
sc = [out / 'local' / tc[name]['filename'] for name in ['base', 'distance_reference', *[f'ensemble_{seed}' for seed in json.loads((root / 'configs/superconductivity.json').read_text())['ensemble_seeds']]]]
for name, paths in [('bandgap_primary_models', bandgap), ('Tc_primary_models_and_distance_reference', sc)]:
    bundles[name] = {'artifacts': [{'path': str(path.relative_to(root)), 'bytes': path.stat().st_size, 'sha256': sha256(path)} for path in paths],
        'total_bytes': sum(path.stat().st_size for path in paths), 'production_bundle_created': False}
notices = {}
for name in ['matminer', 'pymatgen', 'pymatgen-core', 'xgboost', 'scikit-learn', 'numpy', 'pandas', 'scipy', 'matplotlib']:
    item = distribution(name)
    files = []
    for filename in item.files or []:
        if 'license' in str(filename).lower() or 'copying' in str(filename).lower():
            path = Path(item.locate_file(filename))
            if path.is_file():
                files.append({'relative_path': str(filename), 'sha256': sha256(path)})
    notices[name] = {'version': item.version, 'licence_expression': item.metadata.get('License-Expression'),
        'licence_field_first_line': (item.metadata.get('License') or '').split('\n')[0],
        'classifiers': [value for value in item.metadata.get_all('Classifier', []) if value.startswith('License')], 'notice_files': files}
measurements = {}
for phase, name in [('preparation', 'prepare_v2.log'), ('protected_evaluation', 'evaluation.log')]:
    log = root / '.cache/milestone6' / name
    content = log.read_text()
    resident = re.search(r'(\d+)\s+maximum resident set size', content)
    wall = re.search(r'([\d.]+) real\s+([\d.]+) user\s+([\d.]+) sys', content)
    measurements[phase] = {'max_resident_set_bytes_macos_time_l': int(resident.group(1)) if resident else None,
        'wall_seconds': float(wall.group(1)) if wall else None, 'user_CPU_seconds': float(wall.group(2)) if wall else None,
        'system_CPU_seconds': float(wall.group(3)) if wall else None,
        'scope': 'whole make research phase on this macOS arm64 machine; not API latency/serving capacity', 'log_sha256': sha256(log)}
write_json(out / 'deployment_audit.json', {'bundles': bundles, 'installed_dependency_licences': notices,
    'resource_measurements': measurements, 'production_engine_or_server_implemented': False,
    'bandgap_additional_reference_requirements': ['training-only canonical identities/formulas/features', 'grouped OOF anchor residuals/median targets where rights permit', 'M4 standard calibration quantiles', 'frozen scaler/feature-table provenance'],
    'Tc_additional_reference_requirements': ['frozen OOF predicted-temperature scale JSON', 'known-superconductor domain warning', 'feature/provenance compatibility'],
    'independent_platform_or_complete_fresh_clone_verified': False, 'global_or_new_application_dependencies_installed': False,
    'script_sha256': sha256(Path(__file__))})
print('Inventoried actual reference artifacts, licence metadata and measured research memory/CPU; no deployment created.')
