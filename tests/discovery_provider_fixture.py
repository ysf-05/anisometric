"""TEST ONLY documented-element-query double over five retained public CIFs.

No provider network, targets or models; browser scientific predictions remain genuine.
"""

from urllib.parse import parse_qs, urlsplit

import structural_provider_fixture as retained
from bandgap_engine.schemas import BANDGAP
from local_crystallography.contracts import encoded
from local_crystallography.identity import cod_formula

OriginalProvider = retained.FixtureProvider


class FixtureProvider(OriginalProvider):
    def _get(self, suffix, maximum):
        query = parse_qs(urlsplit(suffix).query)
        include = {value[0] for key, value in query.items() if key.startswith('el')}
        exclude = {value[0] for key, value in query.items() if key.startswith('nel')}
        rows = []
        for record in self.records:
            symbols = set(cod_formula(record['state']['formulaLabel'], BANDGAP)['parts'])
            if include <= symbols and not exclude & symbols and int(query['strictmin'][0]) <= len(symbols) <= int(query['strictmax'][0]):
                rows.append({'file': record['id'], 'formula': record['state']['formulaLabel'], 'title': record['reference'], 'mineral': record['phase']})
        raw = str(len(rows)).encode() if query['format'] == ['count'] else encoded(rows)
        assert len(raw) <= maximum
        return raw


if __name__ == '__main__':
    retained.FixtureProvider = FixtureProvider
    retained.main()
