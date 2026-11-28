# Understanding the first milestone

## What was implemented, and why

The pipeline downloads an established experimental band-gap table, checks its exact file fingerprint, preserves each original row and translates formulas into composition identities. It measures which chemistry is represented, which reported gaps lie in the operational windows and which compositions are related by strict single-element substitutions. Prospective role assignments test whether those relationships survive a valid evaluation design. No predictive model has been fitted.

A file checksum is a fingerprint of its bytes. Matching the published checksum shows that we analysed the intended download; it does not prove the measurements themselves are correct. Stable source positions connect every processed row back to the untouched table.

## Chemical concepts behind the audit

A formula unit can be rescaled without changing composition: Cu1.8S and Cu9S5 have the same atomic fractions. Formula strings and even display-oriented reduced formulas can miss that relationship when decimals are present. Rational fractions make this equivalence explicit. Three pairs in the table have equivalent compositions but different reported gaps. The difference could reflect phases, conditions or data problems, but this table cannot tell us which explanation is correct.

A chemical system is an element set, such as Fe–O. FeO and Fe2O3 are different compositions in one system. Holding out a whole system asks whether a model can transfer to a new element combination. It does not necessarily remove those individual elements from training.

Our substitution rule asks whether one element can be replaced by another in the same periodic group while keeping atomic fractions unchanged. It captures an interpretable relationship, but the solid may also change structure, bonding or dimensionality. A measured gap difference between two such compositions is not a controlled experiment proving the effect of the substituted atom.

## Statistical concepts and what the findings mean

Data leakage occurs when information that should be unavailable at prediction time influences training or selection. If equivalent formulas enter opposite sides of a split, the model may effectively have seen the test composition already. Grouping equivalent compositions prevents this specific problem. Separate calibration records will later be used to set prediction intervals; they cannot also supply analogue labels to the predictor being calibrated.

The 1,289 pairs are not 1,289 independent experiments: a composition can appear in several pairs. Counting distinct endpoints, systems and graph components makes the evidence base more honest. Analogue coverage is the fraction of test compositions with a usable training anchor. Here it is only about one fifth, so even an excellent analogue method might affect a minority of the full candidate pool.

The 1,099 in-window records show there is a useful retrospective selection population. They do not show that a model can identify it, that the materials meet transistor requirements or that the dataset represents all candidate chemistry. Likewise, strong overall regression could mostly reflect successful zero-gap predictions; later evaluation must separate target subsets.

## Decisions requiring researcher judgement

Review the proposed duplicate policy, whether the selected window is useful for the intended first-stage study, and whether sparse families should remain examples rather than quantitative claims. The initial review found close prior work on the same dataset. The project should therefore emphasise a controlled comparison and clear interpretation, with no unsupported novelty claim.

Keep delta learning conditional: sufficient pair counts allow a test, but do not establish predictive benefit. The next milestone should verify complete descriptor missingness and establish baselines on frozen roles. No decision should be made by choosing whichever later test result looks best.

## Interview questions to practise

1. Why can two identical compositions have different experimental band gaps?
2. How does a chemical-system split differ from a random split and an element holdout?
3. Why are pair counts not the same as independent sample counts?
4. Why retain zero labels and chemically unusual records?
5. What does a matched checksum establish, and what does it leave uncertain?
6. What would convince you that analogue assistance helps the full screening task?
7. Which parts replicate prior research, and what empirical comparison might this project add?
