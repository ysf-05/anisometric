# Local inference demonstration — Milestone 7

The engine uses the preserved trained models. These are local calculations, not experimental validation or a live web application. Band-gap examples are supplied formula inputs; Tc examples must be interpreted within known-superconductor sampling. Do not present an absent dataset identity as a newly discovered compound.

From the repository root, using the existing Python 3.11 environment:

```bash
make inference-bundle
make inference ARGS='registry'
make inference ARGS='predict --formula ZnO --formula GaAs --outputs base,ensemble,members,error_scale,analogue,intervals,adaptive_intervals,classifiers,support,projection,network'
make inference ARGS='predict --property critical_temperature_K --formula MgB2 --formula YBa2Cu3O7 --outputs base,ensemble,members,error_scale,support,projection,intervals'
make inference-demo
```

`inference-bundle` verifies existing frozen scientific dependencies and exports native models without fitting predictors. It requires the private local reference artifacts. Missing or mismatched references fail; this is not a complete automatic clean-clone M1–M6 reconstruction command. `make setup` installs the project into its local `.venv`; the Makefile supplies the local OpenMP runtime. No global install, server or paid service is needed.

`make inference-demo` writes genuine outputs only under ignored `results/milestone7/local/demo/`: band-gap and conditional-Tc predictions, candidate ranking/comparison, query projections, periodic metadata, registry, safe prediction/shortlist CSVs and input CSV. The public receipt lists filenames/hashes, never source records or model values. The demonstration includes:

- ZnO as a formula absent from this band-gap dataset and without a strict training analogue.
- GaAs as a new-to-dataset, dynamically analogue-eligible query. Its selected relationship exposes the limits of composition-only residual transfer; do not hand-pick a favourable replacement.
- ZnO and Zn2O2 as equivalent formula units with identical predictions and one shortlist slot.
- TiO2, identified by its existing cohort metadata rather than presented as new validation.
- A known-training band-gap composition read from the local bundle, marked in-sample with correction disabled.
- ZnO0 as an explicit error and a mixed-validity batch whose valid rows remain aligned.
- MgB2 and the supplied cuprate formulas as conditional Tc examples, with existing cohort warnings. No Tc interval is manufactured.

Inspect the genuine JSON/CSV files locally. Synthetic fixtures under `inference/fixtures/v1/` are separate invented interface states, explicitly marked `synthetic_fixture`. Live inference never imports them or falls back to them.

Batch, shortlist, comparison and projection examples:

```bash
make inference ARGS='predict --csv results/milestone7/local/demo/candidates.csv --output results/milestone7/local/demo/cli_predictions.json --export-csv results/milestone7/local/demo/cli_predictions.csv'
make inference ARGS='rank --formula ZnO --formula GaAs --formula TiO2 --formula Zn2O2 --range 0.8 2.5 --budget 2 --strategy ensemble_penalty --output results/milestone7/local/demo/cli_ranking.json --export-csv results/milestone7/local/demo/cli_shortlist.csv'
make inference ARGS='compare --formula ZnO --formula GaAs --formula TiO2 --range 0.8 2.5 --budget 2'
make inference ARGS='project --formula ZnO --formula GaAs --formula TiO2'
make inference ARGS='periodic --formula ZnO --formula GaAs'
make inference ARGS='rank --formula ZnO --formula GaAs --range 1.1 1.7 --budget 2 --strategy point'
```

The last range is explicitly exploratory. A classifier request for that range returns `incompatible_target_window`; Tc ranking returns `unsupported_screening`. Both are intended capability errors. Invalid formula rows return an error object and null scientific outputs. A request exceeding the batch bound fails as a structured request error. Exceptions never trigger invented numerical outputs.

Equivalent Python calls, independent of the future interface:

```python
import json
from pathlib import Path
from bandgap_engine import Engine
from bandgap_engine.service import ScientificService

root = Path.cwd()  # run from the operator's repository checkout
receipt = json.loads((root / 'results/milestone7/bundle_receipt.json').read_text())
engine = Engine(root / 'artifacts/local/m7-reference-v1',
                expected_manifest_sha256=receipt['manifest_sha256'])
service = ScientificService(engine)
response = service.predict({
    'property_id': 'experimental_bandgap_eV',
    'candidates': [{'user_id': 'candidate-a', 'formula': 'ZnO'}],
    'requested_outputs': ['base', 'ensemble', 'analogue', 'intervals', 'support'],
    'interval_level': 0.9,
})
comparison = service.compare({
    'property_id': 'experimental_bandgap_eV',
    'candidates': [{'formula': x} for x in ['ZnO', 'GaAs', 'TiO2']],
    'target_range': [0.8, 2.5], 'budget': 2,
})
```

The bundle directory and trusted digest are operator configuration, never user request fields. Preserve the `mode`, property/model versions, estimand, units and provenance in downstream displays. Base-calibrated intervals stay with the base point. Raw SD, bin scales and classifier scores are not calibrated individual probabilities. For all compound examples, synthesis feasibility, phase, stability, toxicity and device performance remain unestablished.
