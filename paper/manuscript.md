<!-- manuscript-001 title -->
# Learning beyond familiar chemistry

<!-- manuscript-002 subtitle -->
Chemical representation, cross-property generalisation and calibrated uncertainty in composition-based prediction of experimental band gaps and superconducting critical temperatures

<!-- manuscript-003 meta -->
Yusuf Sami <font color="#586774">· independent researcher</font>

<!-- manuscript-004 meta -->
Independent research manuscript · Version 2 · December 2026 · not peer reviewed

<!-- manuscript-005 h2 -->
### <b>Abstract</b>

<!-- manuscript-006 abstract -->
Composition-based models are widely used to estimate properties of inorganic materials, yet their accuracy is usually reported on data resembling the training chemistry, and their uncertainty is rarely calibrated for the decisions it informs. This study evaluates both for two experimental properties: reported electronic band gaps (4,604 records, 4,601 canonical compositions) and superconducting critical temperatures (21,263 measurements, 15,164 compositions). Every evaluation holds out whole chemical systems. After exploratory development, a pre-registered internal confirmation compared frozen procedures against the original method refit on identical data, across five chemical-system folds and three repeats. An ensemble adding chemically informed composition descriptors (charge-balance feasibility, valence-orbital occupation and ionic character) to elemental statistics lowered band-gap mean absolute error from 0.460 to 0.368 eV (20.0%; paired difference −0.092 eV, 95% CI [−0.113, −0.071]). It improved in 15 of 15 fold–repeat units, and in the fixed screening window error fell from 0.708 to 0.561 eV. The same descriptors added little for critical temperature. The confirmed Tc model reduced error from 12.09 to 10.76 K (11.1%), but was indistinguishable from a model given only elemental fractions. A Mondrian split-conformal procedure that calibrates predicted-zero and positive band gaps separately narrowed nominal-90% intervals from 1.971 to 1.512 eV at matched coverage (90.3% versus 90.7%), and raised screening-window coverage from 82.7% to 89.3%. Wide gaps remain underpredicted by about 0.86 eV, high critical temperatures by about 14 K, and extrapolation to unseen elements is unresolved. The confirmed procedures were rebuilt into hash-verified serving models with exact numerical parity in a local research instrument. The evidence supports property-specific representation design and decision-aware calibration, not universal descriptor superiority or prospective discovery.

<!-- manuscript-007 small -->
<b>Keywords</b>: materials informatics; band gap; superconducting critical temperature; chemical-system-grouped evaluation; composition descriptors; conformal prediction; reproducibility

<!-- manuscript-008 h1 -->
## 1. Introduction

<!-- manuscript-009 body -->
A screening campaign may combine elements that never appeared together in training. A composition-based model that predicts a band gap or a superconducting transition temperature must then carry chemical regularities beyond its training chemistry, and only if its users can tell how far to trust each estimate. Random train–test splits obscure the first requirement: equivalent and closely related compositions land on both sides of the split, so held-out error mostly measures interpolation within familiar chemical systems. Leave-cluster-out and extrapolation-aware protocols address this directly [5], and benchmark suites such as Matbench make the experimental band-gap task widely comparable [1, 2].

<!-- manuscript-010 body -->
Composition descriptors have a long history. Magpie statistics summarise tabulated elemental properties [3], and Matminer makes these and further featurisers reusable [4]. Whether a richer chemical representation improves generalisation to unseen chemical systems, and whether any improvement transfers between properties with different physical origins, is less often tested under a fixed protocol. Critical temperature is an instructive contrast: its data are dominated by a few chemical families and repeated measurements [6, 8], so element identity may matter more than a chemical summary.

<!-- manuscript-011 body -->
Uncertainty needs equal care. Conformal prediction offers finite-sample marginal coverage under exchangeability [9], but a single interval width for every material is a blunt instrument. Uncertainty is valuable for materials decisions [10], and predictive accuracy is not the same as discovery performance [11]. This study asks three questions with chemical-system-grouped evaluation throughout. (i) Does chemically informed representation improve prediction for unseen chemical systems? (ii) Do representation gains transfer from band gaps to critical temperature? (iii) Can prediction intervals be made sharper without losing coverage where decisions are made? The work extends an earlier investigation of the same data (Version 1), whose methods and historical results are preserved separately. A closely related analysis of chemistry shift on the same benchmark appeared recently [12]; it was not used for tuning. None of the component techniques is claimed as new; the contribution is controlled empirical evidence and its translation into a working instrument.

