"""One formula in, one material profile out.

Five kinds of number are kept apart in every response, because they mean different things:

* ``measured_gap``: a published laboratory measurement for this exact composition, with its source;
* ``calculated``: looked up in the Materials Project snapshot for this exact composition;
* ``estimate``: predicted by a model trained on calculated values;
* ``measured-scale estimate``: predicted by a model trained on measurements;
* ``derived``: arithmetic on the numbers above.
"""

import hashlib
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from bandgap_engine.formulas import validate_formula
from bandgap_engine.schemas import BANDGAP, RequestError

from anisometric_atlas.hull import Hull

from .mechanics import derived
from .models import FoldEnsemble, Trees

CONTRACT = 'anisometric-atlas-profile-1'
MAP_CONTRACT = 'anisometric-atlas-map-1'
BUNDLE = 'anisometric-atlas-bundle-1'
CONFIG = Path(__file__).resolve().parents[2] / 'configs/atlas.json'
ALLOWED = {'.json', '.npz', '.txt'}
MAX_PHASES = 160
MAX_ELEMENTS = 8
# Diamond has a shear to bulk ratio of about 1.2. Above that the hardness fit is extrapolating, and it badly
# overstates soft solids such as beryllium metal, so no value is given.
HARDNESS_LIMIT = 1.25
# The most stable form of each is a stack of weakly bound sheets, where one average stiffness says nothing about hardness.
LAYERED = {'C:1': ('graphite', 'diamond'), 'B:1/2|N:1/2': ('hexagonal boron nitride', 'cubic boron nitride')}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rounded(value, digits=6):
    return None if value is None or not np.isfinite(value) else round(float(value), digits)


