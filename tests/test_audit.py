import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas.audit import coverage_tables, summarise
from bandgap_atlas.data import audit_rows, load_official, sha256


def test_duplicate_conflict_and_inclusive_windows():
    raw = pd.DataFrame(
        {
            "composition": ["ZnS", "Zn2S2", "GaAs", "Si", "FeO", "bad"],
            "gap expt": [0.8, 2.5, 1.0, 0, np.nan, 1.5],
        }
    )
    config = json.loads(Path("configs/audit.json").read_text())
    rows = audit_rows(raw)
    stats = summarise(raw, rows, config)
    assert stats["records"] == 6
    assert stats["valid_records"] == 4
    assert stats["duplicate_composition_groups"] == 1
    assert stats["conflicting_composition_groups"] == 1
    assert stats["windows"]["primary"]["records"] == 3
    assert stats["zero_gap_records"] == 1
    tables = coverage_tables(rows, config)
    assert tables["elements"].set_index("element").loc["Zn", "records"] == 2


def test_corrupted_raw_rejected_without_overwrite(tmp_path):
    raw = tmp_path / "data/raw/matbench_expt_gap.json.gz"
    raw.parent.mkdir(parents=True)
    raw.write_bytes(b"not official")
    digest = sha256(raw)
    with pytest.raises(ValueError, match="checksum"):
        load_official(tmp_path, download=False)
    assert sha256(raw) == digest


@pytest.mark.skipif(not Path('data/processed/audited_compositions.csv').is_file(), reason='Requires a local research input or original freeze')
def test_official_outputs_if_available():
    root = Path.cwd()
    path = root / "results/audits/summary.json"
    if not path.exists():
        pytest.skip("Run make reproduce to enable the official-data integration check")
    raw, _ = load_official(root, download=False)
    rows = pd.read_csv(root / "results/audits/rows.csv")
    config = json.loads((root / "configs/audit.json").read_text())
    assert summarise(raw, rows, config) == json.loads(path.read_text())
    assert len(rows) == 4604
    assert rows.sample_id.is_unique
    manifest = json.loads((root / "results/manifests/audit.json").read_text())
    assert sha256(root / "configs/audit.json") == manifest["config_sha256"]
    for filename, expected in manifest["code_sha256"].items():
        assert sha256(root / filename) == expected, filename
    for filename, expected in manifest["output_sha256"].items():
        assert sha256(root / filename) == expected, filename
