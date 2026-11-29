"""Immutable UCI provenance, exact decimal identities, source lineage and label-free roles."""

import hashlib
import json
import re
import time
from collections import defaultdict
from fractions import Fraction
from urllib.request import urlopen

import numpy as np
import pandas as pd
from pymatgen.core import Composition, Element

from bandgap_atlas.chemistry import canonicalise
from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.features import featurize_formulas

OUT = 'results/superconductivity'
RAW = 'data/raw/superconductivity'
TOKEN = re.compile(r'[A-Z][a-z]?|\d+(?:\.\d*)?|\.\d+|[()\[\]]')


def exact_parts(formula):
    """Parse supported element/group coefficients as exact decimal rational numbers."""
    if not isinstance(formula, str) or not formula.strip() or len(formula) > 2000:
        raise ValueError('Expected a finite length chemical formula')
    formula = formula.strip()
    tokens = TOKEN.findall(formula)
    if ''.join(tokens) != formula:
        raise ValueError('Unsupported formula syntax; do not guess missing stoichiometry')
    position = 0

    def group(closing=None):
        nonlocal position
        values = defaultdict(Fraction)
        while position < len(tokens):
            token = tokens[position]
            position += 1
            if token in [')', ']']:
                if token != closing:
                    raise ValueError('Mismatched brackets')
                return values
            if token in ['(', '[']:
                inner = group(')' if token == '(' else ']')
            elif token[0].isupper():
                Element(token)
                inner = {token: Fraction(1)}
            else:
                raise ValueError('Coefficient without an element/group')
            amount = Fraction(1)
            if position < len(tokens) and (tokens[position][0].isdigit() or tokens[position][0] == '.'):
                amount = Fraction(tokens[position])
                position += 1
            if amount <= 0 or not inner:
                raise ValueError('Nonpositive coefficient or empty group')
            for element, quantity in inner.items():
                values[element] += quantity * amount
        if closing is not None:
            raise ValueError('Unclosed group')
        return values

    parts = group()
    if not parts:
        raise ValueError('Empty composition')
    total = sum(parts.values())
    result = {e: v / total for e, v in sorted(parts.items())}
    parsed = Composition(formula, strict=True)
    if set(parsed.get_el_amt_dict()) != set(result) or any(abs(parsed.get_atomic_fraction(e) - float(v)) > 1e-10 for e, v in result.items()):
        raise ValueError('Independent parser disagreement')
    return result


def identity(formula):
    parts = exact_parts(formula)
    elements = set(parts)
    family = 'Cu_and_O' if {'Cu', 'O'} <= elements else 'Fe_and_pnictogen_or_chalcogen' if 'Fe' in elements and elements & {'As', 'P', 'Se', 'S', 'Te'} else 'other'
    return {'canonical_id': '|'.join(f'{e}:{v}' for e, v in parts.items()),
            'chemical_system': '-'.join(parts), 'elements': json.dumps(sorted(parts)),
            'atomic_fractions': json.dumps({e: float(v) for e, v in parts.items()}, sort_keys=True),
            'n_elements': len(parts), 'family': family, 'original_formula': formula,
            'reduced_formula': Composition(formula).reduced_formula, 'families': family}


def retrieve(root, config):
    directory = root / RAW
    directory.mkdir(parents=True, exist_ok=True)
    archive = directory / 'superconductivity.zip'
    if not archive.exists():
        archive.write_bytes(urlopen(config['download_url'], timeout=90).read())
    import zipfile
    with zipfile.ZipFile(archive) as source:
        if set(source.namelist()) != {'unique_m.csv', 'train.csv'}:
            raise ValueError('Official archive schema changed')
        for name in source.namelist():
            target = directory / name
            if not target.exists():
                target.write_bytes(source.read(name))
    for name, digest in config['raw_sha256'].items():
        if sha256(directory / name) != digest:
            raise ValueError(f'UCI source checksum changed: {name}')
    return directory


def assign_roles(units, config):
    """One deterministic size-balanced allocation. No target input is accepted."""
    if {'Tc_K', 'median_Tc_K', 'target', 'gap_eV'} & set(units):
        raise ValueError('Role assignment received outcome columns')
    counts = units.groupby('chemical_system').size().sort_index()
    rng = np.random.default_rng(config['seed'])
    ranked = pd.DataFrame({'size': counts, 'tie': rng.permutation(len(counts))}).sort_values(['size', 'tie'], ascending=[False, True])
    roles = ['train', 'development', 'test']
    desired = np.array([config['split_fractions'][r] * len(units) for r in roles])
    current = np.zeros(3)
    assignments = {}
    for system, row in ranked.iterrows():
        index = int(np.argmin(current / desired))
        assignments[system] = roles[index]
        current[index] += row['size']
    result = units[['unit_id', 'canonical_id', 'chemical_system']].copy()
    result['role'] = result.chemical_system.map(assignments)
    if result.canonical_id.duplicated().any() or result.groupby('chemical_system').role.nunique().max() != 1:
        raise ValueError('Canonical/system role leakage')
    return result


