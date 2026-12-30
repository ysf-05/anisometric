"""Measured gaps of well-known materials that the training set left out. See Amendment 5 of the protocol.

    python -m anisometric_atlas.measured fetch
    python -m anisometric_atlas.measured choose
    python -m anisometric_atlas.measured check
"""

from __future__ import annotations

import hashlib
import io
import json
import pickle
import sys
from urllib.request import urlopen

import numpy as np
import pandas as pd

from bandgap_atlas import v2_stage_a as sa
from bandgap_atlas import v2_stage_b as sb
from bandgap_atlas.v2_protocol import balanced_group_folds

from . import features
from .data import LOCAL, NOBLE, RAW, ROOT, identify, read_source
from .transfer import AUXILIARY, _fit_member, auxiliary, database_values

TABLE = RAW / "revised_bandgap_benchmark.csv"
SOURCE = "https://raw.githubusercontent.com/MaxGrossmann/mbpt_benchmark/main/csvs/revised_bandgap_benchmark.csv"
CHECKSUM = "55633a800145d2234c945ff515886b02154d2dda540eaa0eec0189e8b4bed502"
NEAR = 0.05  # eV per atom: forms this close to the most stable one count as the same material
SPAN = 1.0  # eV: near-degenerate forms whose calculated gaps differ by more than this cannot vouch for one value
ARMS = ("current", "new_measurements", "polymorph_rule", "estimates_only", "blend")


def verified(blob: bytes) -> bytes:
    if hashlib.sha256(blob).hexdigest() != CHECKSUM:
        raise ValueError("The measured band-gap table is not the version this study used")
    return blob


def fetch() -> None:
    with urlopen(SOURCE, timeout=60) as response:
        TABLE.write_bytes(verified(response.read()))


def measurements() -> pd.DataFrame:
    """Großmann, Thieme and Grunert (2025), after Borlido et al. (2019): one measured gap per structure, each with its source."""
    table = pd.read_csv(io.BytesIO(verified(TABLE.read_bytes())))
    table = pd.DataFrame({"formula": table.Composition, "mpid": table["MP-ID"], "gap_eV": table.Experimental,
                          "doi": table.DOI.str.strip().str.replace("https://doi.org/", "", regex=False)})
    return pd.concat([table, identify(table.formula)], axis=1)


def structures() -> pd.DataFrame:
    raw = read_source("mp_nostruct.json.gz")
    raw = raw[raw.formula.notna()].reset_index(drop=True)
    raw = pd.concat([raw, identify(raw.formula)], axis=1)
    raw = raw[raw.canonical_id.notna()]
    return raw.assign(above=raw.e_hull - raw.groupby("canonical_id").e_hull.transform("min"))


def reference(raw: pd.DataFrame | None = None) -> pd.DataFrame:
    """One measured value per composition, with ``usable`` false where a formula cannot say which form is meant."""
    raw = structures() if raw is None else raw
    table = measurements()
    table["above"] = table.mpid.map(raw.drop_duplicates("mpid").set_index("mpid").above)
    table["structures"] = table.groupby("canonical_id").formula.transform("size")
    # An entry newer than the snapshot has no energy there: it is used only if it is the sole structure listed.
    table = table.sort_values(["canonical_id", "above", "mpid"], na_position="last").drop_duplicates("canonical_id")
    noble = table.chemical_system.str.split("-").map(lambda s: bool(set(s) & NOBLE))
    near = table.above.le(NEAR) | (table.above.isna() & table.structures.eq(1))
    return table.assign(usable=near & ~noble).reset_index(drop=True)


def catalogue() -> dict[str, dict]:
    """What the website shows: every listed form of each composition, the one closest to the hull first."""
    raw = structures()
    chosen = reference(raw).set_index("canonical_id")
    table = measurements()
    table["above"] = table.mpid.map(raw.drop_duplicates("mpid").set_index("mpid").above)
    out = {}
    for identity, rows in table.sort_values(["canonical_id", "above", "mpid"], na_position="last").groupby("canonical_id"):
        forms = [{"value": float(r.gap_eV), "doi": r.doi, "mpid": r.mpid,
                  "above_most_stable": None if np.isnan(r.above) else round(float(r.above), 4)} for r in rows.itertuples()]
        # ``typical`` is false where the measured form is not the one the formula would usually mean, such as diamond for C.
        out[identity] = forms[0] | {"typical": bool(chosen.usable[identity]), "forms": forms}
    return out


def ambiguous(raw: pd.DataFrame) -> set[str]:
    """Compositions whose near-degenerate structures have very different calculated gaps."""
    near = raw[(raw.above <= NEAR) & raw["gap pbe"].notna()].groupby("canonical_id")["gap pbe"]
    return set((near.max() - near.min()).pipe(lambda s: s[s > SPAN]).index)


