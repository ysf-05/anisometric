# Atlas study protocol

Written and committed before any transfer result was computed. The calculated-property models below were already training; only their bulk- and shear-modulus fold errors had been seen.

## Question

Measured data are scarce and calculated data are plentiful. **Can models trained on calculated materials make predictions of measured properties better, for chemical systems that neither has seen?** A second aim is practical: give every formula a set of properties instead of one.

## Data

| Source | Rows used | What a value is |
|---|---:|---|
| Materials Project snapshot (October 2018, via Matminer) | 56,750 compositions | Density-functional-theory value of the lowest-energy structure on record |
| Kingsbury formation enthalpies (via Matminer) | 2,135 compositions | Measured standard formation enthalpy, eV per atom |
| Existing Matbench experimental band gaps | 4,604 records | Measured band gap, eV |

Polymorphs collapse to the lowest-energy structure because composition is the only input. Moduli are kept between 1 and 600 GPa, within 0.15 eV per atom of the hull, without noble gases.

## Splits

Every split keeps a chemical system whole. One five-fold map over the calculated data (`anisometric_atlas.folds`, seed 20261230) is shared by all models. A composition's calculated-property estimate always comes from the model that never saw its chemical system.

The band-gap comparison reuses the 15 Version 2 test splits unchanged (five folds, three repeats, 1,674 compositions). Those compositions have been examined before, so this is **internal evidence on reused data**, not independent validation.

## Arms

For a measured property, using the same learner and settings throughout:

1. **Measurements only.** Composition descriptors. For band gaps this is the stored Version 2 ensemble.
2. **Taught by calculations.** The same, plus four estimates from the calculated-property models: band gap, formation energy, bulk modulus and shear modulus. No calculated value for the query's chemical system is used anywhere in its own features. This is the primary arm.
3. **Calculation looked up.** Arm 2 plus the actual calculated values where the exact composition is in the database, otherwise missing. This is a different task, since it needs a calculation to exist.

For band gaps, arms 2 and 3 reuse the hyperparameters selected for Version 2 in each split, with no new search. That favours the existing model.

## Decisions

- **Primary endpoint:** composition-balanced mean absolute error on band gaps, arm 2 minus arm 1, averaged over repeats, with a paired bootstrap over chemical systems (2,000 draws).
- **Arm 2 replaces the served band-gap model only if** the 97.5% bootstrap bound is below zero, the mean improvement is at least 3%, and error for reported gaps above 3 eV does not get worse. Otherwise Version 2 stays and the result is reported anyway.
- **Formation enthalpy** is served only if arm 2 beats both the median guess and an unadjusted calculated estimate. Splits are five folds by three repeats.
- **A calculated property is served only if** its held-out error is less than half that of guessing the training median.
- **Stability** is judged as a classification task: does predicted energy against known competing phases separate compounds on the hull from those above it, for unseen systems? Precision, recall and ranking quality are reported next to the share of stable compounds in the database, because that share is far higher than among arbitrary formulas.
- **Intervals** are split-conformal and must be checked on folds that did not set their width.

## Known limits

- Calculated values carry their own systematic errors. PBE underestimates band gaps, and elastic moduli are zero-kelvin values.
- The database over-represents compounds that exist. Stability results do not transfer to random formulas.
- The snapshot is from 2018. Later Materials Project corrections are not included.

## Amendment 1: a leak in arm 3, and a second run

Added after the first run (`results/atlas/first_run`) and before the second.

**What the first run showed.** Arm 2 passed all three rules: error fell from 0.368 to 0.343 eV, a change of −0.025 eV with a 95% interval of −0.038 to −0.010. That is the registered result and it stands. Arm 3 reached 0.283 eV, but it also improved on compositions with *no* calculation on record, where it had learned nothing new. That should not happen.

