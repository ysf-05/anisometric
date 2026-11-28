import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas.baselines import (
    active_roles,
    make_model,
    nonnegative,
    run_permitted,
    select_model,
    training_development,
)
from bandgap_atlas.data import audit_rows
from bandgap_atlas.splits import make_splits, validate_splits


@pytest.fixture
def config():
    return json.loads(Path("configs/baselines.json").read_text())


@pytest.fixture
def allocated(config):
    rows = audit_rows(pd.DataFrame({"composition": [f"Li{i}F" for i in range(1, 21)] +
                                   [f"Na{i}Cl" for i in range(1, 21)] +
                                   ["GaAs", "InP", "ZnS", "CdSe", "MgO", "CaO", "FeS", "CuO"],
                                   "gap expt": np.arange(48) / 10}))
    audit = json.loads(Path("configs/audit.json").read_text())
    roles = active_roles(rows, make_splits(rows, audit), config)
    return rows, roles


def test_common_lockbox_and_partition_integrity(allocated):
    rows, roles = allocated
    validate_splits(roles, set(rows.sample_id), require_outer_partition=False)
    for role in ("test", "calibration"):
        groups = [set(b.sample_id) for _, b in roles[roles.role == role].groupby("regime")]
        assert groups[0] == groups[1]
    for _, assignment in roles.groupby("regime"):
        train, dev = training_development(rows, assignment)
        assert not set(train.canonical_id) & set(dev.canonical_id)
        assert set(train.sample_id) == set(assignment.loc[assignment.role == "train", "sample_id"])


@pytest.mark.parametrize("name", ["dummy", "ridge", "random_forest", "xgboost", "knn"])
def test_models_fit_missingness_train_only_scaling_and_nonnegative(name, config):
    config["fixed_parameters"]["random_forest"]["n_estimators"] = 3
    config["fixed_parameters"]["xgboost"]["n_estimators"] = 3
    x = np.column_stack([np.arange(20.), np.full(20, np.nan)])
    x[0, 0] = np.nan
    model = make_model(name, config["models"][name][0], config)
    model.fit(x, np.arange(20.) / 10)
    assert model.named_steps["imputer"].statistics_[0] == 10
    assert model.named_steps["imputer"].statistics_[1] == 0
    statistics = model.named_steps["imputer"].statistics_.copy()
    prediction = nonnegative(model.predict([[1e6, 100]]))
    np.testing.assert_array_equal(model.named_steps["imputer"].statistics_, statistics)
    assert np.isfinite(prediction).all() and (prediction >= 0).all()
    if "scaler" in model.named_steps:
        np.testing.assert_allclose(model.named_steps["scaler"].mean_,
                                   model.named_steps["imputer"].transform(x).mean(axis=0))


def test_selection_determinism_and_tie_break(config):
    x = np.arange(40.).reshape(20, 2)
    y = np.arange(20.) / 10
    a, ta = select_model("ridge", x[:15], y[:15], x[15:], y[15:], config)
    b, tb = select_model("ridge", x[:15], y[:15], x[15:], y[15:], config)
    assert a[3] == b[3]
    np.testing.assert_array_equal(a[2], b[2])
    assert [t["development_mae_eV"] for t in ta] == [t["development_mae_eV"] for t in tb]
    config["models"]["ridge"] = [{"alpha": 100}, {"alpha": 1}]
    best, _ = select_model("ridge", x[:15], np.zeros(15), x[15:], np.zeros(5), config)
    assert best[3] == {"alpha": 100}


@pytest.mark.parametrize("role", ["test", "calibration"])
def test_selection_rejects_held_out_labels_and_ignores_mutations(role, allocated, config, tmp_path):
    rows, roles = allocated
    forbidden = set(roles.loc[roles.role.isin(["test", "calibration"]), "sample_id"])
    permitted = rows[~rows.sample_id.isin(forbidden)].copy()
    config["models"] = {"dummy": [{}]}
    config["representations"] = ["fractions"]
    pairs = pd.DataFrame(columns=["id_a", "id_b"])
    with pytest.raises(ValueError, match="Held-out"):
        run_permitted(rows, {"fractions": np.ones((len(rows), 2))}, roles, pairs, set(), config, tmp_path)
    first = run_permitted(permitted, {"fractions": np.ones((len(permitted), 2))},
                          roles, pairs, set(), config, tmp_path)
    before = pd.read_csv(tmp_path / "development_predictions.csv")
    altered = rows.copy()
    altered.loc[altered.sample_id.isin(roles.loc[roles.role == role, "sample_id"]), "gap_eV"] = 99999
    permitted_again = altered[~altered.sample_id.isin(forbidden)].copy()
    second = run_permitted(permitted_again, {"fractions": np.ones((len(permitted), 2))},
                           roles, pairs, set(), config, tmp_path)
    pd.testing.assert_frame_equal(before, pd.read_csv(tmp_path / "development_predictions.csv"))
    pd.testing.assert_frame_equal(first["metrics"], second["metrics"])


def test_nonnegative_rejects_nonfinite():
    np.testing.assert_array_equal(nonnegative([-2, 0, 3]), [0, 0, 3])
    with pytest.raises(ValueError, match="Nonfinite"):
        nonnegative([np.nan])


def test_conflict_sensitivity_refits_without_conflicting_training_labels(allocated, config, tmp_path):
    rows, roles = allocated
    forbidden = set(roles.loc[roles.role.isin(["test", "calibration"]), "sample_id"])
    permitted = rows[~rows.sample_id.isin(forbidden)].copy()
    train, _ = training_development(permitted, roles[roles.regime == "chemical_system"])
    conflict = train.iloc[0].canonical_id
    config["models"], config["representations"] = {"dummy": [{}]}, ["fractions"]
    output = run_permitted(permitted, {"fractions": np.ones((len(permitted), 2))}, roles,
                           pd.DataFrame(columns=["id_a", "id_b"]), {conflict}, config, tmp_path)
    fits = pd.DataFrame(output["fitted"])
    fits = fits[fits.regime == "chemical_system"].set_index("sensitivity")
    assert fits.loc["primary", "train_records"] - fits.loc["exclude_conflicts", "train_records"] == 1
    predictions = pd.read_csv(tmp_path / "development_predictions.csv")
    sensitivity = predictions[(predictions.regime == "chemical_system") &
                              (predictions.sensitivity == "exclude_conflicts")]
    expected = train.loc[train.canonical_id != conflict, "gap_eV"].median()
    np.testing.assert_allclose(sensitivity.predicted_gap_eV, expected)
