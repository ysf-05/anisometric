"""Copy the running local service's model registry into the hosted site, keeping the public limits and notice.

    .venv/bin/python scripts/run_anisometric.py --production      # in one terminal
    .venv/bin/python scripts/sync_hosted_registry.py [port]       # in another
"""

import json
import sys
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

TARGET = Path(__file__).resolve().parents[1] / 'apps/anisometric/hosted/registry.json'


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8769
    with build_opener(ProxyHandler({})).open(f'http://127.0.0.1:{port}/v1/properties', timeout=10) as response:
        fresh = json.load(response)
    public = json.loads(TARGET.read_text())
    if [p['property_id'] for p in fresh['properties']] != [p['property_id'] for p in public['properties']]:
        raise SystemExit('The running service offers different properties.')
    fresh['limits']['max_candidates'] = public['limits']['max_candidates']
    for new, old in zip(fresh['properties'], public['properties'], strict=True):
        new['licensing'] = old['licensing']
    TARGET.write_text(json.dumps(fresh, indent=2) + '\n')
    print('Updated', TARGET.name, [p['model_version'] for p in fresh['properties']])


if __name__ == '__main__':
    main()
