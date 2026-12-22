# Two ways to try Anisometric

## Reproduce the headline comparison locally

With Python 3.11 or newer, run this from the repository root. The script reads two published CSV files using only the standard library.

```sh
python3 examples/compare_models.py
```

Expected output

```text
Mean absolute error on held-out chemical systems
Band gap (1,674 compositions)  0.460 → 0.368 eV
Critical temperature (3,033 compositions)  12.09 → 10.76 K
```

Each line compares the reference model with the selected model on the same evaluation population. A lower error is better. The temperature task assumes the material superconducts. A separate elemental-fractions baseline scored 10.72 K. See the [evaluation design](../research/evaluation.md) before interpreting small differences.

To reuse the results in a notebook, save the unrounded values as JSON.

```sh
python3 examples/compare_models.py --json > comparisons.json
```

The array contains one object per task with `task`, `compositions`, `units`, `reference_mae` and `selected_mae`.

## Screen six formulas online

1. Download [candidates.csv](https://raw.githubusercontent.com/ysf-05/anisometric/main/examples/candidates.csv) or use your local copy.
2. Open [Discover](https://anisometric.pages.dev/#discover), choose the band gap task and set the target window to 0.8–2.5 eV.
3. Choose **Import CSV**, select the file and choose **Predict candidate pool**.
4. Compare the estimates against the window. Check whether an interval crosses a boundary and how that affects the shortlist.

The six formulas illustrate the workflow. The file contains no measured properties. The optional `user_id` column labels each row so you can match the exported results to the input. Use public data only on the [hosted service](../deploy/README.md).
