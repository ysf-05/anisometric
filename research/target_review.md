# Exploratory target plausibility review

The audit distinguishes invalid values from chemically questionable labels. All target values are finite and nonnegative, but that does not establish their scientific correctness. No labels have been changed.

## An illustrative unresolved zero label

The downloaded AlAs record reports **0.0 eV**. In contrast, Table II of [Vurgaftman, Meyer & Ram-Mohan (2001), *Band parameters for III–V compound semiconductors and their alloys*](https://doi.org/10.1063/1.1368156) gives a recommended AlAs X-valley gap of **2.24 eV at 0 K**, with temperature dependence tabulated separately. The table was inspected via this [university-hosted publication copy](https://ursemiconductors.web.illinois.edu/ECE536/Vurgaftman%282001%29.pdf); bibliographic metadata were checked against Crossref. The comparison flags a discrepancy for conventional bulk semiconductor interpretation. It does not identify the phase or measurement conditions behind the benchmark row, nor prove its cause.

This is an exploratory spot check prompted by the family audit, not an exhaustive literature validation. It supports keeping the phrase **reported benchmark gap**, treating zero labels cautiously and avoiding a device-material ground-truth claim. A complete source-level investigation would require the original supporting data and per-record provenance that this benchmark schema does not supply. Retain the label in the core benchmark audit. Do not replace it using the literature value: doing so would create a new curated dataset and change the evaluation target.

## Other review categories

- Three formula-equivalent conflict groups have gap ranges 0.58–2.30 eV; see `provenance.md`. Phases/conditions cannot be resolved here.
- Six labels >10 eV are fluoride/oxide compositions, chemically compatible with insulating behaviour. Magnitude alone does not justify exclusion.
- The illustrative ZnS/ZnSe/ZnTe, GaAs and MoS2 series from the specification are not all present. Audit actual matches rather than assuming a familiar semiconductor handbook population.

Recommended protocol amendment: state explicitly that the target is the curated dataset's reported experimental-gap labels. If later source checks motivate re-curation, version that dataset separately, document every change and preserve the original benchmark experiment. The present milestone makes no such changes.