def audit(root, config):
    started = time.perf_counter()
    out = root / OUT
    local = out / 'local'
    if (out / 'design_freeze.json').exists():
        raise ValueError('Preserve frozen audit/roles/features; use isolated reconstruction')
    local.mkdir(parents=True, exist_ok=True)
    directory = retrieve(root, config)
    raw = pd.read_csv(directory / 'unique_m.csv')
    features_source = pd.read_csv(directory / 'train.csv')
    expected = [Element.from_Z(z).symbol for z in range(1, 87)] + ['critical_temp', 'material']
    if raw.columns.tolist() != expected or len(raw) != 21263 or features_source.shape != (len(raw), 82):
        raise ValueError('UCI schema or source count changed')
    if not np.array_equal(raw.critical_temp, features_source.critical_temp, equal_nan=True):
        raise ValueError('Targets not aligned between official source files')
    records, mismatch, invalid, old_ids = [], [], [], []
    for position, row in raw.iterrows():
        record = {'sample_id': f'uci-sc-{position:05d}', 'source_position': position,
                  'source_index': str(position), 'original_formula': row.material,
                  'Tc_K': row.critical_temp, 'target_valid': bool(np.isfinite(row.critical_temp) and row.critical_temp >= 0)}
        try:
            record.update(identity(row.material))
            record['formula_valid'] = True
            a = raw.iloc[position, :86].to_numpy(float)
            if not np.isfinite(a).all() or (a < 0).any() or a.sum() <= 0:
                raise ValueError('Invalid elemental amount columns')
            fractions = json.loads(record['atomic_fractions'])
            difference = max(abs(a[j] / a.sum() - fractions.get(e, 0)) for j, e in enumerate(expected[:86]))
            if difference > 1e-10:
                mismatch.append(position)
            old_ids.append((record['canonical_id'], canonicalise(row.material)['canonical_id']))
        except (ValueError, TypeError, KeyError) as error:
            record['formula_valid'], record['formula_error'] = False, str(error)
            invalid.append(position)
        records.append(record)
    rows = pd.DataFrame(records)
    rows.to_csv(local / 'source_audit.csv', index=False)
    valid = rows[rows.formula_valid & rows.target_valid].copy()
    units = valid.sort_values('source_position').drop_duplicates('canonical_id').drop(columns=['Tc_K', 'target_valid', 'formula_valid', 'formula_error'], errors='ignore').sort_values('canonical_id').reset_index(drop=True)
    units['unit_id'] = units.canonical_id.map(lambda x: 'uci-sc-c-' + hashlib.sha256(x.encode()).hexdigest()[:24])
    grouped = valid.groupby('canonical_id').Tc_K
    spread = grouped.agg(measurement_count='size', distinct_values='nunique', median_Tc_K='median', minimum_Tc_K='min', maximum_Tc_K='max', std_Tc_K='std')
    spread['range_K'] = spread.maximum_Tc_K - spread.minimum_Tc_K
    units['measurement_count'] = units.canonical_id.map(spread.measurement_count)
    units.to_csv(local / 'identities.csv', index=False)
    spread.to_csv(local / 'composition_outcomes.csv', index_label='canonical_id')
    roles = assign_roles(units, config)
    roles.to_csv(local / 'roles.csv', index=False)
    valid[['sample_id', 'source_position', 'canonical_id']].merge(roles[['canonical_id', 'role']], on='canonical_id', validate='many_to_one').to_csv(local / 'measurement_lineage.csv', index=False)
    matrices, definitions = featurize_formulas(units.original_formula.tolist())
    cache = local / 'features'
    cache.mkdir()
    for name in ['fractions', 'magpie_safe']:
        if np.isinf(matrices[name]).any():
            raise ValueError('Nonfinite infinite descriptors')
        np.save(cache / (name + '.npy'), matrices[name], allow_pickle=False)
    write_json(out / 'feature_manifest.json', {'definitions': definitions, 'ordering_canonical_sha256': sha256(local / 'identities.csv'),
        'cache_sha256': {p.name: sha256(p) for p in cache.iterdir()}, 'generator_sha256': sha256(root / 'src/bandgap_atlas/features.py'),
        'dimensions': {'fractions': 118, 'magpie_safe': 126}, 'targets_used': False})
    role_summary = roles.merge(units[['canonical_id', 'measurement_count']], on='canonical_id').groupby('role').agg(compositions=('canonical_id', 'size'), systems=('chemical_system', 'nunique'), records=('measurement_count', 'sum')).reset_index()
    role_summary['composition_fraction'] = role_summary.compositions / len(units)
    role_summary.to_csv(out / 'partition_counts.csv', index=False)
    system_counts = units.groupby('chemical_system').size()
    system_counts.value_counts().sort_index().rename_axis('compositions_per_system').to_csv(out / 'system_size_distribution.csv', header=['systems'])
    spread.measurement_count.value_counts().sort_index().rename_axis('measurement_count').to_csv(out / 'measurement_multiplicity.csv', header=['compositions'])
    repeated = spread[spread.measurement_count > 1]
    target_summary = valid.Tc_K.quantile([0, .01, .1, .25, .5, .75, .9, .99, 1]).to_dict()
    alias = pd.DataFrame(old_ids, columns=['exact', 'old']).groupby('old').exact.nunique()
    summary = {'records': len(raw), 'valid_records': len(valid), 'invalid_formulas': len(invalid), 'invalid_targets': int((~rows.target_valid).sum()),
        'compositions': len(units), 'chemical_systems': int(units.chemical_system.nunique()), 'elements': len({e for value in units.elements for e in json.loads(value)}),
        'zero_targets': int((raw.critical_temp == 0).sum()), 'negative_targets': int((raw.critical_temp < 0).sum()), 'nonfinite_targets': int((~np.isfinite(raw.critical_temp)).sum()),
        'positive_targets': int((raw.critical_temp > 0).sum()), 'exact_duplicate_excess_rows': int(raw.duplicated().sum()),
        'repeated_compositions': len(repeated), 'conflicting_compositions': int((spread.distinct_values > 1).sum()),
        'measurement_range_quantiles_K_repeated': repeated.range_K.quantile([0, .25, .5, .75, .9, .99, 1]).to_dict(),
        'measurement_count_maximum': int(spread.measurement_count.max()), 'target_quantiles_K': target_summary,
        'median_label_quantiles_K': spread.median_Tc_K.quantile([0, .1, .25, .5, .75, .9, 1]).to_dict(),
        'formula_amount_mismatches': len(mismatch), 'precomputed_target_alignment_exact': True,
        'old_approximate_id_groups_containing_distinct_exact_ids': int((alias > 1).sum()),
        'largest_systems_unique_compositions': system_counts.nlargest(10).to_dict(), 'largest_system_fraction': float(system_counts.max() / len(units)),
        'family_compositions': units.family.value_counts().to_dict(), 'source_schema': list(raw.columns),
        'experimental_metadata': 'formula, elemental amounts and reported Tc only; original SuperCon references/pressure/phase absent',
        'runtime_seconds': time.perf_counter() - started}
    gate = config['feasibility_gate']
    test = role_summary.set_index('role').loc['test']
    checks = {'valid_compositions': len(units) >= gate['minimum_compositions'], 'systems': len(system_counts) >= gate['minimum_systems'],
        'test_compositions': test.compositions >= gate['minimum_test_compositions'], 'test_systems': test.systems >= gate['minimum_test_systems'],
        'low_zero_mass': summary['zero_targets'] / len(raw) <= gate['maximum_zero_fraction'],
        'parse_support': 1 - len(invalid) / len(raw) >= gate['minimum_valid_formula_fraction'],
        'source_consistency': not mismatch, 'licence_and_provenance_verified': True,
        'remaining_support': role_summary.set_index('role').loc['train', 'compositions'] >= 1000 and role_summary.set_index('role').loc['development', 'compositions'] >= 300}
    write_json(out / 'audit.json', summary)
    write_json(out / 'feasibility.json', {'passed': all(checks.values()), 'checks': {k: bool(v) for k, v in checks.items()}, 'thresholds': gate,
        'selection_of_split_or_materials_using_targets': False, 'power_calculation': False, 'data_licence': 'CC BY 4.0 (UCI 464)', 'dataset_doi': config['dataset_doi']})
    return summary


