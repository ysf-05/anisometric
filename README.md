# Anisometric

**How well can a chemical formula predict a material’s properties when the combination of elements is unfamiliar?** Anisometric investigates chemical representation, generalisation and predictive uncertainty in inorganic materials. Experimental band gaps and superconducting critical temperatures offer two different tests of what composition can explain.

[Two-page research brief](output/pdf/Anisometric_Research_Brief.pdf) · [Manuscript](output/pdf/Anisometric_V2_Research_Paper.pdf) · [Supplement](output/pdf/Anisometric_V2_Supplementary_Information.pdf) · [Evidence by claim](research/evidence.md) · [Run the explorer](#run-the-explorer)

The study draws on **25,867 source records** across two datasets. Holding out whole chemical systems reduced the opportunity to learn from other ratios of the same elements. On matched internal evaluations, mean band-gap error fell **20.0%** and nominal 90% intervals became narrower. Coverage still dropped to **75.5%** for measured gaps above 3 eV.

![Formula search and interactive wireframes against the light and dark mineral illustrations](docs/assets/appearances.webp)

[Review the latest changes and verification](docs/release/experience.md) · [Local application launcher](scripts/run_anisometric.py)

The full instrument runs locally with authorised models. The separate Research edition below uses frozen aggregate evidence and works independently of the prediction service. Public access is pending review.

## What changed on unfamiliar chemistry?

| Evaluation | Reference | Selected procedure |
|---|---:|---:|
| Band-gap mean absolute error, 1,674 compositions | 0.460 eV | **0.368 eV** |
| Oxide mean absolute error, 391 compositions | 0.836 eV | **0.623 eV** |
| Fixed baseline-predicted screening window, 610 compositions | 0.708 eV | **0.561 eV** |
| Critical-temperature mean absolute error, 3,033 known superconducting compositions | 12.09 K | **10.76 K** |
| Mean width of nominal 90% band-gap intervals | 1.971 eV | **1.512 eV** |
| Overall band-gap interval coverage | 90.3% | **90.7%** |

The band-gap improvement held across all 15 fold–repeat comparisons. For critical temperature, elemental fractions alone achieved **10.72 K**. More elaborate chemical descriptors brought no clear advantage over that simpler representation. The temperature estimate is conditional on superconductivity and cannot establish whether a material superconducts.

These figures compare research procedures on matched, previously examined data. They provide internal confirmation. The final serving models have no independent external validation here. A candidate ranking cannot establish stability, synthesis feasibility or device performance.

[Evaluation guide](research/README.md) · [Point errors](results/study/stage_b/point_metrics.csv) · [Intervals](results/study/stage_b/intervals.csv) · [Critical temperatures](results/study/tc/stage_b/point_metrics.csv)

## Explore the evidence

Switch between band gap and critical temperature in the opening. Rotate the training landscape and use the arrows to inspect the reported median in a published cell. Choose **Take a tour** and select an element to compare its representation. The surface summarises groups of chemically similar compositions. Distance in this projection is descriptive. Open **Intervals** to see which groups the overall coverage figure obscures.

![Training landscape and matched band-gap comparison on 1,674 compositions](docs/assets/evidence.webp)

<details>
<summary>Inspect oxygen across the two training populations</summary>

![Oxygen highlighted in the aggregate landscape with separate reported zero and tail counts](docs/assets/elements.webp)

</details>

The full research workspace connects four kinds of work.

- **Investigate** a formula, inspect atomic fractions and read chemical support alongside the estimate. An independently sourced crystal provides structural context. The predictor uses composition alone.
- **Discover and explore** a candidate population. Trace a point back to its source, compare intervals with the target, inspect element frequencies and examine substitution relationships before prioritising experiments.
- **Compare and save** compatible model results, choose a reference material and inspect differences in elemental fractions. The operator’s project store stays local.
- **Test an interpretation** against frozen results or, with authorised inference, compare model versions on matched examples. Published references and user measurements are labelled separately.

## Run the explorer

The static research experience needs Node.js 24.12 or newer within 24.x and npm. From the repository root, run the following commands.

```sh
npm --prefix apps/anisometric ci
npm --prefix apps/anisometric run build:research
npm --prefix apps/anisometric run preview:research
```

Open [the local explorer](http://127.0.0.1:4190/). It works without an account, API key, Python service or model files. The default build omits PDFs. The Research images show this aggregate build. [Paper review](docs/release/hosting.md) is a separate private option. The decorative mineral scenes are generated illustrations, independent of the scientific data.

Genuine prediction requires separately authorised bundles and application references. The full app reports unavailability if services fail. An explicit [synthetic interface](http://127.0.0.1:5173/?mode=synthetic) is available after `npm --prefix apps/anisometric run dev`. Its invented examples are for interface testing only.

## Reproduce and contribute

Use the [contribution guide](CONTRIBUTING.md) for builds and tests. Review [data provenance](data/README.md) and [the evidence index](research/evidence.md) before interpreting results. Aggregate checks and [document generation](paper/README.md) run without private data. Replaying historical experiments requires the original inputs and frozen configurations. Keep data extracts, live outputs and project exports out of contributions.

[Release review](docs/release/readiness.md) · [Hosting and costs](docs/release/hosting.md) · [Publication and security boundaries](docs/release/permissions.md)

## Authorship and citation

Yusuf Sami (2026). [*Learning beyond familiar chemistry*](output/pdf/Anisometric_V2_Research_Paper.pdf). Independent research manuscript, pending author review and without peer review.

The researcher defined the questions, scope, safeguards and interpretation goals, and approved the study decisions. Codex supported the original implementation, with ChatGPT-assisted reviews. Claude Code carried out the Version 2 investigation, serving construction, application integration and manuscript preparation under the researcher's direction. Codex also assisted with this release candidate, including the interface, document tooling and verification. The manuscript records the contribution statement in full.

[Original software licence](LICENSE) · [Band-gap source](https://doi.org/10.1021/acs.jpclett.8b00124) · [UCI Superconductivity Data](https://doi.org/10.24432/C53P47) · [Crystal sources and attribution](apps/anisometric/public/structures/README.md)

The MIT software licence does not grant permission to distribute third-party scientific records, models or publications.