**Why.** All 2,450 records with a reported gap of zero are in the calculated database. None of the 1,351 records outside it has a zero gap. Being absent from the database therefore gives away that a material is not a metal. This is a fact about how the band-gap dataset was assembled, not about chemistry. Arm 3 could see absence as missing values, so **its result is rejected**.

**Arm 3b, looked up without the leak.** Each of the four calculated-property columns holds the database value where one exists and the model's estimate where it does not. Nothing is missing and no column marks which is which. Arm 3b is accepted only if it does not beat arm 2 on compositions with no calculation on record.

**Second change.** The neural networks finished after the first run and are more accurate for formation energy and calculated gap (0.117 against 0.134 eV per atom; 0.297 against 0.324 eV). They are also far smaller to serve. The second run takes those two estimates from the networks and the two moduli from the tree models. This choice was made after seeing the first result, so the second run describes the served model and does not replace the registered test.

**A related limit on arm 2.** If the zero gaps were themselves taken from calculations, a model that has learned calculated gaps has an easier time with them. Results are therefore also reported for positive gaps alone.

## Amendment 2 (30 December 2026, after the second run, before computing the check below)

In the second run the leak-proof lookup passed Amendment 1's rule. That rule only asks whether an improvement on
materials without a calculation is statistically clear. It was not (−0.010 eV, 95% interval −0.024 to +0.003), but
the point estimate is still an improvement of 2.5% that the lookup has no obvious reason to give. A small leak may
remain: real calculations of metals are exactly zero and estimates rarely are, so a value can still hint at where it
came from.

Added check, with its consequence fixed here before it is run. The same 15 splits are repeated with every zero-gap
record removed from both training and testing. With no metals left, there is nothing to give away.

- If the looked-up arm still beats the taught arm where a calculation exists (95% upper bound below zero), the lookup
  carries real information and may be served.
- If it does not, the taught arm is served and the lookup is dropped.

Whatever the result, the headline claim stays the registered comparison: taught against Version 2.

## Amendment 3: critical temperature (30 December 2026, written before computing it)

The same question for superconductors: do the four calculated estimates lower the error of the served critical
temperature recipe? Only estimates are used, never a lookup. The recipe is the served one (LightGBM, settings
unchanged) on all 274 composition descriptors, in five chemical-system folds and two repeats over the 15,164
compositions. These compositions have all been examined before, so this is internal evidence.

It replaces the served model only if the 97.5% bootstrap bound is below zero, the mean improvement is at least 3%,
and error on materials reported at 77 K or above does not get worse. I expect it to fail: most of these materials are
doped, so their exact formulas were never calculated, and none of the four properties measures pairing. The result is
reported either way.

## Amendment 4: wrong entries in the database (30 December 2026, written before computing its effect)

While checking familiar materials by hand, the served model gave cadmium selenide 3.63 eV. Textbooks put it near
1.7 eV. The cause is the snapshot itself: two CdSe entries list a calculated gap of 3.58 eV, while the nearly
identical wurtzite form lists 0.56 eV. A lookup passes such errors straight into the answer.

**Rule.** For each of the four looked-up properties, a database value is ignored, and the estimate used instead, when it
lies outside the estimate's own 99% range. Ranges are the scaled conformal ones, from models that never saw the
material's chemical system. No measured value is used to decide. The threshold was chosen once and is not tuned.

**Test.** The looked-up arm is refitted on the same 15 splits, and for formation enthalpy on its 15, with the filtered
values. The filter is served if mean error does not rise by more than 0.003 eV for band gaps or 0.001 eV per atom for
enthalpies. The two uses share one rule, so both must pass. Otherwise the unfiltered lookup stays and the
limitation is stated.

**Outcome.** The filter failed. Band-gap error rose from 0.3072 to 0.3108 eV (+0.0036, allowed +0.003), and enthalpy
error did not change. The unfiltered lookup stays. No other threshold was tried. The website warns when a recorded gap
falls outside the 99% range and more than 1 eV from its estimate, which changes no prediction.
