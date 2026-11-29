"""Explicit development-only fixture access; never imported by live prediction or ranking."""

import json
from pathlib import Path

from .artifacts import sha
from .schemas import RequestError


def load_synthetic_fixture(name):
    directory = Path(__file__).resolve().parents[1] / 'fixtures/v1'
    manifest = json.loads((directory / 'manifest.json').read_text())
    if name not in manifest['fixtures']:
        raise RequestError('unknown_fixture', 'The named synthetic development fixture is unavailable.')
    item = manifest['fixtures'][name]
    path = directory / item['file']
    if path.parent != directory or sha(path) != item['sha256']:
        raise RequestError('fixture_integrity', 'Synthetic fixture integrity check failed.')
    return json.loads(path.read_text())
