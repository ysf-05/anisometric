# Data provenance and local artefacts

Dataset: `matbench_expt_gap`, Matbench v0.1. Retrieve with `make download` using `matminer.datasets.load_dataset`. The loader downloads the official compressed JSON to `data/raw/` and verifies SHA-256 against Matminer 0.9.3 metadata. Existing bytes with a wrong checksum cause an error and are never overwritten by this pipeline.

Original publication: [Zhuo, Mansouri Tehrani & Brgoch (2018)](https://doi.org/10.1021/acs.jpclett.8b00124). Benchmark publication: [Dunn et al. (2020)](https://doi.org/10.1038/s41524-020-00406-3). The official [Matminer dataset description](https://hackingmaterials.lbl.gov/matminer/dataset_summary.html#matbench-expt-gap) explains its curation. This is the 4,604-row benchmark subset; `expt_gap` is a different, larger table.

Raw schema: `composition` (formula string), `gap expt` (reported gap, eV). `data/raw/provenance.json` records actual retrieval time, exact installed metadata, versions, schema and hash. No original measurement IDs are supplied; benchmark index and source position are retained as separate fields.

Processed `audited_compositions.csv` retains every row, original formula and label, `mbeg-xxxxx` source-position ID, source index, validity flags, rational canonical identity, Pymatgen reduced formula, chemical system, elements, fractions and provisional family tags. Raw files are never modified in place.

Dataset-specific redistribution permission is **unresolved** in the inspected Matminer metadata. The [Matbench software MIT licence](https://github.com/materialsproject/matbench/blob/main/LICENSE) applies to its software/documentation and is not evidence of a separate licence for the original experimental compilation. Do not assign CC-BY or another licence by analogy with unrelated Materials Project/Matbench Discovery datasets. Raw and record-level derived files remain local and ignored by Git. Reproduction uses official retrieval; software licensing for BandGapAtlas is separate. Before a public data release, inspect upstream supporting-information terms and obtain clarification if needed. No claim of permission or prohibition beyond the inspected evidence is made.

## Calculated properties and measured formation enthalpies

The atlas study uses two files distributed by Matminer and one from a published benchmark. None is committed here.

| File in `data/raw/atlas` | Contents | Terms |
|---|---|---|
| `mp_nostruct.json.gz` (`mp_nostruct_20181018`) | 83,989 Materials Project entries: formation energy, energy above hull, PBE band gap, magnetisation, elastic moduli | CC BY 4.0, attribution to the Materials Project |
| `revised_bandgap_benchmark.csv` | 463 measured band gaps of 445 compositions, each with the DOI of its source, by [Großmann, Thieme and Grunert (2025)](https://doi.org/10.1038/s41524-025-01855-4) after [Borlido et al. (2019)](https://doi.org/10.1021/acs.jctc.9b00322). Not from Matminer: `python -m anisometric_atlas.measured fetch` | [MIT](https://github.com/MaxGrossmann/mbpt_benchmark), notice in `NOTICE.md` |
| `expt_formation_enthalpy_kingsbury.json.gz` | 2,135 usable measured formation enthalpies | No separate licence is stated in the inspected Matminer metadata. Used for training and kept local |

`anisometric_atlas.data` checks the Matminer files against the checksums in Matminer's own metadata before reading them. The benchmark file is checked against the version used here. The served catalogue holds one row per composition with attribution. Trained models and the assembled bundle stay in `results/atlas/local`, which Git ignores.