<!-- manuscript-012 h1 -->
## 2. Data and estimands

<!-- manuscript-013 body -->
<b>Band gaps.</b> The Matbench experimental band-gap task [1, 2] provides 4,604 reported gaps for 4,601 canonical compositions in 3,705 chemical systems. Reported zeros (about half the data) are retained as labels; a reported zero is not treated as verified metallicity. Formulas are canonicalised to exact atomic fractions, and equivalent compositions never cross a partition. Evaluation is composition-balanced, so each canonical composition carries equal total weight.

<!-- manuscript-014 body -->
<b>Critical temperatures.</b> The UCI superconductivity dataset [7] provides 21,263 reported measurements, grouped into 15,164 exact canonical compositions in 3,365 chemical systems. The target is each composition's median reported Tc, conditional on the material being a known superconductor; the model does not predict whether a material superconducts. The two datasets together contain 25,867 source records; their compositions and systems are counted separately and are not deduplicated across datasets.

<!-- manuscript-015 figure -->
![fig2_landscape](../research/manuscript_v2/figures/fig2_landscape.png)

<!-- manuscript-016 caption -->
<b>Figure 1.</b> Chemical landscape of the Version 2 training compositions in a display projection: the first two principal components of 126 robust-scaled elemental descriptors, fitted on training compositions only. Colour is the median reported property in each cell; cells describing fewer than 5 compositions are withheld. Band gaps (3,681 training compositions) occupy a broad, structured space; superconductors (12,132) form family-dominated ridges, with the cuprates carrying the highest temperatures. Proximity in this projection is a display aid, not a reliability score.

<!-- manuscript-017 h1 -->
## 3. Methods

<!-- manuscript-018 h2 -->
### 3.1 Representations

<!-- manuscript-019 body -->
Four descriptor sets were compared. <b>D0</b> contains 126 Magpie composition statistics (minimum, maximum, range, mean, mean absolute deviation and mode of 21 elemental properties), excluding properties that encode computed ground-state band gaps or similar target information. <b>D1</b> adds the 118 elemental fractions. <b>D2</b> adds 30 Matminer composition descriptors to D0: stoichiometric p-norms; s-, p-, d- and f-valence-electron counts and fractions; ionic properties, including whether any charge-balanced oxidation-state assignment exists and the maximum and mean ionic character; a band-centre estimate; atomic-orbital HOMO/LUMO characters and an orbital-gap heuristic; and the transition-metal fraction. The two electronic heuristics are labelled as such and were ablated. <b>D3</b> is D2 after a greedy, fit-set-only correlation filter that removes any feature with |r| > 0.98 to an earlier retained feature.

<!-- manuscript-020 h2 -->
### 3.2 Models and search

<!-- manuscript-021 body -->
Gradient-boosted trees (XGBoost [14], LightGBM [13] and CatBoost), random forests, extremely randomised trees and stacked or averaged ensembles were compared. Each family received a fixed 40-configuration random search with seeds fixed per fold, scored by composition-balanced MAE on an inner selection set that respected chemical systems. The final band-gap procedure, <b>E1a</b>, averages a LightGBM model on D3 and one on D2. Each member's prediction is clipped at zero before averaging, and reported zeros are retained in fitting. Missing descriptors (for elements without tabulated values) are imputed with fit-set medians, with missingness indicators. The selected Tc model is a single LightGBM model on D3.

<!-- manuscript-022 h2 -->
### 3.3 Evaluation design

<!-- manuscript-023 body -->
Development and confirmation used disjoint pools. The design pool (the earlier training and development data) supported exploratory Stage A model selection; finalists, thresholds and decision rules were then frozen. Stage B confirmed the finalists on the evaluation pool (1,674 band-gap compositions), re-partitioned into five chemical-system folds and repeated three times. The original Version 1 procedure was refit on identical data in every unit, so all comparisons are matched. Promotion required a Holm-adjusted one-sided paired bootstrap over chemical systems, non-inferiority on reported zeros, reported positives, the fixed screening window (0.8–2.5 eV, defined by the Version 1 predictions) and the farthest descriptor-distance tertile, and a minimum meaningful improvement of 0.010 eV. Every prediction file was hashed before scoring. The evaluation pool had been examined in earlier analyses; Stage B is therefore a pre-registered internal confirmation, not independent or external validation.

