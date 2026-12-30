# Anisometric

**Type a formula. See its band gap, stability, stiffness and heat of formation, and how far to trust each one.**

[![Build and tests](https://github.com/ysf-05/anisometric/actions/workflows/frontend.yml/badge.svg?branch=main)](https://github.com/ysf-05/anisometric/actions/workflows/frontend.yml)
[![MIT licence](https://img.shields.io/badge/license-MIT-795034)](LICENSE)
[![Version 0.1.0](https://img.shields.io/badge/version-0.1.0-26384F)](https://github.com/ysf-05/anisometric/releases/tag/v0.1.0)

[**Open Anisometric ↗**](https://anisometric.pages.dev/) · [Research explorer](https://anisometric.pages.dev/research/) · [Quickstart](#quickstart) · [Examples](examples/) · [Research paper](output/pdf/Anisometric_V2_Research_Paper.pdf)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/profile-dark.webp">
  <img src="docs/assets/profile.webp" alt="The profile of barium titanate. It is calculated to be stable, 23 meV per atom below its best alternative, with a map of known barium, titanium and oxygen compounds, its stiffness and its heat of formation." width="100%">
</picture>

## How much can a formula tell you?

Suppose you have six candidate materials, a target band gap and no crystal structures. Which candidates would you measure first? Anisometric estimates band gaps from composition and shows prediction intervals. It works out whether a compound should hold together or split into others, how stiff and hard it should be, and how strongly it forms. Calculated values are looked up when they exist and estimated when they don’t, and the two are never mixed up. A separate model estimates critical temperatures for known superconductors.

The research asks what happens when the model encounters an unfamiliar combination of elements. Holding out whole chemical systems makes that test concrete. When gallium arsenide is in the test set, the model cannot train on another ratio of gallium and arsenic.

## Try it online

| Goal | What to try |
|---|---|
| [Investigate](https://anisometric.pages.dev/#analysis) | Enter **ZnO**, or a formula nobody has made. Inspect the estimate and its uncertainty, the phases it competes with, and its stiffness. Rotate a reference crystal when available. |
| [Compare](https://anisometric.pages.dev/#compare) | Choose **Add to comparison** on ZnO, then **Predict and add** GaAs. See whether the two intervals overlap. |
| [Discover](https://anisometric.pages.dev/#discover) | [Import six formulas](examples/README.md#screen-six-formulas-online) and screen for a band gap between 0.8 and 2.5 eV. |
| [Explore](https://anisometric.pages.dev/#explore) | Search 56,750 compounds by the properties you need. Try **Lead-free solar absorbers**. |
| [Investigate superconductors](https://anisometric.pages.dev/) | Choose **Critical temperature** and enter **MgB2**. The estimate assumes superconductivity. |

[![Anisometric formula search with both property options, sample materials and interactive wireframes.](docs/assets/live.webp)](https://anisometric.pages.dev/)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/explore-dark.webp">
  <img src="docs/assets/explore.webp" alt="56,750 compounds plotted by band gap and bulk modulus. Silicon, gallium arsenide, sapphire, tungsten and other familiar materials are named." width="100%">
</picture>

Use public inputs only. Cloudflare and Modal process submissions, and structure searches may query the Crystallography Open Database. [Projects](https://anisometric.pages.dev/#projects) stay in your browser. Export a backup before moving devices. [Data handling and analytics](deploy/README.md)

## Quickstart

**Prefer a prebuilt copy?** [Download the offline Research edition](https://github.com/ysf-05/anisometric/releases/download/v0.1.0/anisometric-research-v0.1.0.zip). Unzip it and follow `START-HERE.txt` to serve the files with Python 3.

The **Research edition** runs locally from aggregate results. It needs Node.js 24.12 or later in the 24.x series and npm. No Python, API keys, model weights or raw datasets are required. With Git and Node installed, run

```sh
git clone https://github.com/ysf-05/anisometric.git
cd anisometric
npm --prefix apps/anisometric ci
npm --prefix apps/anisometric run build:research
npm --prefix apps/anisometric run preview:research
```

Open [Anisometric on localhost](http://127.0.0.1:4190/).

1. Switch between **Band gap** and **Critical temperature**. Rotate the landscape and step through cells to inspect each group’s median.
2. Choose **Take a tour** and select oxygen in the periodic table. Compare how often it appears in each training population.
3. Open **Intervals** from the contents menu. Compare overall coverage with the results for wide-gap materials.

<details>
<summary>Preview the chemical landscape with oxygen selected</summary>

![The landscape and periodic table show oxygen in 23.1% of the band-gap training population and 56.3% of the superconductor training population.](docs/assets/elements.webp)

</details>

**Want a numerical example?** With Python 3.11 or later, run the following from the repository root to reproduce the headline comparison from published tables. It uses only the Python standard library.

```sh
python3 examples/compare_models.py
```

The [hosted app](https://anisometric.pages.dev/) runs the trained models. A first prediction after inactivity can take several seconds. The local Research edition works independently of the prediction service. Local inference requires separately authorised model bundles and reference files. For interface development, see [Contributing](CONTRIBUTING.md).

## What did the models learn?

The study draws on **25,867 source records** across two datasets.

Mean absolute error for band gaps fell **20.0%** across the matched evaluation. The selected method improved on the reference in all 15 fold–repeat comparisons.

| Mean absolute error | Compositions | Reference | Selected method |
|---|---:|---:|---:|
| Band gaps | 1,674 | 0.460 eV | **0.368 eV** |
| Oxides | 391 | 0.836 eV | **0.623 eV** |
| Fixed screening window defined by baseline predictions | 610 | 0.708 eV | **0.561 eV** |
| Critical temperature of known superconductors | 3,033 | 12.09 K | **10.76 K** |

### Learning from calculations

A second study asked whether 56,750 calculated compounds can teach a model about measurements. The question, tests and decision rules were [written down first](research/atlas_protocol.md).

| Mean absolute error, unseen chemical systems | Measurements only | Taught by calculations |
|---|---:|---:|
| Measured band gap, 1,674 compositions | 0.368 eV | **0.342 eV** (0.307 eV with a lookup, 0.297 eV after adding familiar materials) |
| Measured formation enthalpy, 2,135 compositions | 0.126 eV/atom | **0.094 eV/atom** |
| Critical temperature, 15,164 compositions | 7.35 K | 7.37 K, no improvement |

The training data had left out the best-known semiconductors, including silicon, gallium arsenide and zinc oxide. After adding them from a [published benchmark](https://doi.org/10.1038/s41524-025-01855-4), the error on 203 familiar materials fell from 0.503 to 0.426 eV with each one's chemical system held out. Where a measurement exists, the site shows it first with its source. [What was missing](research/atlas.md#the-materials-everyone-knows)

The best-looking result, 0.283 eV, was thrown away. It came from a hidden hint in how the dataset was assembled. [How the leak was found and closed](research/atlas.md#a-leak-and-how-it-was-closed)

![Error in formation enthalpy against the number of measured compounds used for training. With 400 measurements, the model taught by calculations reaches 0.139 eV per atom against 0.187 from measurements alone.](docs/assets/transfer.webp)

### The first study

**Where did uncertainty matter?** Nominal 90% band-gap intervals narrowed from 1.971 to 1.512 eV on average. Coverage rose from 90.3% to 90.7% overall. It reached **75.5%** for measured gaps above 3 eV.

**Did more chemical detail always help?** For superconductors, a model using only elemental fractions achieved **10.72 K** mean absolute error. The more elaborate representation offered no clear advantage. Both estimates assume superconductivity and cannot determine whether a material superconducts.

These matched comparisons provide internal confirmation on previously examined data. Independent validation of the final model versions and prospective experimental discovery remain open questions.

[Learning from calculations](research/atlas.md) · [Band-gap results](results/study/stage_b/point_metrics.csv) · [Interval coverage](results/study/stage_b/intervals.csv) · [Critical-temperature results](results/study/tc/stage_b/point_metrics.csv) · [Evaluation protocols](research/README.md)

## Roadmap

- Make the published model comparison easier to reuse in notebooks and reports.
- Extend the worked examples to show how uncertainty affects a shortlist.
- Improve keyboard navigation and regression tests for the interactive charts.

Browse [good first issues](https://github.com/ysf-05/anisometric/labels/good%20first%20issue) or [suggest a feature](https://github.com/ysf-05/anisometric/issues/new/choose).

## Reproduce and cite

[Contributing guide](CONTRIBUTING.md) · [Data provenance](data/README.md) · [Model evaluation](research/evaluation.md) · [Crystal sources](apps/anisometric/public/structures/README.md)

[Software citation](CITATION.cff) · [Two-page brief](output/pdf/Anisometric_Research_Brief.pdf) · [Supplement](output/pdf/Anisometric_V2_Supplementary_Information.pdf) · [Evidence by claim](research/evidence.md)

Yusuf Sami (2026). [*Learning beyond familiar chemistry*](output/pdf/Anisometric_V2_Research_Paper.pdf). Independent research manuscript. It has not undergone peer review.

The band-gap study uses the [experimental compilation](https://doi.org/10.1021/acs.jpclett.8b00124) through [Matbench](https://doi.org/10.1038/s41524-020-00406-3). Calculated properties come from the [Materials Project](https://materialsproject.org/) (snapshot of 18 October 2018) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Measured gaps of familiar materials come from the [revised benchmark](https://doi.org/10.1038/s41524-025-01855-4) of Großmann, Thieme and Grunert under the MIT licence. Measured formation enthalpies come from the Kingsbury compilation distributed with [Matminer](https://hackingmaterials.lbl.gov/matminer/dataset_summary.html). Critical temperatures derive from [Hamidieh’s UCI dataset](https://doi.org/10.24432/C53P47) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Processing includes grouping equivalent compositions, taking medians and summarising the training and evaluation populations.

The mineral backdrops are generated illustrations. Scientific charts use study results. The [MIT licence](LICENSE) covers original software. Third-party data and publications retain [their own terms](NOTICE.md).
