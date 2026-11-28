"""Render the Milestone 1 checkpoint from audited outputs and the actual test report."""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

root = Path(__file__).resolve().parents[1]
audit = root / "results/audits"
summary = json.loads((audit / "summary.json").read_text())
pairs = json.loads((audit / "substitution_summary.json").read_text())
manifest = json.loads((root / "results/manifests/audit.json").read_text())
repeat = json.loads((root / "results/manifests/reproducibility.json").read_text())
availability = pd.read_csv(audit / "analogue_availability.csv")
families = pd.read_csv(audit / "families.csv")
elements = pd.read_csv(audit / "elements.csv")
systems = pd.read_csv(audit / "chemical_systems.csv")
holdouts = pd.read_csv(audit / "element_holdout_feasibility.csv")
test = ET.parse(root / "results/manifests/pytest.xml").getroot().find("testsuite")
windows = "\n".join(
    f"| {name} | {v['lower_eV']}–{v['upper_eV']} | {v['records']:,} | {v['fraction_all_valid']:.2%} | {v['fraction_positive']:.2%} |"
    for name, v in summary["windows"].items()
)
support = availability.groupby("regime").agg(
    coverage_min=("coverage", "min"),
    coverage_max=("coverage", "max"),
    training_pairs_min=("training_pairs", "min"),
    training_pairs_max=("training_pairs", "max"),
    endpoints_min=("training_pair_materials", "min"),
    endpoints_max=("training_pair_materials", "max"),
    systems_min=("training_pair_systems", "min"),
    components_min=("training_pair_components", "min"),
)
support_text = "\n".join(
    f"| {regime} | {r.coverage_min:.2%}–{r.coverage_max:.2%} | {int(r.training_pairs_min)}–{int(r.training_pairs_max)} | {int(r.endpoints_min)}–{int(r.endpoints_max)} | {int(r.systems_min)} | {int(r.components_min)} |"
    for regime, r in support.iterrows()
)
environment = manifest["environment"]
text = f"""# Milestone 1 research checkpoint — 28 November 2026

**Foundation and dataset audit complete; modelling has not started.** The complete core investigation is feasible with the scope qualifications below. Stop here for researcher review before Milestone 2. The protocol remains a review draft, and the custom splits are prospective feasibility assignments rather than formal model results.

## 1. Dataset identity and actual statistics

Official Matminer retrieval of `matbench_expt_gap`, Matbench v0.1: **{summary["records"]:,} rows × 2 columns**, independently counted. SHA-256 agrees with the installed official metadata:

`{manifest["raw_sha256"]}`

Source: Zhuo, Mansouri Tehrani & Brgoch (2018), DOI 10.1021/acs.jpclett.8b00124; Matbench: Dunn et al. (2020), DOI 10.1038/s41524-020-00406-3. Raw retrieval date/time, schema and index lineage are retained locally. `research/provenance.md` documents the chain; dataset-specific redistribution conditions remain unresolved.

- Valid rows: {summary["valid_records"]:,}; invalid formulas, missing fields, negative gaps and nonfinite targets: **0 each**.
- Exact duplicate excess rows: {summary["exact_duplicate_excess_rows"]}; equivalent canonical compositions: **{summary["unique_canonical_compositions"]:,}**.
- Reported zero labels: **{summary["zero_gap_records"]:,} ({summary["zero_gap_fraction"]:.2%})**; positive labels: **{summary["positive_gap_records"]:,}**.
- All-label range: {summary["all_gap_eV"]["min"]:.2f}–{summary["all_gap_eV"]["max"]:.2f} eV; mean {summary["all_gap_eV"]["mean"]:.3f} eV; median {summary["all_gap_eV"]["50%"]:.2f} eV.
- Positive-label range: {summary["positive_gap_eV"]["min"]:.2f}–{summary["positive_gap_eV"]["max"]:.2f} eV; mean {summary["positive_gap_eV"]["mean"]:.3f} eV; median {summary["positive_gap_eV"]["50%"]:.2f} eV.

These are downloaded reported labels, not independently verified measurement ground truth.

## 2. Integrity and target review

**Three equivalent-composition conflict groups** survive upstream curation: Cu1.8S/Cu9S5 (2.30/0.00 eV), In1.5Cu0.5Se2.5/In3CuSe5 (1.24/0.60 eV), and Te0.5Se0.5/TeSe (1.00/1.58 eV). All source records remain intact. The schema cannot explain their phases, conditions or possible transcription differences. Canonical grouping keeps each pair in one role.

Six records exceed the >10 eV review trigger and are retained; see the fluoride/oxide list in `provenance.md`. A cited exploratory spot check also flags the AlAs zero label as inconsistent with conventional bulk semiconductor parameters (`target_review.md`). No target was corrected or removed. This finding strengthens the case for cautious benchmark-label language and source-level investigation before external candidate claims.

## 3. Chemical coverage

There are **{summary["unique_elements"]} elements** and **{summary["chemical_systems"]:,} chemical systems**. Arity: {summary["arity_counts"]["2"]:,} binaries, {summary["arity_counts"]["3"]:,} ternaries and {summary["arity_counts"]["4"]:,} quaternaries; no elemental or >4-element rows in this table. **{int((systems.records == 1).sum()):,} systems contain only one record**. Most frequent elements: {", ".join(f"{r.element} ({r.records})" for r in elements.head(6).itertuples())}; these counts overlap.

Family tags are explicit composition proxies: III–V means one group-13 and one group-15 element; II–VI means Zn/Cd/Hg with O/S/Se/Te; MX2 means one Pymatgen transition metal and one S/Se/Te in a 1:2 ratio; oxygen+metal means oxygen with at least one metal, including mixed-anion cases. No confirmed structure or semiconducting character is assigned.

{families[["family", "records", "zero_gap_records", "primary_window_records"]].to_markdown(index=False)}

III–V and II–VI are too sparse for robust family-level comparative claims. Some familiar illustrative materials are absent. All {int(holdouts.eligible_by_size.sum())} size-eligible element holdouts are listed in `element_holdout_feasibility.csv`; no element-holdout models or calibrated intervals have been run.

## 4. Operational semiconductor windows

| Window | Inclusive range (eV) | Records | Fraction of all records | Fraction of positive records |
|---|---|---|---|---|
{windows}

These are nested populations and must not be added together. The primary population supports a retrospective screening experiment. None of these ranges is a universal transistor requirement.

## 5. Matched substitution feasibility

Strict one-element, same-group substitutions with unchanged atomic fractions yield **{pairs["pairs"]:,} unordered pairs**, **{pairs["matched_materials"]:,} distinct compositions**, **{pairs["chemical_systems"]:,} systems** and **{pairs["connected_components"]} graph components** (largest: {pairs["largest_component"]} materials). The components are not proven independent experimental units. F-block substitutions and trivial pure-element matches are excluded.

There are {pairs["positive_positive_pairs"]:,} positive/positive pairs, {pairs["zero_zero_pairs"]} zero/zero pairs and {pairs["mixed_zero_positive_pairs"]} mixed pairs. Median absolute reported gap change is **{pairs["absolute_gap_change_eV"]["50%"]:.2f} eV**, IQR {pairs["absolute_gap_change_eV"]["25%"]:.2f}–{pairs["absolute_gap_change_eV"]["75%"]:.2f} eV, maximum {pairs["absolute_gap_change_eV"]["max"]:.2f} eV. Three pairs touch ambiguous composition nodes; descriptive medians and original delta bounds are saved. Signed differences are oriented by canonical ID, not an assumed physical trend.

| Prospective regime | Test analogue coverage | Training pairs per fold | Distinct training endpoints | Minimum training pair systems | Minimum training graph components |
|---|---|---|---|---|---|
{support_text}

Anchors belong to the training role only; development/calibration/test labels cannot supply anchor information. The available data support a **simple analogue baseline**. Fold support exceeds the proposed count gate for considering delta learning, but that gate was written after this descriptive audit and is not a power analysis. Residual correction and delta learning remain conditional extensions, with substitution imbalance, positive-gap support and training-only OOF design still to review. Availability does not establish predictive improvement.

## 6. Verified literature findings

Thirteen references have publisher-deposited titles, authors, dates and DOIs verified through Crossref and primary pages, with access limitations recorded in `literature_review.md`. Magpie descriptors, nearest-neighbour controls, chemical holdouts, conformal prediction and delta correction all have prior literature.

Chen & Ye (2026), DOI [10.1016/j.commatsci.2026.115027](https://doi.org/10.1016/j.commatsci.2026.115027), already combines chemistry-shift controls, Magpie/XGBoost and uncertainty evaluation on the exact dataset. Borg et al. (2023), DOI [10.1039/D2DD00113F](https://doi.org/10.1039/D2DD00113F), studies discovery performance with it. Frame these parts as replication/extension. The precise analogue comparison is a potential empirical contribution, with novelty still unestablished. Direct full-text access was restricted for some sources; no full-text conclusion is claimed from an abstract.

## 7. Environment and repository status

- CPython **{environment["python"]}**, {environment["platform"]}; `.venv` only. Shell-default Python 3.15 was not used.
- Matminer {environment["packages"]["matminer"]}; Pymatgen {environment["packages"]["pymatgen"]} / core {environment["packages"]["pymatgen-core"]}; NumPy {environment["packages"]["numpy"]}; pandas {environment["packages"]["pandas"]}; scikit-learn {environment["packages"]["scikit-learn"]}.
- Exact transitive versions in `requirements.lock`; setup and editable install tested. Full-dataset Magpie generation is deferred; the installed 132-feature preset passes formula-level compatibility/missingness tests. XGBoost runtime has not yet been tested.
- Local Git repository initialised on `main`, no remote, push or publication. No author name/email is configured; the local milestone commit is pending the requested identity. No invented author identity is used.
- Latest full audit duration: {manifest["duration_seconds"]:.2f} seconds on the warm environment; this is an audit timing, not model training or first-install timing.

## 8. Files created

Implemented `data.py`, `chemistry.py`, `audit.py`, `analogues.py`, `splits.py`, `visualisation.py`, `cli.py`; project-specific `AGENTS.md`; pinned environment files and Makefile; `configs/audit.json`; four test files. Generated raw provenance, audited rows, coverage/family/system tables, conflicts, review flags, pairs/delta bounds, prospective role manifests and analogue availability; aggregate JSON and environment/code/output hashes. Record-level derivatives remain local/ignored by Git.

Research documents: protocol, bibliography/metadata, literature synthesis, provenance/target reviews, decisions, limitations, research log, learning notes and this checkpoint. README and original-code MIT licence created. Two scientific figures exported as 300-dpi PNG and vector PDF/SVG, with captions; layouts inspected visually. No empty future modelling/notebook/app scaffold, final paper or synthetic performance figures were created.

## 9. Executed checks and actual outcomes

- **{test.attrib["tests"]} tests**, {test.attrib["failures"]} failures, {test.attrib["errors"]} errors, {test.attrib["skipped"]} skipped; latest suite duration {float(test.attrib["time"]):.2f} seconds. Local JUnit report saved.
- Tests cover formula equivalence/order/multiples, distinct stoichiometry/system identity, invalid formulas/targets and retained lineage, family rules, duplicate conflicts, inclusive windows, raw-file corruption without overwrite, strict pair eligibility and endpoint restrictions, graph support, four-role separation/group integrity, fixed-seed/label-independent roles and matching, descriptor determinism/missingness, saved summary/configuration/code/output checksums.
- `make setup`, `make reproduce`, `make smoke`, `make figures`, `make lint`, `make test` completed successfully. Setup/download initially encountered sandbox network restrictions; authorised network execution completed them. A setup rerun initially rejected an existing environment; `--allow-existing` made the target idempotent and the corrected command was tested.
- Repeat complete audit: **{repeat["outputs_compared"]} derived outputs byte-identical**, including figures and split tables; changing run timestamps/durations excluded. Saved in `reproducibility.json`. This checks deterministic reproduction on this environment, not independent-machine reproduction.
- No model tuning, predictive evaluation, uncertainty calibration or screening was executed.

## 10. Decisions, limitations and proposed amendments

Decisions: preserve every raw row; group equivalent compositions; retain zeros/outliers; keep strict chemistry eligibility; use separate roles; keep raw/record-level files local; defer unearned novelty claims. Full rationale and alternatives: `DECISIONS.md`.

For review before modelling: (1) retain conflicting labels with composition-balanced evaluation and a prespecified conflict-exclusion sensitivity; (2) keep sparse families descriptive; (3) adopt the four-role allocation and freeze split/configuration hashes after review; (4) frame the contribution around replication plus analogue-focused empirical comparison; (5) describe targets as reported dataset labels, with unresolved chemical plausibility. The draft protocol defines primary MAE, hypotheses H1–H5, windows/budgets, feature/model comparisons, uncertainty/statistical methodology and extension gates.

Blockers/limits: per-record phase/measurement provenance is absent; redistribution conditions unresolved; some full texts unavailable; Git author identity pending. These do not block continued local core research after protocol review. No public release, institutional endorsement, new-material discovery or device suitability is established.

## 11. Recommended next implementation steps

After researcher review, freeze the amended protocol and role manifests. In Milestone 2, generate/cache fraction and Magpie features with a complete feature manifest; audit missingness; implement training-only preprocessing; fit median/Ridge/forest/XGBoost/neighbour baselines under fixed budgets; save row predictions and verify metrics/parity figures. Review the close prior paper's methods/code where access allows. Keep residual/delta extensions and external screening deferred.

**Feasibility assessment:** the complete-dataset generalisation, uncertainty and retrospective screening core is feasible. A strict analogue baseline is supported by measured availability. Semiconductor-family breadth and label fidelity require narrower claims; analogue correction/delta learning remain conditional. The Milestone 1 implementation stops here for review.
"""
(root / "research/MILESTONE_1_CHECKPOINT.md").write_text(text)
print("Wrote research/MILESTONE_1_CHECKPOINT.md from saved audit and test outputs")