<!-- manuscript-024 figure -->
![fig1_design](../research/manuscript_v2/figures/fig1_design.png)

<!-- manuscript-025 caption -->
<b>Figure 2.</b> Study design. Whole chemical systems stay together in every partition. Stage A explores representations and models on the design pool; frozen finalists are confirmed in Stage B against the original procedure refit on identical data; the confirmed procedures are then rebuilt as serving models and calibrated on a held-out cohort.

<!-- manuscript-026 h2 -->
### 3.4 Prediction intervals

<!-- manuscript-027 body -->
All intervals are split-conformal [9]: a held-out calibration set provides absolute residuals, and the interval is [max(ŷ − q, 0), ŷ + q] for a residual quantile q. <b>U0</b> uses one quantile for every prediction. <b>U2</b> scales residuals by a learned difficulty estimate. <b>U4</b> is Mondrian: compositions predicted below 0.1 eV and those predicted at or above 0.1 eV are calibrated separately, using each composition's largest absolute residual and counting groups in unique compositions. Because the group is chosen by the prediction, not the label, U4 remains valid at inference. Coverage is marginal over compositions under exchangeability; it is not a probability for an individual material and is not guaranteed under chemistry shift.

<!-- manuscript-028 h2 -->
### 3.5 Metrics and statistical inference

<!-- manuscript-029 body -->
For a population of canonical compositions <i>c</i> = 1,…,<i>N</i>, each with <i>m</i><sub>c</sub> reported records, the composition-balanced mean absolute error weights every composition equally:

<!-- manuscript-030 eq -->
MAE<sub>cb</sub> = (1/<i>N</i>) Σ<sub>c</sub> (1/<i>m</i><sub>c</sub>) Σ<sub>r</sub> |ŷ<sub>c</sub> − <i>y</i><sub>cr</sub>|

<!-- manuscript-031 body -->
For Tc the target is the composition median, giving a composition-median MAE, with a measurement-weighted MAE reported alongside. Comparisons are paired: both procedures predict identical compositions in every unit, and the uncertainty of the difference Δ = MAE<sub>new</sub> − MAE<sub>V1</sub> is estimated by a block bootstrap that resamples whole chemical systems (2,000 replicates). One-sided Holm adjustment controls the family of finalists. Non-inferiority requires the upper 95% bound of Δ on each protected subgroup to lie below a pre-specified margin (0.020 eV for band gaps). For an interval procedure, coverage is the composition-weighted share of reported values in [<i>L</i>, <i>U</i>]; for U4 the half-width is the group-specific conformal quantile

<!-- manuscript-032 eq -->
<i>q</i><sub>g</sub> = Quantile<sub>ceil[(1−α)(<i>n</i><sub>g</sub>+1)]/<i>n</i><sub>g</sub></sub> { max<sub>r</sub> |ŷ<sub>c</sub> − <i>y</i><sub>cr</sub>| : <i>c</i> in calibration group <i>g</i> },   <i>g</i> = 1[ŷ <font name="STIX">≥</font> 0.1 eV]

<!-- manuscript-033 body -->
where <i>n</i><sub>g</sub> counts unique calibration compositions in group <i>g</i>. Taking each composition's largest residual makes compositions with conflicting records conservative.

<!-- manuscript-034 h2 -->
### 3.6 From procedures to serving models

<!-- manuscript-035 body -->
The confirmed procedures were rebuilt once for serving under a protocol frozen before fitting. Roles were assigned from identities alone (65% fit, 15% selection, 20% calibration; whole systems together). Configurations were selected on the selection set and refit on fit plus selection (3,681 band-gap and 12,132 Tc compositions). U4 quantiles were computed on 920 held-out band-gap compositions; at 90% the half-widths are 0.068 and 1.299 eV. No Tc interval is served, because no confirmed interval procedure is compatible with the selected Tc model. Native LightGBM text models, the exported preprocessing state and support arrays form a hash-verified bundle. All 22 of 22 construction checks passed, including byte-identical refits. The served predictions reproduce the evaluated pipelines with a maximum difference of 0.0 through the inference engine and the local HTTP interface (22 of 22 integration checks; Table 1). The served models were fitted on more data than any Stage B unit, so Stage B results describe the evaluated procedures, not a separately measured accuracy of the serving bundle.