def load_identities(root):
    out = root / OUT
    units = pd.read_csv(out / 'local/identities.csv', keep_default_na=False)
    roles = pd.read_csv(out / 'local/roles.csv')
    manifest = json.loads((out / 'feature_manifest.json').read_text())
    if sha256(out / 'local/identities.csv') != manifest['ordering_canonical_sha256']:
        raise ValueError('Identity/feature ordering changed')
    cache = out / 'local/features'
    for name, digest in manifest['cache_sha256'].items():
        if sha256(cache / name) != digest:
            raise ValueError('Secondary feature cache checksum mismatch')
    return units, {name: np.load(cache / (name + '.npy'), allow_pickle=False) for name in ['fractions', 'magpie_safe']}, roles


def labels(root, allowed_roles=('train', 'development')):
    """Filter target rows before aggregation; never expose unapproved roles downstream."""
    out = root / OUT
    lineage = pd.read_csv(out / 'local/measurement_lineage.csv')
    source = pd.read_csv(root / RAW / 'unique_m.csv', usecols=['critical_temp'])
    selected = lineage[lineage.role.isin(allowed_roles)].copy()
    selected['Tc_K'] = source.critical_temp.to_numpy()[selected.source_position]
    if not np.isfinite(selected.Tc_K).all() or (selected.Tc_K < 0).any():
        raise ValueError('Invalid target in approved measurement population')
    return selected


def select_features(units, features, query):
    index = pd.Index(units.canonical_id).get_indexer(query.canonical_id)
    if (index < 0).any():
        raise ValueError('Unknown canonical identity')
    return {name: values[index] for name, values in features.items()}
