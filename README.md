# Anisometric

[**Open Anisometric**](https://anisometric.pages.dev/) · [Discover](https://anisometric.pages.dev/#discover) · [Explore](https://anisometric.pages.dev/#explore) · [Compare](https://anisometric.pages.dev/#compare) · [Research](https://anisometric.pages.dev/#research) · [Projects](https://anisometric.pages.dev/#projects)

**How well can a model predict a material’s properties from its formula when it encounters an unfamiliar combination of elements?**

Anisometric explores that question through experimental band gaps and superconducting critical temperatures. The interactive Research edition lets you rotate a landscape of chemical compositions, compare models and see where their prediction intervals miss.

[Run locally](#run-the-explorer) · [Two-page brief](output/pdf/Anisometric_Research_Brief.pdf) · [Research paper](output/pdf/Anisometric_V2_Research_Paper.pdf) · [Supplement](output/pdf/Anisometric_V2_Supplementary_Information.pdf) · [Evidence by claim](research/evidence.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/evidence-dark.webp">
  <img src="docs/assets/evidence.webp" alt="Anisometric Research with a rotatable training landscape beside the band-gap error comparison on 1,674 held-out compositions." width="100%">
</picture>

## Try a prediction

[Open Anisometric](https://anisometric.pages.dev/), enter **ZnO** and select **Investigate**. Choose **Add to comparison**, then add **GaAs** to compare band gaps and nominal 90% intervals. Switch to **Critical temperature** and enter **MgB2** to try the model for known superconductors.

[![Public formula entry in Anisometric with the property selector, example formulas and the link to Research.](docs/assets/live.webp)](https://anisometric.pages.dev/)

The first prediction after inactivity can take several seconds. Use public inputs only. Cloudflare and Modal process submitted formulas, candidate data and imported CIFs. Crystal searches can query the Crystallography Open Database (COD). Save your session in [Projects](https://anisometric.pages.dev/#projects) to reopen it in the same browser. Export a JSON backup before switching devices or clearing site data. If the service is busy, the [research explorer](https://anisometric.pages.dev/research/) remains available independently.

## What did the models learn?

The study draws on **25,867 source records** across two datasets. Each evaluation held out whole chemical systems. For example, when testing gallium arsenide, the model could not train on a different ratio of gallium and arsenic.

Mean absolute error for band gaps fell **20.0%** across the matched evaluation. The selected method improved on the reference in all 15 fold–repeat comparisons.

| Mean absolute error | Compositions | Reference | Selected method |
|---|---:|---:|---:|
| Band gaps | 1,674 | 0.460 eV | **0.368 eV** |
| Oxides | 391 | 0.836 eV | **0.623 eV** |
| Fixed screening window defined by baseline predictions | 610 | 0.708 eV | **0.561 eV** |
| Critical temperature of known superconductors | 3,033 | 12.09 K | **10.76 K** |

**Where did uncertainty matter?** Nominal 90% band-gap intervals narrowed from 1.971 to 1.512 eV on average. Coverage rose from 90.3% to 90.7% overall. It reached **75.5%** for measured gaps above 3 eV.

**Did more chemical detail always help?** For superconductors, a model using only elemental fractions achieved **10.72 K** mean absolute error. The more elaborate representation offered no clear advantage. Both estimates assume superconductivity and cannot determine whether a material superconducts.

These matched comparisons provide internal confirmation on previously examined data. Independent validation of the final model versions and prospective experimental discovery remain open questions.

[Band-gap results](results/study/stage_b/point_metrics.csv) · [Interval coverage](results/study/stage_b/intervals.csv) · [Critical-temperature results](results/study/tc/stage_b/point_metrics.csv) · [Evaluation protocols](research/README.md)

## Run the explorer

The **Research edition** runs locally from aggregate results. It needs Node.js 24.12 or later in the 24.x series and npm. No Python, API keys, model weights or raw datasets are required. From the repository root, run

```sh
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

## Inside the full workspace

The [public site](https://anisometric.pages.dev/) runs the full interface with both Version 2 models. The [standalone research explorer](https://anisometric.pages.dev/research/) remains available without the prediction service. Running inference locally requires separately authorised model bundles and reference files, which stay outside this repository. See [deployment and data handling](deploy/README.md).

![The full Anisometric formula search in Light and Dark appearances, with interactive wireframes against illustrated mineral backdrops.](docs/assets/appearances.webp)

The site opens in Light. The theme switch beside Projects remembers your choice on this browser. Under **Personalise**, adjust the background, switch between Lens and Wide crystal views, show or hide axes, pause wireframe motion or expand technical details by default.

- **Investigate** a formula, move between atomic fractions and highlighted crystal sites, and inspect the chemical evidence behind an estimate. The predictor uses composition alone. The structure comes from an independent source.
- **Discover** candidates near a target band gap. Drag the target bounds or enter exact energies in eV. Inspect eligibility, prediction intervals and the distribution of estimates before ranking.
- **Explore** a filtered population in chemical space. Trace a point to its input row, examine elemental frequencies or inspect related compositions.
- **Compare** compatible materials on a common scale and save shortlists and notes in local **Projects**.

For interface development, run `npm --prefix apps/anisometric run dev` and open the [synthetic workspace](http://127.0.0.1:5173/?mode=synthetic). It uses invented examples. The live workspace never substitutes them for unavailable predictions.

## Reproduce and cite

[Contributing guide](CONTRIBUTING.md) · [Data provenance](data/README.md) · [Model evaluation](research/evaluation.md) · [Crystal sources](apps/anisometric/public/structures/README.md)

Yusuf Sami (2026). [*Learning beyond familiar chemistry*](output/pdf/Anisometric_V2_Research_Paper.pdf). Independent research manuscript. It has not undergone peer review.

The band-gap study uses the [experimental compilation](https://doi.org/10.1021/acs.jpclett.8b00124) through [Matbench](https://doi.org/10.1038/s41524-020-00406-3). Critical temperatures derive from [Hamidieh’s UCI dataset](https://doi.org/10.24432/C53P47) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Processing includes grouping equivalent compositions, taking medians and summarising the training and evaluation populations.

The mineral backdrops are generated illustrations. Scientific charts use study results. The [MIT licence](LICENSE) covers original software. Third-party data and publications retain their own terms.
