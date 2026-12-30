# Reading the evidence

Start with the [brief](../output/pdf/Anisometric_Research_Brief.pdf), [paper](../output/pdf/Anisometric_V2_Research_Paper.pdf) or [supplement](../output/pdf/Anisometric_V2_Supplementary_Information.pdf). The [claim index](evidence.md) links estimates to aggregate tables. These are retrospective comparisons, not prospective discovery tests.

[What calculations can teach a model about measurements](atlas.md) reports the second study, with its [protocol](atlas_protocol.md) and tables in `results/atlas`.

`results/study` contains selected numerical tables from the original experiments. `results/heldout` covers the earlier held-out study. CSVs and the aggregate browser dataset retain their original bytes. Source paths in JSON indexes have been translated for this edition. The historical model identifiers are intentionally unchanged to keep API responses and projects compatible. Hashes of private artefacts are for verification only. The browser’s held-out evidence index binds to this edition’s source bytes, not to the original code archive.

These independent research documents have not been peer reviewed. No algorithmic novelty, external validation or institutional endorsement is claimed.

This release includes the analysis library, inference code and aggregate evidence. Private experiment inputs, record-level data, trained model bundles and prediction logs stay local. Historical experiment routines that require original freeze files cannot be used to replay those runs from this distribution. See [data provenance](../data/README.md).

## Rebuild the paper from published aggregates

After installing the web dependencies, from the repository root:

```sh
uv venv --python 3.11 .cache/paper-venv
uv pip install --python .cache/paper-venv/bin/python -r paper/requirements-publication.lock
.cache/paper-venv/bin/python scripts/paper_evidence.py --markdown
.cache/paper-venv/bin/python scripts/build_paper_figures.py
.cache/paper-venv/bin/python scripts/build_papers.py
```

No model fitting or data retrieval is involved. PDF hashes are specific to the build. The browser aggregate builder is separate and requires private inputs.
