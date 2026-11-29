"""Frozen training distances, dynamic strict substitutions and display-only projections."""

from collections import defaultdict
from fractions import Fraction

import numpy as np
from pymatgen.core import Element
from scipy.spatial.distance import cdist


def canonical_parts(identity):
    return {entry.split(':')[0]: Fraction(entry.split(':')[1]) for entry in identity.split('|')}


def signatures(parts):
    if len(parts) < 2:
        return
    for symbol, amount in parts.items():
        element = Element(symbol)
        if element.is_lanthanoid or element.is_actinoid:
            continue
        yield (tuple((e, str(v)) for e, v in parts.items() if e != symbol), str(amount), element.group), symbol


class Support:
    def __init__(self, spec, arrays):
        self.spec, self.arrays = spec, arrays
        self.ids = np.asarray([row['canonical_id'] for row in spec['training']])
        self.training_ids = frozenset(self.ids)
        self.systems = frozenset(row['chemical_system'] for row in spec['training'])
        self.elements = frozenset(e for identity in self.ids for e in canonical_parts(identity))
        self.index = defaultdict(list)
        if 'analogue' in spec['capabilities']:
            for j, identity in enumerate(self.ids):
                for signature, symbol in signatures(canonical_parts(identity)):
                    self.index[signature].append((j, symbol))

    def transform(self, x):
        filled = np.where(np.isnan(x), self.arrays['imputer'], x)
        return (filled - self.arrays['centre']) / self.arrays['scale'], filled

    def project(self, x):
        scaled, _ = self.transform(x)
        return (scaled - self.arrays['pca_mean']) @ self.arrays['pca_components'].T

    def diagnose(self, queries, x, fractions, chunk_size=64, graph=False):
        scaled, filled = self.transform(x)
        result = []
        for start in range(0, len(queries), chunk_size):
            stop = min(start + chunk_size, len(queries))
            rms = cdist(scaled[start:stop], self.arrays['scaled_training']) / np.sqrt(x.shape[1])
            fraction = cdist(fractions[start:stop], self.arrays['fractions'], metric='cityblock')
            for offset, query in enumerate(queries[start:stop]):
                i = start + offset
                identity = query['canonical_id']
                known = identity in self.training_ids
                outside = np.flatnonzero((filled[i] < self.arrays['minimum']) | (filled[i] > self.arrays['maximum'])).tolist()
                eligible = {}
                if not known:
                    for signature, query_element in signatures(query['parts']):
                        for j, training_element in self.index.get(signature, []):
                            if query_element != training_element:
                                eligible[j] = (training_element, query_element)
                ordered = sorted(eligible, key=lambda j: (rms[offset, j], fraction[offset, j], self.ids[j]))
                anchors = []
                for j in ordered if graph else ordered[:1]:
                    training_element, query_element = eligible[j]
                    anchors.append({'canonical_id': str(self.ids[j]), 'replaced_element': training_element, 'replacement_element': query_element,
                                    'distance': float(rms[offset, j]), 'fraction_L1': float(fraction[offset, j]), 'training_position': j,
                                    'preserved_shared_fractions': {e: str(v) for e, v in query['parts'].items() if e != query_element},
                                    'selected': j == ordered[0]})
                result.append({'known_training': known, 'previously_evaluated': any(role != 'train' for role in self.spec['cohorts'].get(identity, [])),
                               'cohorts': self.spec['cohorts'].get(identity, []), 'familiar_system': query['chemical_system'] in self.systems,
                               'unseen_elements': sorted(set(query['parts']) - self.elements), 'outside_training_feature_indices': outside,
                               'imputed_feature_indices': np.flatnonzero(np.isnan(x[i])).tolist(), 'fraction_L1': float(fraction[offset].min()),
                               'robust_RMS': float(rms[offset].min()), 'eligible_anchor_count': len(ordered), 'anchors': anchors})
        return result
