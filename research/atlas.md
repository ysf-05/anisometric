# What calculations can teach a model about measurements

Results of the study set out in [atlas_protocol.md](atlas_protocol.md). Every number here is in
[`results/atlas`](../results/atlas), and `scripts/build_atlas_evidence.py --check` confirms that the website shows the
same values. Nothing here has been peer reviewed.

## In short

| Question | Answer |
|---|---|
| Do calculated materials help predict **measured band gaps** in unseen chemical systems? | Yes. Error fell from 0.368 to 0.342 eV (−7.1%, 95% interval −0.042 to −0.011 eV). The registered first run gave −6.7%. |
| Does looking up the compound's own calculation help further? | Yes, where one exists: 0.307 eV overall. An earlier version reached 0.283 eV through a data leak and was rejected. |
| Do they help predict **measured formation enthalpy**? | Yes. Error fell from 0.126 to 0.094 eV per atom (−25%). With 400 measurements, the taught model matched one trained on about 1,200. |
| Can a formula alone tell whether a compound is **stable**? | Partly. Ranking quality 0.83 against 0.54 for formation energy alone. Not good enough to rule anything out. |
| Do they help predict **critical temperature**? | No. The change was +0.02 K (95% interval −0.03 to +0.07 K). The served model is unchanged. |

## Data

- **Calculated:** 83,989 structures from the Materials Project (snapshot of 18 October 2018, CC BY 4.0), reduced to
  56,750 compositions in 28,926 chemical systems by keeping the lowest-energy structure of each. 5,963 have elastic
  moduli that pass the checks.
- **Measured band gaps:** 4,604 records, as in the earlier study.
- **Measured formation enthalpies:** 2,135 compositions from the Kingsbury compilation distributed with Matminer.

One five-fold map of chemical systems is shared by every model. An estimate always comes from models that never saw
the material's combination of elements, in evaluation and on the website.

## Calculated properties on unseen chemical systems

| Property | Served model | Error | Nearest compound | Median guess | R² |
|---|---|---:|---:|---:|---:|
| Formation energy (eV/atom) | neural network | 0.116 | 0.315 | 1.044 | 0.91 |
| Calculated band gap (eV) | neural network | 0.296 | 0.710 | 1.135 | 0.86 |
| Bulk modulus (typical error) | gradient-boosted trees | 8% | 22% | 49% | 0.88 |
| Shear modulus (typical error) | gradient-boosted trees | 16% | 31% | 53% | 0.80 |

Averaging both families is slightly more accurate for some properties. Serving one keeps the bundle at 93 MB and a
full profile at about 0.1 s on one processor.

## Measured band gaps

Mean absolute error in eV over 1,674 compositions, 15 splits:

| Group | n | Measurements only | Taught | Taught and looked up |
|---|---:|---:|---:|---:|
| All | 1,674 | 0.368 | 0.342 | **0.307** |
| Reported gap above zero | 800 | 0.505 | 0.489 | **0.460** |
| Reported gap above 3 eV | 148 | 0.946 | 0.816 | **0.737** |
| Oxides | 391 | 0.623 | 0.538 | **0.468** |
| No calculation on record | 517 | 0.428 | 0.421 | **0.411** |

Nominal 90% intervals covered 90.8% of values and narrowed from 1.51 to 1.25 eV on average. For gaps above 3 eV they
covered only 77%, so wide gaps remain the weak point.

### A leak, and how it was closed

The first lookup model marked missing calculations as missing and reached 0.283 eV. It also improved by 15% on
materials with no calculation, where it had learned nothing. All 2,450 reported zero gaps belong to compounds in the
calculated database, and none of the 1,351 records outside it is zero. Absence gave away "not a metal".

The model was rejected. In its replacement a missing calculation is filled with an estimate. To test whether anything
still leaked, the comparison was repeated with every zero-gap record removed from training and testing:

| Without metals | Lookup against taught | 95% interval |
|---|---:|---:|
| Calculation on record (283) | −6.2% | −0.053 to −0.009 eV |
| No calculation on record (517) | +0.6% | −0.004 to +0.008 eV |

The lookup helps only where it carries information. In the full comparison its effect on materials without a
calculation is −2.5%, which is not statistically clear, so a small residual effect in the 0.307 figure cannot be ruled
out. The claim registered in advance is the smaller one: taught against measurements only.

## Measured formation enthalpy

| Model | Error (eV/atom) |
|---|---:|
| Guessing the median | 0.689 |
| Calculation-trained estimate, unadjusted | 0.145 |
| Measurements only | 0.126 |
| **Taught** | **0.094** |
| Taught and looked up | 0.092 |

On the 1,647 compositions with a calculation, the taught model (0.103) is closer to the measured value than the
calculation itself (0.140).

## Stability

The predicted energy is compared with the cheapest mixture of known stable phases, found by linear programming. The
hull reproduces the database's own energies above hull to within 5 meV per atom for 99% of a sample of 3,000
compounds.

For "stable or within 50 meV of it", predictions below zero were right 86% of the time and found 81% of such
compounds. But 68% of the database meets that description anyway, and 29% of the compounds that don't were also
flagged. [Bartel and co-workers](https://doi.org/10.1038/s41524-020-00362-y) reached a similar conclusion for
composition models in general. The website therefore shows the calculated answer when there is one and never calls an
estimate "stable".

## Critical temperature

Adding the four calculated estimates to the served recipe changed the error by +0.02 K over 15,164 compositions in two
repeats. All registered conditions had to hold for a change to be served, and two failed.

## Limits

- Every measured composition here has been examined in earlier work. This is internal evidence, not independent
  validation.
- Some Materials Project energies include corrections fitted to measured enthalpies, which may flatter the enthalpy
  result.
- If reported zero gaps were themselves taken from calculations, the overall band-gap gain is flattered. The "reported
  gap above zero" row avoids this.
- Without any lookup, the gain on gaps above zero is not statistically clear in the main comparison (−3.3%, interval
  −0.043 to +0.011 eV). It is clear when metals are left out of training as well (−4.9%, −0.033 to −0.006 eV).
- **Some database entries are wrong, and the lookup passes them on.** The snapshot lists a calculated gap of 3.58 eV for
  CdSe, so the served model predicts 3.63 eV where textbooks give about 1.7. A filter for such entries was tested and
  missed the limit set for it in advance (+0.0036 eV against an allowed +0.003), so it is not used. The website warns
  about these entries instead.
- A formula does not fix a structure. Polymorphs share one prediction.
- 16 database entries with a shear modulus above 1.5 times the bulk modulus are treated as failed calculations and not
  shown. Hardness comes from an empirical fit to stiffness. It is not given for layered solids or beyond diamond's
  ratio of stiffnesses, and it overstates metals that deform easily.

## Reproduce

The data files come from Matminer (`mp_nostruct_20181018`, `expt_formation_enthalpy_kingsbury`) and go in
`data/raw/atlas`. The networks are trained with JAX (0.10.2 here) and served with NumPy alone. With `PYTHONPATH=src`, in order:

```sh
python -m anisometric_atlas.train_calculated
python src/anisometric_atlas/network.py 40 log_bulk_modulus log_shear_modulus e_form pbe_gap
python -m anisometric_atlas.transfer enthalpy
python -m anisometric_atlas.transfer band_gap
python -m anisometric_atlas.transfer without_metals
python -m anisometric_atlas.evaluate calculated
python -m anisometric_atlas.evaluate stability
python -m anisometric_atlas.transfer filtered
python -m anisometric_atlas.report
python -m anisometric_atlas.bundle
python scripts/build_atlas_evidence.py
```
