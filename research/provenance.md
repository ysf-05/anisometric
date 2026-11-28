# Provenance and integrity audit

Retrieval: 28 November 2026, through Matminer 0.9.3 `load_dataset("matbench_expt_gap", data_home="data/raw")`. Dataset is Matbench v0.1. Official endpoint: [compressed benchmark JSON](https://ml.materialsproject.org/projects/matbench_expt_gap.json.gz). Verified SHA-256:

`783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2`

The hash agrees with the installed Matminer metadata. Actual downloaded shape is 4,604 × 2, with string compositions and float64 eV labels. Row order/index are untouched. Exact retrieval time and metadata are in local `data/raw/provenance.json`; the audit manifest separately records raw/configuration/code/output hashes and runtime environment.

The [official dataset documentation](https://hackingmaterials.lbl.gov/matminer/dataset_summary.html#matbench-expt-gap) attributes the data to Zhuo et al.'s supporting information and describes a conflict-removal rule. It does not provide phase- or measurement-level metadata. Our independent scale-invariant check found:

| Source positions | Equivalent formulas | Reported gaps (eV) | Range (eV) |
|---|---|---|---|
| 1086, 1120 | Cu1.8S1; Cu9S5 | 2.30; 0.00 | 2.30 |
| 1784, 1828 | In1.5Cu0.5Se2.5; In3CuSe5 | 1.24; 0.60 | 0.64 |
| 3855, 3880 | Te0.5Se0.5; TeSe | 1.00; 1.58 | 0.58 |

These are 4,601 unique canonical compositions. Formula strings differ, so exact duplicate-row detection finds none. A decimal reduced formula is not always converted to an integer reduced formula by Pymatgen; the additional rational-fraction identity is necessary. The schema cannot determine whether conflicts arise from phases, temperature, experimental methods, differing sample states or transcription. Retain all source records and group them across all split roles; no explanation has been established.

Six records exceed the review threshold of 10 eV: BeO 10.39, KF 10.30, LiF 11.70, MgF2 11.10, NaF 10.50 and RbF 10.40. Their chemistry is compatible with wide-gap insulators, so target magnitude alone is no reason to discard them. These are downloaded values, not independently confirmed measurements. The complete audit flags and original row lineage remain available locally.

Original zero labels are retained. They do not establish experimental metallicity for every composition. There are no missing raw fields, invalid parsed formulas, nonfinite labels or negative gaps in the retrieved table.

Original-publication metadata and DOIs were verified against publisher pages and Crossref deposits, with access limitations in `literature_review.md`. Data redistribution terms are unresolved: see `data/README.md`. No public dataset release, GitHub push or contact with authors has occurred.
