# M10B.1 methodological literature review — improving band-gap prediction and intervals

6 December 2026. This is part of the [M10B.1 scientific audit](MILESTONE_10B1_SCIENTIFIC_AUDIT.md).

## How the sources were checked

**Primary literature.** Each paper's bibliographic metadata was checked against Crossref, arXiv or the NeurIPS proceedings on 6 December 2026; keys refer to `references.bib`. Full texts were **not** re-read for this review. Statements about a paper therefore stay at the level of its title, abstract or well-established method description. Paper-specific numbers are cited only where an official record was inspected directly.

**Official documentation.** Read directly:

* the Matbench `matbench_expt_gap` leaderboard and dataset description;
* the Matbench submission `info.json` files for the methods named below;
* the GitHub metadata and code of CrabNet, aviary (Roost) and MODNet;
* PyPI package metadata.

**Evidence labels.** **[D]** = demonstrated on this project's data, either in Version 1 or in this audit. **[L]** = reported in the literature or official records. **[H]** = hypothesis for this dataset.

## 1. The benchmark context and why it is not our target

The official Matbench leaderboard for this exact 4,604-row dataset uses **random five-fold composition cross-validation**, not chemical-system grouping [L] (`matbench_expt_gap_leaderboard`; the RudraNet submission documents `KFold(shuffle=True, random_state=18012019)`).

Mean MAE (eV) on those folds:

| Method | Mean MAE (eV) |
| --- | ---: |
| XStack | 0.2773 |
| Darwin (LLM) | 0.2865 |
| TabPFN-HYD-Universal-FT | 0.3171 |
| Ax/SAASBO CrabNet | 0.3310 |
| MODNet v0.1.12 | 0.3327 |
| CrabNet | 0.3463 |
| AlchemBERT | 0.3746 |
| AMMExpress | 0.4161 |
| Composition hurdle CatBoost | 0.4419 |
| RF-SCM/Magpie | 0.4461 |
| Dummy | 1.1435 |

**The dataset is pre-filtered.** The Matbench description states that compositions whose reports spanned more than 0.1 eV were **removed**, and the remaining compositions take the report closest to the mean [L]. This hides measurement disagreement (§3 of the audit).

**These scores do not transfer to our setting**, for four reasons:

1. Random folds put compositions from the same chemical system in both training and test, so they measure interpolation. Our objective is unseen chemical systems.
2. Version 1's system-grouped Magpie XGBoost scored 0.4757 eV on unseen systems [D], close to RF-SCM/Magpie's random-fold 0.4461 eV [L]. The populations differ, so this is not a comparison.
3. The relative gap between XStack and RF/Magpie (−38%) is the best available evidence of what model and descriptor improvements can achieve [L]. How much survives system grouping is unknown [H].
4. LLM-based entries (Darwin, AlchemBERT, gptchem) were trained on scientific text that may contain the reported gaps of benchmark compounds. They also need external or cloud resources. They are unsuitable here (§9).

## 2. Optimised gradient boosting, CatBoost, LightGBM and ExtraTrees

| | |
| --- | --- |
| **Sources** | `chen2016xgboost`, `ke2017lightgbm`, `prokhorenkova2018catboost`, `geurts2006`, `grinsztajn2022` |
| **Evidence** | Version 1 boosting beat random forest, kNN and ridge on development (0.489 vs 0.509, 0.582 and 0.719 eV) [D]. O0 used a two-point grid (depth 3/6) with fixed learning rate, trees and loss [D]. XStack's leading entry combines Optuna-tuned LightGBM, XGBoost, CatBoost and extra trees [L]. Grinsztajn et al. report that tree ensembles remain strong on medium-sized tabular data [L] |
| **Fit to our data** | Excellent: 4.6k rows, 126–~300 features, CPU-only, around 1 s per XGBoost fit [D]. Absolute-error and Huber objectives target the MAE metric and the zero mass directly [H] |
| **Risks** | Selection optimism, controlled by nested inner selection and a fixed 40-configuration budget. Tuning on random splits would overfit system-level structure, so all selection here is system-grouped |
| **Verdict** | **Tier 1, highest priority.** Cheap, and directly addresses the under-tuned baseline. Expected gain is modest but likely [H] |

## 3. Alternative chemical descriptors and representations