<!-- manuscript-036 caption -->
<b>Table 1.</b> The Version 2 serving models and verification checks. Timings are local measurements on the development hardware.

<!-- manuscript-037 table -->
| Component | Version 2 serving bundle |
| --- | --- |
| Band-gap model | E1a: mean of individually clipped LightGBM-D3 (134 of 156 columns) and LightGBM-D2 (156 columns) |
| Tc model | LightGBM-D3 (211 of 274 columns); no interval |
| Training compositions | 3,681 band gap (fit + selection); 12,132 Tc |
| Band-gap fitting records | 3,683, of which 1,945 reported zero (retained) |
| U4 calibration | 920 held-out compositions; 90% half-widths 0.068 and 1.299 eV |
| Construction diagnostics | single calibration split: 0.340 eV and 8.01 K (sanity checks, not performance claims) |
| Verification | 22 of 22 construction checks; 22 of 22 native–engine–HTTP parity checks, maximum difference 0.0 |
| Local latency | 117 ms new composition; 5 ms repeat; 0.37 s for 128; 1.77 s for 1,000 (in-process) |

<!-- manuscript-038 h1 -->
## 4. Results

<!-- manuscript-039 h2 -->
### 4.1 Representation decides the band-gap result

<!-- manuscript-040 body -->
In exploratory Stage A development (Figure 3), tuning stronger learners on elemental statistics alone gave modest gains over the Version 1 method (0.526 to 0.501 eV design-pool MAE), and adding elemental fractions did not help further (0.510 eV). Adding the chemistry descriptors (D2) produced the decisive step, to 0.429 eV, and the D3/D2 average reached 0.424 eV. Removing the single charge-balance indicator from D2 raised error by +0.026 eV [0.011, 0.040] (95% CI), whereas removing the two electronic heuristics changed it by +0.009 eV [−0.002, 0.021]. Whether a charge-balanced compound can exist at all is thus among the most informative pieces of chemistry for a reported gap, consistent with its role in separating insulating ionic compounds from metallic and intermetallic phases. These are exploratory development results on the design pool; their purpose was model selection.

<!-- manuscript-041 figure -->
![fig3_representation](../research/manuscript_v2/figures/fig3_representation.png)

<!-- manuscript-042 caption -->
<b>Figure 3.</b> Representation ladders from exploratory Stage A development on the design pool (design-pool MAE). For band gaps the large step is the chemistry descriptors (D2); for critical temperature it is the elemental fractions (D1), and chemistry descriptors add little. Diamonds highlight selected contrasts. Dashed lines mark the refitted baseline; lower is better.

<!-- manuscript-043 h2 -->
### 4.2 Confirmation: band gaps beyond familiar chemistry

<!-- manuscript-044 body -->
Stage B confirmed the gain (Figure 4, Table 2). E1a lowered composition-balanced MAE from 0.460 to 0.368 eV, a 20.0% reduction (paired difference −0.092 eV, 95% CI [−0.113, −0.071]), and improved in 15 of 15 fold–repeat units (per-unit differences −0.125 to −0.060 eV). The gain held for reported positives (0.597 to 0.505 eV) and reported zeros (0.335 to 0.243 eV). It was largest where the Version 1 method struggled most: oxides (0.836 to 0.623 eV), halides (0.942 to 0.648 eV) and gaps above 3 eV (1.360 to 0.946 eV). In the fixed screening window, error fell from 0.708 to 0.561 eV (20.8%). Four D2-based finalists reached similar error; a strict analogue correction added on top of E1a changed overall error by only 0.005 eV, below the pre-registered meaningful threshold, and has no confirmed interval, so it was not adopted. On the Version 1 test set, consumed in earlier work and reported only as a descriptive anchor, the refit Version 1 method reproduced its historical 0.476 eV and E1a reached 0.3875 eV.

<!-- manuscript-045 figure -->
![fig4_band_gap](../research/manuscript_v2/figures/fig4_band_gap.png)

