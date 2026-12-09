"""Display association and local launcher integrity, without new scientific methods."""

import importlib.util
import json
import socket
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def test_five_record_association_matches_frozen_python_identities_and_current_source_bytes():
    verifier = module('verify_milestone8c3_catalogue')
    assert json.loads(verifier.DEST.read_text()) == verifier.association()
    from bandgap_engine.formulas import validate_formula
    from bandgap_engine.schemas import BANDGAP, TC
    for prop in [BANDGAP, TC]:
        for a, b in [('ZnO', 'Zn2O2'), ('GaAs', 'As2Ga2'), ('MgB2', 'Mg2B4'), ('TiO2', 'O4Ti2')]:
            assert validate_formula(a, prop)['canonical_id'] == validate_formula(b, prop)['canonical_id']


def test_launcher_rejects_missing_scientific_runtime_without_creating_artifacts(tmp_path):
    launcher = module('run_anisometric')
    with pytest.raises(ValueError, match='Missing operator scientific Python runtime'):
        launcher.configuration(tmp_path, 8767, 'v1')
    assert list(tmp_path.iterdir()) == []


def test_launcher_version2_uses_committed_trusted_digests_only(monkeypatch):
    launcher = module('run_anisometric')
    digest, reference = launcher.trusted_v2()
    assert digest == json.loads((ROOT / 'results/milestone10c/receipt_build.json').read_text())['bundle_manifest_sha256']
    assert reference == json.loads((ROOT / 'results/milestone10c/application_reference_receipt.json').read_text())['application_reference_sha256']
    monkeypatch.setattr(launcher, 'V2_BUNDLE', ROOT / 'missing-v2-bundle')
    if (ROOT / '.venv-v2/bin/python').is_file():
        with pytest.raises(ValueError, match='no automatic reconstruction'):
            launcher.configuration(ROOT, 8767, 'v2')


def test_launcher_checks_occupied_loopback_port_without_terminating_owner():
    launcher = module('run_anisometric')
    with socket.socket() as owner:
        owner.bind(('127.0.0.1', 0))
        owner.listen()
        number = owner.getsockname()[1]
        with pytest.raises(ValueError, match='No existing process will be terminated'):
            launcher.ensure_free(number)
        assert owner.getsockname()[1] == number
    launcher.ensure_free(number)


def test_launcher_api_port_validation():
    launcher = module('run_anisometric')
    import argparse
    for number in ['0', '65536', '-1']:
        with pytest.raises(argparse.ArgumentTypeError):
            launcher.port(number)
    assert launcher.port('8767') == 8767
