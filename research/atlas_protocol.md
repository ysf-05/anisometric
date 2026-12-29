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