class AtlasEngine:
    def __init__(self, directory, *, expected_manifest_sha256, config_path=CONFIG):
        self.directory = Path(directory).resolve()
        manifest = self.directory / 'manifest.json'
        if not isinstance(expected_manifest_sha256, str) or not manifest.is_file() or sha256(manifest) != expected_manifest_sha256:
            raise RequestError('untrusted_manifest', 'Atlas bundle does not match its trusted receipt.')
        self.manifest = json.loads(manifest.read_text())
        if self.manifest.get('contract') != BUNDLE:
            raise RequestError('artifact_schema', 'Unsupported atlas bundle.')
        for name, digest in self.manifest['files_sha256'].items():
            path = self.directory / name
            if Path(name).name != name or path.is_symlink() or path.suffix not in ALLOWED or not path.is_file() or sha256(path) != digest:
                raise RequestError('artifact_checksum', 'An atlas artifact failed verification.')
        self.manifest_hash = expected_manifest_sha256
        self.config = json.loads(Path(config_path).read_text())
        self.properties = {}
        for name, spec in self.manifest['properties'].items():
            self.properties[name] = {'spec': spec, 'point': FoldEnsemble(self.directory, spec['families']),
                                     'scale': [Trees(self.directory / f) for f in spec['scale']['files']]}
        self.folds = json.loads((self.directory / 'folds.json').read_text())
        self.measured = json.loads((self.directory / 'measured_gaps.json').read_text())
        self._load_catalogue()

    # ------------------------------------------------------------- catalogue
    def _load_catalogue(self):
        text = json.loads((self.directory / 'catalogue_text.json').read_text())
        with np.load(self.directory / 'catalogue.npz', allow_pickle=False) as arrays:
            columns = {k: arrays[k] for k in arrays.files}
        self.table = pd.DataFrame({'canonical_id': text['canonical_id'], 'formula': text['formula'],
                                   'chemical_system': text['chemical_system'], **columns})
        self.table['atomic_fractions'] = [self._fractions(c) for c in self.table.canonical_id]
        self.row = {c: i for i, c in enumerate(self.table.canonical_id)}
        self.systems = {k: v.tolist() for k, v in self.table.groupby('chemical_system').indices.items()}
        self.hull, self.stable = Hull.from_compositions(self.table)
        self.stable_position = {c: i for i, c in enumerate(self.stable.canonical_id)}

    @staticmethod
    def _fractions(canonical_id):
        parts = {}
        for piece in canonical_id.split('|'):
            element, value = piece.split(':')
            n, _, d = value.partition('/')
            parts[element] = int(n) / int(d or 1)
        return json.dumps(parts)

    def _known(self, index):
        r = self.table.iloc[index]
        return {'mpid': f'mp-{int(r.mpid)}' if r.mpid >= 0 else None, 'formula': r.formula, 'structures': int(r.structures),
                'formation_energy': rounded(r.e_form), 'energy_above_hull': rounded(r.e_hull), 'pbe_gap': rounded(r.pbe_gap),
                'magnetisation_per_cell': rounded(r.magnetisation), 'bulk_modulus': rounded(r.bulk_modulus, 2),
                'shear_modulus': rounded(r.shear_modulus, 2)}

    # ------------------------------------------------------------- inference
    def _features(self, metadata, formula):
        from anisometric_atlas.features import compute

        rows = pd.DataFrame({'canonical_id': [metadata['canonical_id']], 'formula': [formula],
                             'atomic_fractions': [json.dumps({e: float(v) for e, v in metadata['parts'].items()})]})
        x = compute(rows)
        if x.shape[1] != self.manifest['feature_count'] or np.isinf(x).any():
            raise RequestError('feature_compatibility', 'Installed descriptors differ from the atlas bundle.')
        return x

    def _raw(self, name, x, folds):
        """Estimates in the model's own scale (log10 for moduli), before intervals."""
        item = self.properties[name]
        raw = item['point'](x, folds)
        minimum = item['spec'].get('minimum')
        return raw if minimum is None else np.maximum(raw, minimum)

    def assistance(self, x, canonical_ids, systems, *, band_gap=False):
        """Four calculated properties per composition, as inputs for the models of measured properties.

        Each is the database value where a plausible one is on record, and otherwise an estimate
        from models that never saw its chemical system. Nothing marks which is which: whether a
        compound is on record says more about how the datasets were built than about chemistry.
        For band gaps, a calculated gap is ignored where nearly equally stable forms disagree about it.
        """
        folds = np.asarray([self.folds.get(s, -1) for s in systems])
        columns = []
        for spec in self.manifest['assistance']:
            estimate = self._raw(spec['estimate'], x, folds)
            column = self.manifest['band_gap_lookup'].get(spec['column'], spec['column']) if band_gap else spec['column']
            stored = self.table[column].to_numpy(float)
            values = np.asarray([stored[self.row[c]] if c in self.row else np.nan for c in canonical_ids])
            columns.append(np.where(np.isfinite(values), values, estimate) if self.manifest['use_database_values'] else estimate)
        return np.column_stack(columns)

    def _estimate(self, name, x, assistance, fold, level):
        item = self.properties[name]
        spec = item['spec']
        inputs = np.column_stack([x, assistance]) if spec['assisted'] else x
        point = float(self._raw(name, inputs, [fold])[0])
        scale = max(float(np.mean([m(x)[0] for m in item['scale']])), spec['scale']['floor'])
        half = spec['scale']['quantiles'][str(level)] * scale
        low, high = point - half, point + half
        if spec.get('minimum') is not None:
            low = max(low, spec['minimum'])
        if spec['transform'] == 'log10':
            point, low, high = 10 ** point, 10 ** low, 10 ** high
        return {'value': rounded(point), 'lower': rounded(low), 'upper': rounded(high), 'level': level, 'units': spec['units'],
                'basis': spec['basis'], 'model_version': spec['model_version']}

    def _stability(self, canonical_id, parts, formation, known):
        own = self.stable_position.get(canonical_id)
        competition = self.hull.compete(parts, exclude=own)
        if competition is None or len(parts) < 2:
            return None
        energy = known['formation_energy'] if known else formation['value']
        relative = energy - competition.energy
        curve = self.manifest['stability_curve']
        share = None if known else float(np.interp(relative, curve['relative_energy'], curve['share_within_50_meV']))
        return {'basis': 'calculated' if known else 'estimate', 'energy_against_competitors': rounded(relative),
                'energy_above_hull': known['energy_above_hull'] if known else rounded(max(relative, 0.0)),
                'competing_energy': rounded(competition.energy),
                'database_share_near_stable': rounded(share, 3),
                'competing_phases': [{'formula': self.stable.formula.iloc[i], 'mpid': f'mp-{int(self.stable.mpid.iloc[i])}' if self.stable.mpid.iloc[i] >= 0 else None,
                                      'atomic_share': rounded(x, 4)} for i, x in competition.phases]}

    def _phases(self, elements):
        """Known compounds made only of these elements, most stable first."""
        rows = [i for n in range(1, len(elements) + 1) for subset in combinations(elements, n) for i in self.systems.get('-'.join(subset), [])]
        rows.sort(key=lambda i: (self.table.e_hull.iat[i], self.table.formula.iat[i]))
        out = []
        for i in rows[:MAX_PHASES]:
            parts = json.loads(self.table.atomic_fractions.iat[i])
            out.append({'formula': self.table.formula.iat[i], 'mpid': f'mp-{int(self.table.mpid.iat[i])}' if self.table.mpid.iat[i] >= 0 else None,
                        'fractions': [rounded(parts.get(e, 0.0), 5) for e in elements], 'formation_energy': rounded(self.table.e_form.iat[i], 4),
                        'energy_above_hull': rounded(self.table.e_hull.iat[i], 4)})
        return {'elements': elements, 'compounds': out, 'total': len(rows)}

    def profile(self, formula, level=0.9):
        if level not in (0.8, 0.9, 0.95):
            raise RequestError('unsupported_interval_level', 'Supported nominal interval levels are 0.8, 0.9 and 0.95.')
        metadata = validate_formula(formula, BANDGAP)
        formula = formula.strip()
        parts = {e: float(v) for e, v in metadata['parts'].items()}
        elements = sorted(parts)
        if len(elements) > MAX_ELEMENTS:
            raise RequestError('unsupported_formula_syntax', f'Profiles support at most {MAX_ELEMENTS} elements.')
        unsupported = [e for e in elements if e not in self.manifest['elements']]
        if unsupported:
            raise RequestError('unfeaturisable_formula', f"No calculated reference exists for {', '.join(unsupported)}.")
        identity, system = metadata['canonical_id'], metadata['chemical_system']
        fold = self.folds.get(system, -1)
        x = self._features(metadata, formula)
        index = self.row.get(identity)
        known = self._known(index) if index is not None else None
        assistance = self.assistance(x, [identity], [system])
        estimates = {name: self._estimate(name, x, assistance, fold, level) for name, item in self.properties.items() if item['spec']['public']}
        mechanics = None
        if len(elements) >= 1 and not set(elements) & set(self.manifest['noble_gases']):
            use = known if known and known['bulk_modulus'] else None
            bulk = use['bulk_modulus'] if use else estimates['bulk_modulus']['value']
            shear = use['shear_modulus'] if use else estimates['shear_modulus']['value']
            if shear <= self.manifest['max_shear_to_bulk'] * bulk:
                mechanics = {'basis': 'calculated' if use else 'estimate', 'bulk_modulus': rounded(bulk, 2), 'shear_modulus': rounded(shear, 2),
                             **{k: rounded(v, 4) for k, v in derived(bulk, shear).items()}}
        if mechanics and shear > HARDNESS_LIMIT * bulk:
            mechanics['vickers_hardness'] = None
        warnings = []
        expected = estimates['pbe_gap']['value']
        if known and self.table.suspect_gap.iat[index] and abs(known['pbe_gap'] - expected) > 1:
            warnings.append({'code': 'suspect_record', 'message': f"It leans on a database entry that looks wrong: a calculated gap of {known['pbe_gap']:.2f} eV, where about {expected:.2f} eV would be expected from the elements."})
        if identity in LAYERED and mechanics:
            soft, hard = LAYERED[identity]
            mechanics['vickers_hardness'] = None
            warnings.append({'code': 'layered', 'message': f'These values describe {soft}, the most stable form at ordinary pressure. It is made of sheets that slide apart, so no hardness is given. The same formula can also be {hard}, one of the hardest solids known.'})
        unseen = [e for e in elements if e in self.manifest['rare_elements']]
        if unseen:
            warnings.append({'code': 'rare_elements', 'message': f"{', '.join(unseen)} appears in few calculated materials, so these estimates are less certain."})
        if len(elements) == 1:
            warnings.append({'code': 'element', 'message': 'For a pure element the formation energy is zero by definition. The other values describe its most stable solid.'})
        return {'contract': CONTRACT, 'schema_version': '2.0.0', 'mode': 'live', 'formula': formula, 'canonical_id': identity, 'chemical_system': system,
                'atomic_fractions': parts, 'interval_level': level,
                'familiarity': {'exact_composition': known is not None, 'chemical_system': fold >= 0,
                                'withheld': 'The models used here were trained without this chemical system.' if fold >= 0 else 'This chemical system is not in the calculated data.'},
                'known': known, 'measured_gap': self.measured.get(identity), 'estimates': estimates,
                'stability': self._stability(identity, parts, estimates['formation_energy'], known), 'mechanics': mechanics,
                'phases': self._phases(elements), 'warnings': warnings,
                'provenance': {'atlas_manifest_sha256': self.manifest_hash, 'snapshot': self.manifest['snapshot'], 'attribution': self.manifest['attribution']}}

    def map(self):
        """Columns for the browser's property map. Integers keep the transfer small."""
        t = self.table

        def scaled(column, factor):
            return [None if not np.isfinite(v) else int(round(v * factor)) for v in t[column]]

        columns = {'formula': t.formula.tolist(), 'mpid': [int(v) for v in t.mpid], 'known_modulus': [int(v) for v in np.isfinite(t.bulk_modulus)],
                   'structures': [int(v) for v in t.structures]}
        for name, spec in self.manifest['map_columns'].items():
            columns[name] = scaled(spec['column'], spec['factor'])
        # A measurement always outranks an estimate, so searches find silicon at its real gap.
        columns['known_gap'] = [0] * len(t)
        for identity, record in self.measured.items():
            index = self.row.get(identity)
            if index is not None and record['typical']:
                columns['gap'][index] = int(round(record['value'] * self.manifest['map_columns']['gap']['factor']))
                columns['known_gap'][index] = 1
        return {'contract': MAP_CONTRACT, 'schema_version': '2.0.0', 'mode': 'live', 'rows': len(t),
                'columns': columns, 'scales': {k: {f: v[f] for f in ('factor', 'units', 'basis')} for k, v in self.manifest['map_columns'].items()},
                'provenance': {'atlas_manifest_sha256': self.manifest_hash, 'snapshot': self.manifest['snapshot'], 'attribution': self.manifest['attribution']}}

    def registry(self):
        return {'contract': 'anisometric-atlas-registry-1', 'schema_version': '2.0.0', 'manifest_sha256': self.manifest_hash,
                'properties': self.config['properties'], 'compositions': len(self.table), 'chemical_systems': len(self.systems)}
