# Release and deployment readiness — Milestone 6

29 November 2026. **The repository remains private. No public release, hosted prediction service, model distribution or frontend is authorised by this milestone.** This is an evidence-based readiness inventory, not a legal opinion or a claim that the application exists.

## Shareability matrix

| Artifact/use | Current evidence | Current action / remaining requirement |
| --- | --- | --- |
| Original research code/documentation | Repository MIT licence; imported dependency licences remain separate | Approved code/docs may enter the existing private origin; any public release still needs independent approval and notices |
| Aggregate scientific metrics/figures | Generated from saved traceable outputs; tiny outcome groups suppressed | Permitted private aggregates; retain attribution, methods, limitations and no prospective-discovery claim |
| Original experimental band-gap rows | Matminer/Matbench attribute Zhuo et al.; source-specific redistribution grant unresolved | Keep raw records and measurement-level derivatives local; resolve original publication/SI/data terms before distributing |
| Band-gap experimental analogue values/identities | Derived from the same source measurement records | Do not assume a lookup display escapes underlying rights; require clearance before public exposure |
| UCI superconductivity package | Official UCI 464 explicitly identifies CC BY 4.0 | Use locally with dataset/paper credit; preserve licence/link/notices and disclose adaptations; raw files still excluded from this milestone's push |
| UCI record-level derivatives | Canonical grouping/median labels/features/roles are documented adaptations | CC BY obligations apply as relevant; review source chain/third-party rights; keep local under current delivery scope |
| Fitted models | Data-trained artifacts, not automatically covered by the original-code MIT statement | Keep both properties' pickles/reference arrays local; review model distribution and hosted-use implications separately |
| Hosted model predictions | No inference service implemented or independently validated | Resolve data/model/feature-source terms, intended-use claims, runtime isolation, privacy and deployment testing before hosting |
| User candidate uploads | Future user-provided data; no service exists | Define access, retention/deletion, consent to saving and safe exports in M7/M8; do not introduce public candidate collection now |
| External database records | No new candidate pool acquired | Review each API/source's current terms, attribution, redistribution and computed-versus-experimental status before integration |

This matrix distinguishes the UCI package's stated licence from provenance guarantees for every upstream observation. It does not presume that machine-learning weights or predictions are legally equivalent to a source CSV, nor that a permissive dataset licence automatically resolves every use of a hosted service.

## Source verification and access limits