| | |
| --- | --- |
| **Sources** | `ward2016` (Magpie), `ward2018` (Matminer), `zhuo2018`, XStack submission |
| **Evidence** | Magpie-safe beat fractions by 0.132 eV on the protected test [D]. Combined fractions + Magpie gave a further −0.016 eV with an interval excluding zero (secondary) [D]. XStack's broad label-free Matminer set adds Stoichiometry, ValenceOrbital, IonProperty, BandCenter, AtomicOrbitals and other blocks, plus Oliynyk statistics [L]. This audit finds that the Np- and Nd-valence statistics alone carry 31% of O0's gain [D] |
| **Fit to our data** | Good. Every block is composition-only and label-free [L] |
| **Risks** | Target adjacency. GSbandgap is already excluded. Heuristic gap-like quantities (BandCenter, AtomicOrbitals `gap_AO`) are elemental, not compound labels: allowed but separately labelled and ablated. Feature count rises relative to n; handled by inner-fit-only selection |
| **Verdict** | **Tier 1.** A broad, audited descriptor set with the best tuned learner (protocol F1, D2/D3) |

## 4. Feature selection

| | |
| --- | --- |
| **Sources** | `debreuck2021` (MODNet's relevance–redundancy selection), `varma2006` |
| **Evidence** | No missing or constant Magpie-safe features; 11 pairs with \|r\| > 0.98; O0 uses 98 of 126 [D] |
| **Fit to our data** | Mainly useful with the broad D2 set |
| **Risks** | Any target-based selection must sit inside inner fit, otherwise it leaks. Version 1 deliberately avoided full-data statistical filtering [D] |
| **Verdict** | **Tier 1, as a pipeline component** (D3), not a separate study |

## 5. Two-stage zero / positive-gap (hurdle) prediction

| | |
| --- | --- |
| **Sources** | `zhuo2018` (composition-based support-vector classification, then non-metal regression [L]); `cragg1971` (two-part models for limited dependent variables [L]); Matbench "Composition hurdle CatBoost" |
| **Evidence: the problem** | Zeros cause 40% of design-pool OOF error, and 41% of zeros are predicted above 0.1 eV [D]. 21% of predicted-window compositions are reported zeros, with MAE 1.36 eV, causing 38% of window error [D]. The positive prediction-on-label slope is 0.60 [D]. Regression output separates zero from positive with AUC 0.90 [D] |
| **Evidence: the solution** | The Matbench hurdle submission (one fixed configuration, averaged with a direct regressor) scored 0.4419 eV on random folds, essentially the same as RF/Magpie (0.4461) [L]. A hurdle alone has not been shown to give large overall gains [L] |
| **Fit to our data** | Strong for operational and window error and for informative intervals [H]. Overall MAE gains are uncertain [H] |
| **Risks** | Hard thresholds trade zero error against positive error. A reported zero is not a confirmed metal, so the classifier learns *reported-zero* labels. τ must be chosen on inner selection |
| **Verdict** | **Tier 1, high priority for screening and intervals.** Judged on operational error and conditional coverage, not overall MAE alone |

## 6. MODNet

| | |
| --- | --- |
| **Sources** | `debreuck2021`, `debreuck2021benchmark`, `modnet_repo` |
| **Evidence** | v0.1.12 scores 0.3327 eV on random Matbench folds, using all compatible Matminer features, relevance–redundancy selection and nested grid hyperparameter search [L]. Designed for limited datasets [L] |
| **Fit to our data** | Plausible. The size is right |
| **Risks** | PyPI 0.4.5 pins TensorFlow 2.10–2.15, pandas ≤ 1.5 and scikit-learn ~1.3, so it needs an isolated environment [D, PyPI]. Default Matminer feature sets must be audited for GSbandgap-type statistics. Disk space is limited (11 GiB free) [D] |
| **Verdict** | **Tier 2**, gated behind Tier 1. Within its random-split evidence its advantage over XStack-style trees is not evident [L] |

## 7. CrabNet and Roost

| | |
| --- | --- |
| **Sources** | `wang2021crabnet`, `goodall2020`, `crabnet_repo`, `aviary_repo`, `jha2018elemnet` |
| **Evidence** | CrabNet scores 0.3463 eV on random folds (0.3310 with Ax/SAASBO tuning) [L]. Roost is not on this leaderboard. The aviary implementation is MIT-licensed, maintained (pushed October 2026), and needs Python ≥ 3.10 and torch ≥ 2.3 [D, repo] |
| **Embeddings** | Roost's default element embedding is `matscholar200`, a text-mined NLP embedding (`tshitoyan2019` lineage). Alternatives are `onehot112`, `cgcnn92` and `megnet16` [D, repo]. CrabNet's publication repository includes mat2vec-based featurisation [D, repo] |
| **Fit to our data** | Attention and message-passing composition networks can learn element interactions without hand-crafted descriptors [L]. Data-hungrier than trees, so gains on 4.6k labels with system-grouped evaluation are uncertain [H] |
| **Risks** | Text-mined embeddings may encode reported compound gaps: primary runs use one-hot, CGCNN or MEGNet embeddings. CrabNet 2.0.8 needs Python < 3.11, so it requires an isolated Python 3.10 environment or a cited reimplementation. Roost fits the Python 3.11 stack. Training runs on CPU or MPS (8-core M2 GPU) with seed variance, so 3 seeds are needed |
| **Verdict** | **Tier 2.** Roost (aviary) is preferred to the CrabNet package because the environment is simpler, with one CrabNet-type arm if budget allows |

## 8. Composition-based pretrained representations

| | |
| --- | --- |
| **Sources** | `jha2019transfer`, `chen2019megnet`, `chen2021multifidelity`, `tshitoyan2019` |
| **Evidence** | Deep transfer learning from large computed datasets to experimental properties is reported to improve accuracy [L]. MEGNet16 element embeddings were learned from computed formation energies of about 69,000 Materials Project materials, according to the aviary documentation [D, repo]. They are a cheap, *computed-data-derived* representation that is not band-gap-adjacent |
| **Fit to our data** | MEGNet16 and CGCNN92 can be appended to tree inputs as weighted-mean, min and max statistics at negligible cost [H]. Full transfer from computed band gaps is multi-fidelity learning (§12) and needs external computed data |
| **Risks** | Text-mined embeddings (mat2vec, matscholar): leakage, so sensitivity only. LLM and text models: excluded |
| **Verdict** | **Tier 1b:** MEGNet16 and CGCNN92 statistics as a descriptor arm. Computed-gap transfer is deferred to a data-extension milestone |

## 9. TabPFN and large-language-model approaches

| | |
| --- | --- |
| **Evidence** | A TabPFN-based submission reached 0.3171 eV on random folds [L]. LLM submissions (Darwin 0.2865, AlchemBERT 0.3746) [L] |
| **Assessment** | **TabPFN:** pretrained on synthetic tabular priors rather than materials text, so the text-leakage concern does not apply. Its weights and licence terms and their CPU feasibility were **not verified**, so it is listed as a candidate needing researcher approval. **LLMs:** excluded, because of possible exposure of training text to reported gaps, external services and unverifiable provenance |

## 10. Diverse model ensembles and stacking

| | |
| --- | --- |
| **Sources** | XStack submission; `palmer2022` |
| **Evidence** | XStack, a cross-fitted, simplex-weighted stack of composition experts (tuned GBMs, extra trees, kernel ridge, kNN, MLP), leads the leaderboard on random folds [L]. Its reported cost is 27.6 h of CPU wall time over 20 task-folds across four tasks, on an i7-14650HX [L]. Version 1's bootstrap ensemble of a *single* learner did not improve point accuracy (0.4897 vs 0.4757) [D] |
| **Fit to our data** | Diversity of *model families*, not bootstrap replicates, is what matters [H]. Stacking weights must be cross-fitted on inner-fit OOF predictions, not on outer tests |
| **Verdict** | **Tier 1 (tree families), extended to Tier 2 members if they qualify.** A bounded XStack-like stack is the most evidence-supported route to a *material* point gain [H] |

## 11. Chemically informed residual correction

| | |
| --- | --- |
| **Sources** | `ramakrishnan2015` (Δ-learning); Version 1 M4/M5 |
| **Evidence** | Strict same-group correction lowered eligible MAE from 0.4876 to 0.4221 eV, with all block intervals below zero. Availability is only 22%, so the full-pool effect is −3% [D]. 58% of eligible queries improve and 35% worsen [D]. Generic neighbours selected α = 0 [D]. Delta learning failed its support gate (195/192 pairs < 200) [D] |
| **Verdict** | **Tier 1 add-on (A1)** on the best new base, with α reselected on inner selection. Expected impact is bounded by coverage. Do not expect it to fix the main error modes [H] |

## 12. Quantile regression and conformal methods

| | |
| --- | --- |
| **Sources** | `lei2018`, `barber2021`, `papadopoulos2011`, `romano2019cqr`, `angelopoulos2023`, `tran2020`, `varivoda2023`, `palmer2022`, `jacobs2024` |
| **Evidence: Version 1** | Constant split conformal gives 90.66% marginal but 83.96% operational coverage, ranging from 98.2% to 80.2% by predicted bin [D]. Ensemble-SD scaling evened coverage by bin (84–96%) and reduced mean width to 1.80 eV, but was rejected under the M4 development criteria [D] |
| **Evidence: this audit, on width** | On design-pool OOF errors, bin-wise quantiles do **not** narrow intervals: mean clipped width is 1.97 vs 1.91 eV for one global quantile, in-sample [D]. Low-prediction intervals are already clipped at 0, and correct window coverage needs **wider** window intervals (3.02 vs 2.47 eV) [D]. Adaptive conformal mainly *redistributes* width to restore conditional coverage. Narrower useful intervals need lower point error, especially the zero-in-window error [D/H] |
| **Zero-inflated prediction sets** | A hurdle classifier and a positive-part CQR can form sets of the form {0} ∪ [a, b], splitting α between the parts. These can be far more informative than one contiguous interval covering both 0 and a positive gap [H]. Width must then be reported as the Lebesgue length plus a zero-inclusion indicator, with care in comparisons with contiguous intervals |
| **Not applicable** | Online adaptive conformal inference assumes sequential data |
| **Verdict** | **Tier 1:** U0–U5, judged at matched coverage. Width reduction is expected mainly from better point models and zero-aware sets, not from adaptive scaling alone |

## 13. Structure-aware and multi-fidelity learning

| | |
| --- | --- |
| **Sources** | `xie2018cgcnn`, `chen2019megnet`, `choudhary2021alignn`, `pilania2017`, `chen2021multifidelity`, `omee2024`, `li2023robustness` |
| **Evidence** | Structure-based graph networks perform well on large *computed* datasets [L]. Matbench's benchmark paper notes crystal-graph methods appear to outperform traditional ML at roughly ≥ 10⁴ samples [L, `dunn2020`]. Multi-fidelity learning that combines low-fidelity computed gaps with scarce experimental gaps is an established approach [L]. OOD and robustness studies examine degradation under distribution shift [L] |
| **Fit to our data** | Not currently feasible. The benchmark has no structures or phase metadata. COD structures have no sample or phase linkage (M8D/M8E). Multi-fidelity needs a computed-gap corpus, polymorph policy, terms review and a separately labelled arm |
| **Verdict** | **Deferred** to a data-extension milestone (audit §4). It may well be the largest long-term lever, but it is not achievable without new data [H] |

## 14. Generalisation and evaluation methodology

**Sources:** `meredig2018`, `kauwe2020`, `xiong2020`, `roberts2017`, `varma2006`, `wang2021bestpractice`, `chen2026`, `borg2023`.

**What they support:**

* Grouped or clustered and forward cross-validation expose extrapolation failures that random splits hide.
* Model selection must happen inside the training data.
* Discovery-relevant metrics differ from overall MAE.

**What Version 1 showed [D]:** system grouping, the element holdouts (the oxygen exclusion more than doubled MAE) and negative distance–error correlations.

**Verdict:** this motivates the M10B protocol design: nested system grouping, a matched original baseline, and fixed and model-specific screening populations.

## 15. Priority summary

| Priority | Method | Main target | Cost | Confidence of benefit |
| --- | --- | --- | --- | --- |
| 1 | Tuned GBMs (XGBoost / LightGBM / CatBoost) with MAE and Huber losses | Overall and positive MAE | Low | Moderate |
| 1 | Hurdle (zero classifier + positive regressor) | Window error, zeros, intervals | Low | Moderate–high for operational targets |
| 1 | Broad audited descriptors + MEGNet16/CGCNN92 statistics | Overall MAE, shift | Low | Moderate |
| 1 | Cross-fitted multi-family stack | Overall MAE | Low–moderate | Moderate (best leaderboard evidence) |
| 1 | CQR, normalised, Mondrian and zero-inflated conformal sets | Conditional coverage, informativeness | Low | Moderate for coverage; width depends on the point model |
| 2 | Roost (one-hot, MEGNet or CGCNN embeddings), MODNet, CrabNet-type | Overall MAE | High (isolated environments, hours) | Low–moderate under grouping |
| 2† | TabPFN | Overall MAE | Moderate | Unknown; terms unverified |
| — | Strict analogue correction on the new base | Eligible subset | Low | Small full-pool effect |
| Deferred | Multi-fidelity, structure-aware, external experimental data | Potentially large | High plus curation | Data-limited |
| Excluded | LLM and text-mined-embedding primaries | — | — | Leakage risk |

† Only after researcher approval of weights and licence terms.