def dataset() -> dict:
    """Original records first, then the new compositions, with every input the arms need."""
    base = sb.load_full(ROOT)
    d2 = pickle.loads((sb.LOCAL / "d2_full.pkl").read_bytes())["d2"]
    raw = structures()
    ref = reference(raw)
    ref = ref[ref.usable]
    old = base.rows[["canonical_id", "chemical_system", "gap_eV"]].assign(new=False)
    new = ref[~ref.canonical_id.isin(old.canonical_id)].reset_index(drop=True)
    x_new = features.compute(new)
    width = base.X["D0"].shape[1] + d2.shape[1]
    x = np.vstack([np.column_stack([base.X["D0"], d2]), x_new[:, :width]])
    wide = np.vstack([np.column_stack([base.X["D0"], d2, base.X["FR"]]), x_new])
    rows = pd.concat([old, new[["canonical_id", "chemical_system", "gap_eV"]].assign(new=True)], ignore_index=True)
    corrected = rows.canonical_id.map(ref.set_index("canonical_id").gap_eV).fillna(rows.gap_eV).to_numpy(float)
    aux = auxiliary(rows, wide)
    values = database_values(plausible_only=False)
    known = values.reindex(rows.canonical_id).to_numpy(float)
    looked_up = np.where(np.isfinite(known), known, aux)
    ruled = looked_up.copy()
    gap = AUXILIARY.index("pbe_gap")
    dropped = rows.canonical_id.isin(ambiguous(raw)).to_numpy()
    ruled[dropped, gap] = aux[dropped, gap]
    return {"rows": rows, "x": x, "y": rows.gap_eV.to_numpy(float), "corrected": corrected, "aux": aux, "looked_up": looked_up,
            "ruled": ruled, "dropped": dropped, "reference": ref}


def served_specs() -> list[dict]:
    receipt = json.loads((ROOT / "results/serving/receipt_build.json").read_text())["band_gap"]["members"]
    models = json.loads((ROOT / "results/serving/local/v2_bundle/manifest.json").read_text())["properties"]["band_gap"]["models"]
    return [{"params": m["selected_params"], "columns": np.asarray(models[name]["columns"])} for name, m in receipt.items()]


def predict(specs: list[dict], x, y, extra, train, wanted) -> np.ndarray:
    out = []
    for spec in specs:
        learner, matrix = _fit_member(spec, x, y, extra, train)
        out.append(sa.clip(learner.predict(matrix[wanted])))
    return np.mean(out, axis=0)


def choose() -> pd.DataFrame:
    """Step 1: every arm on the new compositions, their chemical systems held out."""
    d = dataset()
    rows, new = d["rows"], d["rows"].new.to_numpy()
    mapping = balanced_group_folds(rows.chemical_system[new], 5, 20261230)
    fold = rows.chemical_system.map(mapping).fillna(-1).to_numpy()
    specs, out = served_specs(), []
    for k in range(5):
        test, rest = np.flatnonzero(new & (fold == k)), fold != k
        old, everything = np.flatnonzero(rest & ~new), np.flatnonzero(rest)
        frame = rows.iloc[test][["canonical_id", "chemical_system"]].assign(fold=k, y=d["y"][test], pbe=d["looked_up"][test, 0], dropped=d["dropped"][test])
        frame["current"] = predict(specs, d["x"], d["y"], d["looked_up"], old, test)
        frame["new_measurements"] = predict(specs, d["x"], d["corrected"], d["looked_up"], everything, test)
        frame["polymorph_rule"] = predict(specs, d["x"], d["corrected"], d["ruled"], everything, test)
        frame["estimates_only"] = predict(specs, d["x"], d["corrected"], d["aux"], everything, test)
        frame["blend"] = (frame.polymorph_rule + frame.estimates_only) / 2
        out.append(frame)
        print(k, len(test), {a: round((frame[a] - frame.y).abs().mean(), 3) for a in ARMS}, flush=True)
    return pd.concat(out, ignore_index=True)