<!-- manuscript-046 caption -->
<b>Figure 4.</b> Stage B confirmation for band gaps: composition-balanced MAE for the Version 1 method refit on identical data (square) and E1a (circle), repeat-averaged over three repeats of five chemical-system folds; labels give the relative change. The inset shows the paired difference for each of five folds in each repeat (R1–R3): all 15 lie below zero. The farthest descriptor-distance tertile has lower error than the nearest because it is rich in reported zeros; distance in descriptor space is not a simple familiarity score.

<!-- manuscript-047 caption -->
<b>Table 2.</b> Band-gap Stage B composition-balanced MAE (eV) per repeat, matched comparison against the original method refit on identical data.

<!-- manuscript-048 table -->
| Population | Compositions | Version 1 method | E1a | Change |
| --- | --- | --- | --- | --- |
| All | 1,674 | 0.460 | 0.368 | −20.0% |
| Reported positive | 800 | 0.597 | 0.505 | −15.4% |
| Reported zero | 874 | 0.335 | 0.243 | −27.6% |
| Fixed screening window | 610 | 0.708 | 0.561 | −20.8% |
| Oxides | 391 | 0.836 | 0.623 | −25.5% |
| Halides | 141 | 0.942 | 0.648 | −31.2% |
| Wide gap (> 3 eV) | 148 | 1.360 | 0.946 | −30.5% |

<!-- manuscript-049 h2 -->
### 4.3 Elemental fractions explain much of the gain in Tc

<!-- manuscript-050 body -->
For critical temperature the representation story inverts (Figure 3). Elemental fractions carried the Stage A gain (8.78 to 8.10 K), and chemistry descriptors added essentially nothing (8.06 K). In Stage B the selected LightGBM-D3 model lowered composition-median MAE from 12.09 to 10.76 K (paired −1.34 K, 95% CI [−1.82, −0.82]), measurement-weighted MAE from 11.51 to 10.28 K and raised R² from 0.71 to 0.77, improving in 14 of 15 units (Figure 5). It was the only finalist to pass every non-inferiority test (Table 3). A fractions-only baseline, however, reached 10.72 K, and a post hoc comparison found no distinguishable difference (+0.03 K [−0.58, 0.64]). In this confirmation regime, where each unit trained on about 1,550 compositions, the gain over Version 1 comes mostly from knowing which elements are present. High temperatures remain hard: for compositions at 77 K and above the bias is −14.0 K (Version 1: −17.8 K), and 32% are underpredicted by more than 20 K.

<!-- manuscript-051 caption -->
<b>Table 3.</b> Tc Stage B, repeat-averaged (K); 3,033 compositions from the original Tc test pool. Bias is mean signed error.

<!-- manuscript-052 table -->
| Procedure | MAE | Weighted MAE | R² | MAE, Tc ≥ 77 K | Bias, Tc ≥ 77 K |
| --- | --- | --- | --- | --- | --- |
| Version 1 method | 12.09 | 11.51 | 0.71 | 19.16 | −17.8 |
| Fractions only | 10.72 | 10.26 | 0.76 | 15.47 | −13.4 |
| LightGBM-D2 | 10.85 | 10.38 | 0.76 | 15.81 | −13.5 |
| LightGBM-D3 (selected) | 10.76 | 10.28 | 0.77 | 16.16 | −14.0 |

<!-- manuscript-053 figure -->
![fig5_tc](../research/manuscript_v2/figures/fig5_tc.png)

<!-- manuscript-054 caption -->
<b>Figure 5.</b> Tc Stage B confirmation: composition-median MAE by temperature range and family for the Version 1 method, a fractions-only baseline and the selected LightGBM-D3 model. Error rises across temperature bands. The last three rows are composition-based family proxies, not verified structures.

<!-- manuscript-055 h2 -->
### 4.4 Sharper intervals where decisions are made

