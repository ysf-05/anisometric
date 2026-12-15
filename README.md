# Anisometric

**Explore materials from their chemical formulas.** Compare band gaps, investigate superconducting critical temperatures and see how the models perform on unfamiliar chemistry.

[Try the explorer](#try-the-explorer) · [Two-page brief](output/pdf/Anisometric_Research_Brief.pdf) · [Research paper](output/pdf/Anisometric_V2_Research_Paper.pdf) · [Supplement](output/pdf/Anisometric_V2_Supplementary_Information.pdf)

![Anisometric in dark mode, with a formula search between two wireframe forms and guided examples for zinc oxide, semiconductors and solar absorbers](docs/assets/home.png)

## Try the explorer

The **research explorer** runs locally with no Python, API keys, model weights or raw datasets. Use Node.js 24.12 or newer in the 24.x series and npm. Run these commands from the repository root.

```sh
npm --prefix apps/anisometric ci
npm --prefix apps/anisometric run build:research
npm --prefix apps/anisometric run preview:research
```

Open [localhost on port 4190](http://127.0.0.1:4190/). Start with **Landscape** to explore how properties vary across chemical space. Then open **Intervals** and look at what happens to coverage for wide band gaps.

To try the interface with **invented examples**, run `npm --prefix apps/anisometric run dev` and open the [synthetic workspace](http://127.0.0.1:5173/?mode=synthetic). These examples are not measurements or live predictions.

[Browse the evaluation protocols and results](research/README.md) · [Contributing guide](CONTRIBUTING.md)

## Inside the full workspace

The application and local service code are included. **Live predictions require separately authorised model bundles and reference files**, which are not distributed here. The live app never substitutes synthetic results if a service is unavailable.

- **Investigate** a formula such as ZnO. Read the estimate alongside its prediction interval, chemical support and an independently sourced crystal structure. The model sees composition, not the displayed crystal.
- **Compare** up to four materials side by side. Look for differences that are small relative to the uncertainty.
- **Discover** candidates in a target range, such as a 1.1–1.8 eV band gap for solar absorbers. Inspect the eligible population before ranking it.
- **Explore** chemical neighbourhoods and elemental trends. Keep candidates, notes and saved results together in a local project.

## Does the model generalise to unfamiliar chemistry?

The study kept entire chemical systems together when splitting the data. For example, a held-out gallium–arsenic system means the model cannot learn from another ratio of those same elements during training.

![Band-gap errors by population and the reduction in error for each of the 15 fold–repeat comparisons](docs/assets/figures/fig4_band_gap.png)

For **1,674 band-gap compositions**, mean absolute error fell from **0.460 to 0.368 eV** against the original method refit on the same data. The gain held across all 15 fold–repeat comparisons. The nominal 90% intervals covered 90.7% overall, but only 75.5% for measured gaps above 3 eV.

For **3,033 known superconductors**, critical-temperature error fell from **12.09 to 10.76 K**. A simpler model using only elemental fractions was just as competitive at 10.72 K. This estimate assumes superconductivity; it cannot detect it.

These are internal comparisons on previously examined data, not independent validation or prospective discovery. The [supplement](output/pdf/Anisometric_V2_Supplementary_Information.pdf) gives the populations, baselines and uncertainty calculations.

## Contribute or cite

For a first change, run `npm --prefix apps/anisometric test` and `npm --prefix apps/anisometric run build`. Include a reproducible example with any bug report. Please use invented inputs rather than project exports or private records.

**Citation:** Yusuf Sami (2026). [*Learning beyond familiar chemistry*](output/pdf/Anisometric_V2_Research_Paper.pdf). Independent research manuscript, not peer reviewed.

Original software is [MIT licensed](LICENSE). That licence does not extend to third-party data or publications. See [data provenance](data/README.md), [Matbench experimental gaps](https://doi.org/10.1021/acs.jpclett.8b00124) and [UCI Superconductivity Data](https://doi.org/10.24432/C53P47).
