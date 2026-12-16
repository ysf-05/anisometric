<!-- brief-001 h1 -->
## Prediction

<!-- brief-002 text -->
Learning beyond

<!-- brief-003 text -->
familiar chemistry.

<!-- brief-004 text -->
20.0%

<!-- brief-005 text -->
LOWER BAND-GAP ERROR

<!-- brief-006 text -->
IN GROUPED TESTS

<!-- brief-007 paragraph -->
Can a model estimate a material’s band gap from its formula when it has never seen that combination of elements? We kept entire chemical systems out of training and compared two methods on the same compositions.

<!-- brief-008 rule -->
---

<!-- brief-009 text -->
01   /   BAND-GAP ERROR BY POPULATION

<!-- brief-010 text -->
1,674 COMPOSITIONS   /   5 FOLDS × 3 REPEATS

<!-- brief-011 plate -->
![fig4_band_gap](../research/manuscript_v2/figures/fig4_band_gap.png)

<!-- brief-012 paragraph -->
Left: mean absolute error (MAE), weighted equally by composition. Lower is better. Percentages show relative changes. Right: each dot is one fold in one repeat. A negative difference favours E1a. The repeats reuse compositions.

<!-- brief-013 rule -->
---

<!-- brief-014 text -->
Where the gain appears

<!-- brief-015 paragraph -->
The refitted baseline averaged 0.460 eV of error. The E1a ensemble, which adds chemistry descriptors, averaged 0.368 eV. The paired difference was −0.092 eV (95% chemical-system bootstrap interval [−0.113, −0.071] eV).

<!-- brief-016 text -->
Where it breaks down

<!-- brief-017 paragraph -->
The improvement did not eliminate bias. For reported gaps above 3 eV, predictions were too low by 0.86 eV on average. Removing an element entirely from training was harder: when sulfur was held out, E1a performed worse than the baseline.

<!-- brief-018 paragraph -->
Source: Matbench experimental gaps (Zhuo et al., 2018), 4,604 records. The evaluation is internal and uses previously examined data. It measures the procedures, not the final refitted models or prospective discovery.

<!-- brief-019 h1 -->
## Uncertainty

<!-- brief-020 text -->
Narrower intervals, uneven coverage.

<!-- brief-021 paragraph -->
At a nominal 90% level, separating near-zero predictions from the rest narrowed the average band-gap interval from 1.971 to 1.512 eV. Overall coverage stayed close to target, but that average hides a shortfall for wide gaps.

<!-- brief-022 rule -->
---

<!-- brief-023 text -->
02   /   BAND-GAP INTERVALS

<!-- brief-024 text -->
DASHED LINE   /   90% TARGET

<!-- brief-025 plate -->
![fig6_intervals](../research/manuscript_v2/figures/fig6_intervals.png)

<!-- brief-026 paragraph -->
In the fixed 0.8–2.5 eV screening window, coverage rose from 82.7% to 89.3%. For gaps above 3 eV it reached only 75.5%. Coverage describes groups of compositions, not a probability for an individual material.

<!-- brief-027 rule -->
---

<!-- brief-028 text -->
03   /   SUPERCONDUCTING CRITICAL TEMPERATURE

<!-- brief-029 text -->
12.09 K

<!-- brief-030 text -->
Refitted baseline

<!-- brief-031 text -->
10.76 K

<!-- brief-032 text -->
Selected model

<!-- brief-033 text -->
10.72 K

<!-- brief-034 text -->
Element fractions only

<!-- brief-035 paragraph -->
Mean absolute error on 3,033 held-out compositions from the UCI Superconductivity Data (Hamidieh, 2018). In a post hoc comparison, the difference from elemental fractions alone was inconclusive (+0.03 K [−0.58, 0.64], with a 95% interval). The model estimates temperature for known superconductors; it does not identify new ones or supply a calibrated interval.

<!-- brief-036 rule -->
---

<!-- brief-037 text -->
What the formula leaves out

<!-- brief-038 paragraph -->
A formula does not specify crystal structure, phase or measurement conditions. Treat a prediction as a screening aid and check the experimental context. The accompanying paper and supplement report the full methods, data sources and sensitivity analyses.