def check(arm: str) -> pd.DataFrame:
    """Step 2: the chosen arm on the 15 original splits, with every part's predictions kept."""
    d = dataset()
    rows, new = d["rows"], d["rows"].new.to_numpy()
    old_rows = sb.load_full(ROOT).rows
    manifest = pd.read_csv(ROOT / "results/study/local/v2_partitions.csv")
    inputs = {"new_measurements": ("looked_up",), "polymorph_rule": ("ruled",), "estimates_only": ("aux",), "blend": ("ruled", "aux")}[arm]
    out = []
    for repeat, number in [(r, f) for r in range(3) for f in range(5)]:
        stored = pickle.loads((sb.LOCAL / f"units/B_r{repeat}_f{number}/e1a.pkl").read_bytes())["payload"]["E1a_mean"]
        roles = sb.unit_roles(manifest, old_rows, "B_evaluation", repeat, number)
        held = set(rows.chemical_system.iloc[np.r_[roles["outer_test"], roles["calibration"], roles["selection"]]])
        train = np.r_[roles["fit"], np.flatnonzero(new & ~rows.chemical_system.isin(held).to_numpy())]
        wanted = np.r_[roles["selection"], roles["calibration"], roles["outer_test"]]
        point = np.mean([predict(stored["spec"]["members"], d["x"], d["corrected"], d[name], train, wanted) for name in inputs], axis=0)
        part = np.repeat(["selection", "calibration", "outer_test"], [len(roles[k]) for k in ("selection", "calibration", "outer_test")])
        out.append(rows.iloc[wanted][["canonical_id", "chemical_system"]].assign(repeat=repeat, fold=number, role=part, y=d["y"][wanted],
                                                                                 corrected=d["corrected"][wanted], point=point))
        test = out[-1][out[-1].role == "outer_test"]
        print(repeat, number, len(train), round(sa.cb_mae(test.y, test.point, test.canonical_id), 4), flush=True)
    return pd.concat(out, ignore_index=True)


# ------------------------------------------------------------------ intervals
EDGES = {"two groups": (0.1,), "three groups": (0.1, 3.0)}
CANDIDATES = [(groups, signed) for groups in EDGES for signed in (False, True)]


def margins(ids, y, point, edges, signed: bool, level: float) -> list[tuple[float, float]]:
    """How far to reach below and above the estimate in each group of predicted gaps."""
    group, out = np.digitize(point, edges), []
    for g in range(len(edges) + 1):
        m = group == g
        if signed:
            tail = (1 + level) / 2
            out.append(tuple(max(0.0, float(sa.conformal_quantile(sa.composition_max(ids[m], sign * (point[m] - y[m])).to_numpy(), tail))) for sign in (1, -1)))
        else:
            q = float(sa.conformal_quantile(sa.composition_max(ids[m], np.abs(y[m] - point[m])).to_numpy(), level))
            out.append((q, q))
    return out


def bounds(point, table, edges) -> tuple[np.ndarray, np.ndarray]:
    reach = np.asarray(table)[np.digitize(point, edges)]
    return np.maximum(point - reach[:, 0], 0.0), point + reach[:, 1]


def coverage(frame: pd.DataFrame, label: str = "corrected") -> dict:
    inside = frame[label].between(frame.lo, frame.hi)
    return {"overall": float(inside.mean()), "above_3_eV": float(inside[frame[label] > 3].mean()), "width": float((frame.hi - frame.lo).mean()),
            "width_above_3_eV": float((frame.hi - frame.lo)[frame[label] > 3].mean())}


def with_intervals(predictions: pd.DataFrame, role: str, groups: str, signed: bool, level: float = 0.9) -> pd.DataFrame:
    out = []
    for _, unit in predictions.groupby(["repeat", "fold"]):
        c, t = unit[unit.role == "calibration"], unit[unit.role == role]
        table = margins(c.canonical_id.to_numpy(), c.corrected.to_numpy(), c.point.to_numpy(), EDGES[groups], signed, level)
        lo, hi = bounds(t.point.to_numpy(), table, EDGES[groups])
        out.append(t.assign(lo=lo, hi=hi))
    return pd.concat(out)


def choose_interval(predictions: pd.DataFrame) -> tuple[dict, tuple[str, bool]]:
    """Amendment 5's rule with Amendment 6's tie rule, on the selection part only."""
    seen = {c: coverage(with_intervals(predictions, "selection", *c)) for c in CANDIDATES}
    good = [c for c, v in seen.items() if v["overall"] >= 0.88 and v["above_3_eV"] >= 0.85]
    top = max(v["above_3_eV"] for v in seen.values())
    tied = good or [c for c, v in seen.items() if v["above_3_eV"] >= top - 0.01]
    best = min(tied, key=lambda c: seen[c]["width"])
    return {f"{g}, {'separate' if s else 'symmetric'}": v for (g, s), v in seen.items()}, best


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    if sys.argv[1] == "choose":
        choose().to_pickle(LOCAL / "measured_choose.pkl")
    if sys.argv[1] == "check":
        check(sys.argv[2]).to_pickle(LOCAL / "measured_check.pkl")