<!-- manuscript-056 body -->
At nominal 90%, the Version 1 constant-width intervals around the Version 1 method covered 90.3% of compositions with mean width 1.971 eV, but only 82.7% in the screening window (Figure 6, Table 4). Around E1a, U4 kept overall coverage at 90.7% while narrowing the mean width to 1.512 eV (difference −0.459 eV, 95% CI [−0.494, −0.424]). It restored near-nominal coverage of reported positives (91.2%) and of the screening window (89.3%; difference +0.066 [+0.043, +0.089]). The mechanism is simple: compositions predicted near zero are overwhelmingly reported zeros with small errors, so separating them lets every other prediction carry a width matched to its own errors. A learned-scale procedure (U2) was narrower still (1.400 eV) but undercovered positives (86.4%) and the window (85.8%). At 80% and 95%, U4 covered 81.5% and 95.5%. No procedure restored nominal coverage above 3 eV (U4: 75.5%).

<!-- manuscript-057 caption -->
<b>Table 4.</b> Nominal-90% band-gap intervals in Stage B: observed coverage / mean width (eV).

<!-- manuscript-058 table -->
| Procedure | All | Reported positive | Screening window | Gap > 3 eV |
| --- | --- | --- | --- | --- |
| Version 1 · constant | 90.3% / 1.97 | 88.8% / 2.40 | 82.7% / 2.52 | 58.3% / 2.58 |
| E1a · constant | 90.1% / 1.54 | 86.9% / 1.91 | 84.1% / 1.93 | 63.7% / 2.03 |
| E1a · learned scale | 89.8% / 1.40 | 86.4% / 2.01 | 85.8% / 1.99 | 84.0% / 3.66 |
| E1a-U4 (Version 2) | 90.7% / 1.51 | 91.2% / 2.38 | 89.3% / 2.40 | 75.5% / 2.59 |

<!-- manuscript-059 figure -->
![fig6_intervals](../research/manuscript_v2/figures/fig6_intervals.png)

<!-- manuscript-060 caption -->
<b>Figure 6.</b> Nominal 90% band-gap intervals. Left: mean width after clipping at zero. Right: empirical coverage (Stage B). Squares show the refitted baseline and circles show E1a-U4; the dashed line is nominal. Coverage is marginal over compositions, not a per-material probability.

<!-- manuscript-061 h2 -->
### 4.5 Screening and analogues

<!-- manuscript-062 body -->
Ranking compositions by the distance of their prediction from the centre of the 0.8–2.5 eV window, the share of reported-window materials among the top 50 rose from 0.680 for the Version 1 method to 0.767 for E1a (repeat range 0.70–0.82; random expectation 0.254), with fewer reported zeros selected (8.3 versus 6.3) (Figure 7). The repeat ranges overlap and no paired screening test was pre-specified, so no ranking superiority is claimed. In Version 1, a correction from the closest same-group substitution analogue helped where analogues existed but was too sparse to matter for the full population; on top of E1a its overall effect fell below the meaningful threshold. Version 2 therefore presents substitution relationships [15] descriptively and applies no correction.

<!-- manuscript-063 figure -->
![fig7_screening](../research/manuscript_v2/figures/fig7_screening.png)

<!-- manuscript-064 caption -->
<b>Figure 7.</b> Retrospective screening of the Stage B pool: precision among the top 50 compositions ranked by closeness to the 0.8–2.5 eV window centre, mean over repeats with repeat range; the dashed line is random selection. Descriptive.

<!-- manuscript-065 h2 -->
### 4.6 Where prediction still fails

<!-- manuscript-066 body -->
Two failure modes persist. Reported gaps above 3 eV are underpredicted by 0.86 eV on average and undercovered, and high-Tc superconductors are underpredicted. Element shift is the larger problem. In descriptive single-repeat element holdouts, removing oxygen from every training role raised error on held-out oxides to 1.55 eV for the Version 1 method and 1.26 eV for E1a, roughly three times the confirmation-pool error; with sulfur held out, E1a (0.851 eV) was worse than the Version 1 method (0.827 eV). Chemistry-aware descriptors help most when the relevant elements have been seen; they do not make element extrapolation reliable.

<!-- manuscript-067 figure -->
![fig8_holdouts](../research/manuscript_v2/figures/fig8_holdouts.png)

<!-- manuscript-068 caption -->
<b>Figure 8.</b> Element holdouts. Each row excludes one element from every training role. The right column gives E1a minus baseline MAE in eV; negative values favour E1a. Results are descriptive, from one repeat. The sulfur holdout reverses the overall improvement.

<!-- manuscript-069 h1 -->
## 5. Discussion

