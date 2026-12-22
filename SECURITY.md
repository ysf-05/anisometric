# Security policy

## Report a vulnerability privately

[Open a private vulnerability report](https://github.com/ysf-05/anisometric/security/advisories/new) for the source code, release downloads or hosted Anisometric site. Use this channel for suspected data exposure, credential leaks and access control problems. Keep those details out of public issues and pull requests.

Include the affected URL or file, release or commit, expected behaviour, observed impact and the smallest safe reproduction using invented data. Remove tokens, cookies, project exports and private formulas. If you encounter someone else's data, stop and report where it appeared without copying it.

Please reproduce locally where possible. Avoid testing against other users, sending traffic bursts to the live service or triggering paid workloads.

## Supported versions

Security fixes target the current default branch and latest public release. Use the latest release when testing a report. The maintainer will review the report, discuss a fix privately and coordinate disclosure with the reporter.

For ordinary prediction questions or discrepancies in the published tables, [open a public issue](https://github.com/ysf-05/anisometric/issues/new/choose) with a public example.

## Model files

The optional Python stack pins LightGBM 4.7.0 for reproducibility. [GHSA-fhjh-xqqj-cjf5](https://github.com/advisories/GHSA-fhjh-xqqj-cjf5) affects that version. Never load models from untrusted sources or accept a checksum supplied alongside an untrusted bundle. The Version 2 service verifies the manifest against a separately trusted digest, checks file hashes and uses ordinary prediction. It does not offer model uploads or SHAP contribution requests. The standalone Research edition does not load models.

Reassess the pin when a patched version becomes available. Validate predictions against the existing reference outputs before migrating.
