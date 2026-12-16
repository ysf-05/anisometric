"""TEST ONLY: deterministic COD metadata/original permitted CIF responses; no network.

Not imported by production. Scientific predictions in browser tests remain genuine.
"""

import argparse
import json
import os
import signal
import tempfile
from pathlib import Path

from bandgap_engine.schemas import BANDGAP
from local_crystallography import server as fixture_server
from local_crystallography.cache import Cache
from local_crystallography.contracts import encoded
from local_crystallography.identity import cod_formula
from local_crystallography.service import Structures

ROOT = Path(__file__).resolve().parents[1]


class FixtureProvider:
    name = 'granada'
    base = 'https://qiserver.ugr.es/cod'

    def __init__(self):
        self.records = json.loads((ROOT / 'apps/anisometric/src/viewer/structures.json').read_text())

    def search(self, formula):
        identity = cod_formula(formula, BANDGAP)['canonical_id']
        matches = [{'file': row['id'], 'formula': row['state']['formulaLabel'], 'mineral': row['phase'], 'sg': row['spaceGroup'], 'title': row['reference'], 'flags': 'has coordinates'} for row in self.records if cod_formula(row['state']['formulaLabel'], BANDGAP)['canonical_id'] == identity]
        return matches, encoded(matches)

    def cif(self, identifier):
        assert identifier in {row['id'] for row in self.records}
        return (ROOT / 'apps/anisometric/public/structures/cod' / (identifier + '.cif')).read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    with tempfile.TemporaryDirectory(prefix='anisometric-structural-fixture-') as tmp:
        # Only the isolated, network-free test server accepts the release preview.
        preview = os.environ.get('ANISOMETRIC_BASE_URL')
        if preview in {'http://127.0.0.1:4195', 'http://127.0.0.1:5273'}:
            fixture_server.ORIGINS = fixture_server.ORIGINS | {preview}
        server = fixture_server.StructureServer(args.port, Structures(Cache(Path(tmp) / 'cache'), FixtureProvider()))
        print(json.dumps({'fixture_port': server.server_port, 'network': False}), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == '__main__':
    main()
