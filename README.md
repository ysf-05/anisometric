# Anisometric

Explore what a chemical formula can tell you about a material. Estimate its electronic band gap, compare compounds side by side or find candidates for a target energy range.

[Read the two-page brief](output/pdf/Anisometric_Research_Brief.pdf) · [Research paper](output/pdf/Anisometric_V2_Research_Paper.pdf) · [Supplement](output/pdf/Anisometric_V2_Supplementary_Information.pdf) · [Run the application](apps/anisometric/README.md)

## Start with a question

- **How wide is the band gap of ZnO?** Enter a formula to see an estimate and its prediction interval. Examine a separately sourced crystal structure alongside the result.
- **How do GaAs and GaN compare?** Put estimates on the same scale and check where their intervals overlap.
- **Which materials fit a solar absorber target?** Rank a list by distance from the centre of your chosen range and save a shortlist for further investigation.

## How well does composition predict properties?

The study asked how well estimates transfer to unfamiliar combinations of elements. It kept each chemical system together and tested both methods on the same held-out systems.

| Mean absolute error | Reference | Anisometric |
| --- | ---: | ---: |
| Experimental band gap | 0.460 eV | **0.368 eV** |
| Critical temperature of known superconductors | 12.09 K | **10.76 K** |

Band-gap error was **20% lower** overall and lower in all 15 related comparisons. Nominal 90% prediction intervals covered 90.7% of reported gaps overall. Coverage fell to **75.5% above 3 eV**, where the estimates often ran low.

For critical temperature, elemental fractions alone achieved 10.72 K mean absolute error. A follow-up comparison found no clear advantage over that simpler approach. The estimate assumes a known superconductor and cannot determine whether a material superconducts.

These are internal comparisons on previously examined data. Accuracy on new materials remains uncertain. The underlying [experimental band gaps](https://doi.org/10.1021/acs.jpclett.8b00124) and [superconductivity data](https://doi.org/10.24432/C53P47) comprise 25,867 source records. This independent, AI-assisted study has not been peer reviewed.

## Explore locally

A fresh checkout includes an interface demo with synthetic examples. With Node.js 24.12 or newer in the 24.x series, run these commands from the repository root.

```sh
npm --prefix apps/anisometric ci
npm --prefix apps/anisometric run dev
```

Open the [interface demo](http://127.0.0.1:5173/?mode=synthetic#home). Its values are illustrative. Live estimates require [separately supplied local files](apps/anisometric/README.md).

[Evidence and methods](research/M10D_CLAIM_EVIDENCE_INVENTORY.md) · [Research notes](research/HISTORICAL_NOTES.md) · [Software licence](LICENSE)