<!-- manuscript-070 body -->
The central result is that representation matters, but not in the same way for every property. For band gaps, explicit chemistry (whether charge balance is possible, how valence electrons are distributed across orbitals, how ionic bonds would be) improved prediction for unseen chemical systems by about a fifth. The gain appeared in every test unit and was largest for oxides, halides and wide gaps. These are exactly the materials where bonding character, rather than mere elemental averages, determines whether a gap opens. For critical temperature, the same descriptors were redundant once element identity was known. Superconductivity data are organised by family (cuprates, iron-based and conventional superconductors), and a model that recognises the family from its elements captures most of the learnable signal. The practical lesson is that descriptor design should be justified per property and confirmed under grouped evaluation, not assumed to transfer.

<!-- manuscript-071 body -->
The uncertainty result is similarly specific. A constant interval width spends its coverage uniformly. Because about half the reported gaps are zero and predicted well, uniform calibration over-covers easy compositions and under-covers the positive gaps that matter for device screening. Splitting calibration by the predicted value is a minimal, inference-safe change that moved coverage to where decisions are made. It does not make intervals conditional guarantees, and it does not fix the wide-gap regime, where the point predictions themselves are biased.

<!-- manuscript-072 body -->
Finally, the study treats the research procedures and the instrument as one system. The confirmed procedures were rebuilt under a frozen protocol, verified to reproduce the evaluated pipelines exactly, and served locally with explicit provenance. On the development hardware a new composition takes about 117 ms, a repeated one 5 ms, a 128-composition batch 0.37 s and a 1,000-composition in-process batch 1.77 s (local timings, not guarantees). The instrument preserves every Version 1 prediction as a labelled historical record and separates live inference from frozen evaluation, so a user cannot mistake one for the other.

<!-- manuscript-073 h1 -->
## 6. Limitations

<!-- manuscript-074 body -->
Predictions use composition only: structure, phase, pressure, defects and processing are not inputs, and no phase-specific prediction is made. Reported zero gaps are labels, not verified metallicity. Tc predictions are conditional on superconductivity and cannot detect it; the served Tc model has no confirmed interval. All confirmation is internal and on previously examined data; no independent external or temporally separated validation has been performed. Stage B results describe evaluated procedures, and the accuracy of the serving bundle beyond single-split construction diagnostics (0.340 eV and 8.01 K) is not separately measured. Wide gaps and high Tc are underpredicted, element extrapolation is unresolved, the Tc model is not distinguishable from a fractions-only baseline, and screening results are retrospective and descriptive rather than prospective discovery. Upstream data, model and service redistribution rights remain unresolved; restricted records and models are not distributed.

<!-- manuscript-075 h1 -->
## 7. Conclusions

<!-- manuscript-076 body -->
Under chemical-system-grouped, pre-registered internal confirmation, chemically informed composition descriptors reduced band-gap error by about a fifth for unseen chemical systems (0.460 to 0.368 eV), consistently across all test units and the hardest subgroups. For superconducting critical temperature, the selected model did not clearly outperform elemental fractions alone. Calibrating predicted-zero and positive band gaps separately produced intervals about 23% narrower at matched coverage, with near-nominal coverage in the screening window. The procedures now run as verified serving models in a local research instrument. The next steps are independent external data, structure-aware representations where phases are known, and methods for unseen elements, wide gaps and high temperatures.

<!-- manuscript-077 h1 -->
## Data, code and reproducibility

<!-- manuscript-078 body -->
Analyses use the Matbench experimental band-gap task and the UCI Superconductivity Data. Code, frozen protocols, configurations, aggregate result tables, figure sources and verification receipts are maintained in the project repository; record-level data, predictions and fitted models are kept local because upstream redistribution rights are unresolved. The figures and principal estimates are generated from aggregate tables. Supplementary Tables S1–S9 link estimates to procedures and source files.

<!-- manuscript-079 h1 -->
## Contributions and use of AI assistance

<!-- manuscript-080 body -->
The researcher defined the scientific questions, scope, safeguards and interpretation goals, and approved each protocol, decision and stopping point. Version 1 computational workflows were implemented with Codex, with staged ChatGPT-assisted reviews reported by the researcher. The Version 2 investigation reported here, the serving construction, the application integration and the drafting and typesetting of this manuscript were carried out with Claude Code (Anthropic) under the researcher's direction. These statements do not establish that the researcher manually implemented every component. Authorship, final wording and responsibility require researcher review before any submission or dissemination. No supervisor, affiliation, endorsement, peer review or acceptance is claimed.

