"""Final content/hash/partition/redistribution checks, without model fitting."""

import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from bandgap_atlas.data import environment, load_official, sha256, write_json
from bandgap_atlas.evaluation import validate_predictions, verify_saved_metrics
from bandgap_atlas.features import load_features
from bandgap_atlas.splits import validate_splits

root = Path(__file__).resolve().parents[1]
local = root / "results/baselines/local"
_, provenance = load_official(root)
rows = pd.read_csv(root / "data/processed/audited_compositions.csv")
load_features(root, rows)
roles = pd.read_csv(local / "active_roles.csv")
validate_splits(roles, set(rows.sample_id), require_outer_partition=False)
predictions = pd.read_csv(local / "development_predictions.csv")
validate_predictions(predictions, roles)
verify_saved_metrics(local / "development_predictions.csv", local / "metrics_complete.csv")
for manifest_name in ("audit.json", "reproducibility.json"):
    audit = json.loads((root / "results/manifests" / manifest_name).read_text())
    if manifest_name == "audit.json":
        for name, expected in audit["output_sha256"].items():
            assert sha256(root / name) == expected, name
for name, expected in json.loads((root / "results/baselines/manifest.json").read_text())["output_sha256"].items():
    assert sha256(root / name) == expected, name
freeze = json.loads((root / "results/baselines/freeze.json").read_text())
assert sha256(root / "research/protocol.md") == freeze["protocol_sha256"]
assert sha256(root / "configs/baselines.json") == freeze["config_sha256"]
assert sha256(local / "active_roles.csv") == freeze["active_roles_sha256"]
assert not set(predictions.sample_id) & set(roles.loc[roles.role.isin(["test", "calibration"]), "sample_id"])
reproduction = json.loads((root / "results/baselines/reproducibility.json").read_text())
assert reproduction["verified"]
xml = ET.parse(root / "results/manifests/pytest.xml").getroot()
suites = [xml] if xml.tag == "testsuite" else list(xml)
assert all(int(s.attrib.get("failures", 0)) == int(s.attrib.get("errors", 0)) == 0 for s in suites)
files = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=root, text=True).splitlines()
restricted = re.compile(r"(^|/)(\.venv|\.cache|\.env|credentials|secrets)(/|$)|^data/(raw|processed)/|^results/(features/cache|baselines/(local|smoke)|splits)/|^results/audits/.*\.csv$")
for name in files:
    assert not restricted.search(name), f"Restricted path included: {name}"
    if name.endswith(".csv"):
        columns = set(pd.read_csv(root / name, nrows=0).columns)
        assert not columns & {"sample_id", "canonical_id", "original_formula", "predicted_gap_eV"}, name
    if Path(name).suffix in {".py", ".md", ".json", ".toml", ".lock", ".bib"}:
        value = (root / name).read_text()
        assert not re.search(r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)", value), f"Potential credential: {name}"
target = "results/manifests/milestone2_validation.json"
write_json(root / target, {
    "status": "validated_before_authorised_private_commit_and_push",
    "raw_sha256": provenance["sha256"], "environment": environment(),
    "tests": {k: sum(int(s.attrib.get(k, 0)) for s in suites) for k in ("tests", "failures", "errors", "skipped")},
    "protected_prediction_rows": 0, "development_prediction_rows": len(predictions),
    "metric_consistency": True, "cache_alignment_checks": True,
    "restricted_file_check": "passed", "credential_pattern_check": "passed",
    "source_and_artifact_sha256": {p: sha256(root / p) for p in sorted(set(files)) if p != target},
    "push_authorisation": "User Milestone 2 instruction section 19; existing private ysf-05/BandGapAtlas only",
})
print(f"Validated {len(files)} shareable files; no protected prediction rows or restricted files")
