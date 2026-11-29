# Secondary dataset: provenance, licence and scientific population

29 November 2026. Dataset: **Superconductivty Data**, UCI repository 464, Kam Hamidieh(2018), DOI[10.24432/C53P47](https://doi.org/10.24432/C53P47). The misspelling is retained in the formal dataset citation. Primary source: [official UCI entry](https://archive.ics.uci.edu/dataset/464/superconductivty+data). The associated paper is Hamidieh, *A data-driven statistical model for predicting the critical temperature of a superconductor*, *Computational Materials Science*154,346–354(2018), DOI[10.1016/j.commatsci.2018.07.052](https://doi.org/10.1016/j.commatsci.2018.07.052). Crossref metadata and the [author preprint](https://arxiv.org/html/1803.10260) were inspected; direct Elsevier access returned 403.

## Immutable acquisition and schema

Downloaded directly from [UCI's archive endpoint](https://archive.ics.uci.edu/static/public/464/superconductivty%2Bdata.zip), retrieved at 2026-11-29T16:45:56.594411+00:00. Raw archive and extracted bytes are retained locally, without in-place edits:

| File | SHA-256 | Actual schema |
| --- | --- | --- |
| Archive | `87f4490d73390ff94ee01dbf0d7d32abc80b22f2c803d471765cfc46a9f6371e` | Exactly two CSV members |
| `unique_m.csv` | `b68ae6b55ea8581eff8b1ffba073a899db7e2d2f7f3b781bb0802f643f51e5f7` | 21,263×88;86 elemental-amount columns H–Rn, `critical_temp`, `material` |
| `train.csv` | `4dfb6e3a1f6ffd969e5a5e42f093c4800d1e2a6c8b1e309f8fcd9f23d86952f3` | 21,263×82;81 precomputed features plus target |

Source row positions and deterministic `uci-sc-` IDs remain unchanged. The target sequence in the two files agrees exactly. Every formula's normalised elemental amounts agrees with its amount columns within 1e-10. This target/alignment check does not independently prove the semantic construction of every precomputed feature. No precomputed UCI descriptors are used; all fraction/Magpie-safe features are generated with the existing pinned chemistry infrastructure.

The exact-decimal identity wrapper and original canonicalisation agree on all actual equivalence groups. The wrapper additionally retains arbitrarily fine declared decimal differences rather than merging them by a tolerance. Formula-unit multiples are grouped. All 21,263 records parse and have finite positive targets. There are 15,164 exact canonical compositions, 3,365 chemical systems and 77 represented elements. The complete audit, distributions, conflict spread, family proxies, source lineage and role manifests are saved in the superconductivity namespace; record-level files remain local.

## Experimental provenance and sampling limitation

Hamidieh describes a2017 SuperCon extraction followed by manual curation, including removal of zero/missing critical temperatures. The resulting table samples **known reported superconductors**, rather than a general set of superconducting and nonsuperconducting compounds. Predicting Tc within this population does not determine whether an arbitrary new formula superconducts.

UCI supplies no per-row crystal structure, synthesis, pressure, measurement conditions or original-reference identifier. Repeated labels can reflect real material/experimental differences or reporting problems; the available schema cannot resolve them. We retain every source value and fit one median per canonical composition, with a distinct composition-balanced measurement-error endpoint. Among 2,422 repeated compositions, 2,375 have different reported temperatures; median within-composition range is 2.19 K, maximum 125 K. A median is a statistical estimand, not a certified physical value.

This deliberate cross-property contrast changes chemistry, provenance and measurement multiplicity as well as zero-target mass. Differences from band gaps cannot be attributed solely to the absence of zeros. Cu+O is a label-independent composition proxy, not a verified cuprate structural/mechanistic classification.

## Licence and attribution

UCI explicitly identifies this dataset as[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The[legal code](https://creativecommons.org/licenses/by/4.0/legalcode) governs the grant. For adaptations/distribution, retain appropriate creator/source credit, link the licence, identify changes and retain supplied notices; do not imply endorsement or impose restrictions inconsistent with the licence. Our modifications are canonical grouping, property-specific partitions, median labels, generated features and aggregate evaluation. Credit both dataset and associated paper, while distinguishing their respective licences.

The statement applies to the UCI dataset package as offered there. It is not proof that every upstream SuperCon entry's underlying reference/rights chain has been independently checked, nor a legal conclusion about every hosted-model use. Original SuperCon access/terms could not be verified through the inspected route. See[release readiness](RELEASE_READINESS.md) for unresolved band-gap and deployment questions. All raw datasets, record-level derivatives and fitted models remain excluded from the authorised private commit in this milestone despite UCI's stated sharing permission.

## Protected evaluation status

The raw descriptive audit necessarily inspected source target distributions. Subsequent predictive development physically restricts permitted labels, uses a single identity-only system allocation, freezes all numerical/statistical methods and commits predictions/ranks before separately extracting test outcomes. This is a protected property-specific holdout, not complete researcher blinding, prospective external validation or transfer of fitted band-gap weights. The fixed allocation is 9,098 train/3,033 development/3,033 test compositions; corresponding system counts 2,021/672/672. No redraw was used.