<!-- manuscript-081 h1 -->
## References

<!-- manuscript-082 ref -->
[1] Zhuo, Y., Mansouri Tehrani, A. and Brgoch, J. Predicting the Band Gaps of Inorganic Solids by Machine Learning. <i>The Journal of Physical Chemistry Letters</i> 9, 1668–1673 (2018). doi:10.1021/acs.jpclett.8b00124.

<!-- manuscript-083 ref -->
[2] Dunn, A. et al. Benchmarking materials property prediction methods: the Matbench test set and Automatminer reference algorithm. <i>npj Computational Materials</i> 6, 138 (2020). doi:10.1038/s41524-020-00406-3.

<!-- manuscript-084 ref -->
[3] Ward, L., Agrawal, A., Choudhary, A. and Wolverton, C. A general-purpose machine learning framework for predicting properties of inorganic materials. <i>npj Computational Materials</i> 2, 16028 (2016). doi:10.1038/npjcompumats.2016.28.

<!-- manuscript-085 ref -->
[4] Ward, L. et al. Matminer: An open source toolkit for materials data mining. <i>Computational Materials Science</i> 152, 60–69 (2018). doi:10.1016/j.commatsci.2018.05.018.

<!-- manuscript-086 ref -->
[5] Meredig, B. et al. Can machine learning identify the next high-temperature superconductor? Examining extrapolation performance for materials discovery. <i>Molecular Systems Design &amp; Engineering</i> 3, 819–825 (2018). doi:10.1039/c8me00012c.

<!-- manuscript-087 ref -->
[6] Hamidieh, K. A data-driven statistical model for predicting the critical temperature of a superconductor. <i>Computational Materials Science</i> 154, 346–354 (2018). doi:10.1016/j.commatsci.2018.07.052.

<!-- manuscript-088 ref -->
[7] Hamidieh, K. Superconductivty Data. <i>UCI Machine Learning Repository</i> (2018). doi:10.24432/C53P47.

<!-- manuscript-089 ref -->
[8] Stanev, V. et al. Machine learning modeling of superconducting critical temperature. <i>npj Computational Materials</i> 4, 29 (2018). doi:10.1038/s41524-018-0085-8.

<!-- manuscript-090 ref -->
[9] Angelopoulos, A. N. and Bates, S. Conformal Prediction: A Gentle Introduction. <i>Foundations and Trends® in Machine Learning</i> 16, 494–591 (2023). doi:10.1561/2200000101.

<!-- manuscript-091 ref -->
[10] Ling, J. et al. High-Dimensional Materials and Process Optimization Using Data-Driven Experimental Design with Well-Calibrated Uncertainty Estimates. <i>Integrating Materials and Manufacturing Innovation</i> 6, 207–217 (2017). doi:10.1007/s40192-017-0098-z.

<!-- manuscript-092 ref -->
[11] Borg, C. K. H. et al. Quantifying the performance of machine learning models in materials discovery. <i>Digital Discovery</i> 2, 327–338 (2023). doi:10.1039/d2dd00113f.

<!-- manuscript-093 ref -->
[12] Chen, H. and Ye, T. T. A controlled framework for chemistry-shift evaluation in descriptor-based materials screening. <i>Computational Materials Science</i> 274, 115027 (2026). doi:10.1016/j.commatsci.2026.115027.

<!-- manuscript-094 ref -->
[13] Ke, G. et al. LightGBM: a highly efficient gradient boosting decision tree. <i>Advances in Neural Information Processing Systems</i> 30, 3146–3154 (2017).

<!-- manuscript-095 ref -->
[14] Chen, T. and Guestrin, C. XGBoost: a scalable tree boosting system. <i>Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining</i>, 785–794 (2016). doi:10.1145/2939672.2939785.

<!-- manuscript-096 ref -->
[15] Yang, L. and Ceder, G. Data-mined similarity function between material compositions. <i>Physical Review B</i> 88, 224107 (2013). doi:10.1103/physrevb.88.224107.