The [UCI dataset entry](https://archive.ics.uci.edu/dataset/464/superconductivty+data) supplies its creator, DOI, source description and CC BY 4.0 identification. The [licence deed](https://creativecommons.org/licenses/by/4.0/) and [legal code](https://creativecommons.org/licenses/by/4.0/legalcode) require appropriate attribution, licence linkage and indication of changes, subject to their full terms. Retain: “Hamidieh, K.(2018), Superconductivty Data, UCI Machine Learning Repository, DOI 10.24432/C53P47, CC BY 4.0”; also cite the associated 2018 paper. State canonicalisation, median aggregation, splitting and feature/evaluation transformations. No creator/institutional endorsement is implied.

The [Hamidieh author preprint](https://arxiv.org/html/1803.10260) describes its curated SuperCon origin and positive-only sampling; UCI omits original measurement references/conditions. The original SuperCon site/terms were not accessible through the inspected route. Its underlying provenance/rights chain is not independently certified by this audit.

The [Matminer dataset documentation](https://hackingmaterials.lbl.gov/matminer/dataset_summary.html#matbench-expt-gap) verifies source/schema/attribution, but does not itself establish a separate redistribution grant for Zhuo's experimental records. Direct [ACS source-publication access](https://doi.org/10.1021/acs.jpclett.8b00124) returned 403. [Matbench's MIT licence](https://github.com/materialsproject/matbench/blob/main/LICENSE) covers software/documentation in its stated scope; it is not treated as proof of rights to every upstream experimental record. Do not remove these distinctions because other projects redistribute similar tables.

No authors or institutions were contacted. A future rights inquiry would need explicit user authorisation. Bibliographic/source-access evidence is in `milestone6_reference_metadata.json`, the verified bibliography, earlier literature notes and `superconductivity_provenance.md`.

## Feature and dependency licences

Installed metadata and licence/notice-file hashes are recorded in [deployment_audit.json](../results/superconductivity/deployment_audit.json), using the actual pinned environment:

| Component | Verified installed licence identification | Release implication |
| --- | --- | --- |
| Matminer 0.9.3 | Modified BSD metadata and installed notice | Preserve notice; distinguish its code grant from upstream datasets |
| Pymatgen / pymatgen-core | MIT expressions/notices | Preserve notices and pinned feature/parser compatibility |
| XGBoost 3.2.0 | Apache-2.0 package metadata; [official project licence](https://github.com/dmlc/xgboost/blob/master/LICENSE) | Include applicable licence/NOTICE material in a future distribution; wheel metadata alone is not a complete notice bundle |
| scikit-learn | BSD-3-Clause, installed notices | Preserve notices, including bundled components |
| NumPy | Installed composite expression BSD-3-Clause/0BSD/MIT/Zlib/CC 0-1.0 | Preserve component-specific notices, not just a one-word umbrella label |
| pandas / SciPy | BSD-family installed texts/classifiers, bundled notices | Review complete binary-dependency notice set for packaging |
| Matplotlib | Installed Matplotlib licence and PSF classifier | Preserve the actual version-specific agreement/notices |
| Local LLVM OpenMP | Existing checksum-pinned extracted runtime, no global install | Carry/review upstream LLVM runtime licence/exception notices if redistributed; the current audit does not certify a complete native-runtime notice bundle |

Magpie elemental tables are fixed package data with property/source checksums in the feature manifests. Ward 2016/2018 attribution is retained. This audit did not establish an independent table-by-table redistribution grant or trace every elemental value to its primary measurement. A future bundle should review packaged-data notices and either document allowed distribution or require compatible local dependencies. No new web/API dependencies were installed in M6.

## Actual artifact inventory and measured resources

The current primary band-gap point/ensemble/classifier files comprise 16 model files totalling 9,105,713 bytes. A future inference package additionally needs training-only chemical references, OOF residual/median anchors where permitted, scales, calibration quantiles and metadata. These totals are **not** a completed deployable bundle and exclude the full Python/native environment.

The Tc base/twelve members/distance-reference inventory comprises 14 files totalling 28,799,375 bytes, plus its error-scale JSON and provenance. No Tc correction, classifier or calibrated-interval artifacts are available. Research dummy/fraction/KNN/OOF models are audit controls; shipping every research fit is unnecessary for an MVP.

Measured whole-phase macOS arm 64 resource use: final model preparation 22.89 s wall, 31.49 s user CPU, 1.76 s system CPU, 421,560,320-byte maximum resident set; protected evaluation 8.06 s wall, 263,159,808-byte maximum resident set. These are `/usr/bin/time -l` research-process measurements, not request latency, cold-start cost, concurrent throughput or an infrastructure sizing guarantee. Initial local single-worker inference should be measured independently in M7.

## Reconstruction, portability and frozen versions

M5's original same-machine frozen inference/statistics replay remains intact. M6's five committed prediction/ranking/member/anchor/block artifacts and eight statistics tables reproduce byte-for-byte under the frozen reference models. Training-only refits reproduce native XGBoost state, OOF predictions/draws/error scale and tested numerical state; Python pickle serialisation can differ by reconstruction route, notably for dummy/KNN/distance-reference objects. **Do not copy differing reconstructed bytes over a frozen artifact or weaken the freeze.** Numerical equivalence and byte identity are recorded separately in `reproducibility.json` and the reconstruction diagnostic.

An automatic complete fresh-clone M1–M6 reconstruction and independent-platform run have not been validated. Existing M2/M4 isolated reconstruction routes and M5 local requirements remain documented; M6 data URLs/hashes/roles/features are reproducible recipes, but this is not a claim that all ignored historical inputs/models can be recreated automatically in a clean installation. Preserve original reference artifacts privately. M7 should build explicit, versioned, portable inference bundles (for example native model files plus documented arrays/JSON where appropriate), test their numerical equivalence and retain the original research hashes for comparison. Packaging work does not license a refit or grant inherited test performance to a new model.

The pre-outcome CSV precision amendment is fully disclosed: first commitments and local evidence were preserved; the reader was fixed and tested before outcomes; re-preparation left original model/reference and prediction/ranking bytes unchanged. This is separate from the later pickle-reconstruction limitation, which does not change any original protected result.

## Release gates and ownership of the next decision

Before any public release: independent scientific review of the report/claims; resolve upstream band-gap measurement/analogue/model/service terms; compile source/dependency/native notices; verify clean-install and independent-platform operation or clearly limit support; implement/test the property registry and portable inference contracts; validate input limits, model compatibility, self-analogue protection, known-training warnings and unsupported outputs; assess upload privacy and hosting isolation; secure explicit publication/deployment authorisation.

M6 delivers private research code, aggregate evidence and specifications only. M7 concerns the final paper and reusable inference engine; M8 the interactive platform; M9 final validation/release. No public hosting, third-party candidate integration or arbitrary-compound superconductivity claim is ready or authorised now.
