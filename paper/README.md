# Reproducible manuscript build

The editable sources are `research/manuscript/main.template.md`, generated `main.md`, `supplementary.md`, the unchanged verified bibliography copy, figure/table manifests and compilation scripts. The main text is critically revised from the archived M6 draft, not a direct formatting conversion. Its result tokens bind to saved aggregate values; no outcome evaluation is repeated.

```bash
make paper-setup          # isolated .cache/paper-venv, exact paper/requirements.lock
make manuscript          # source audit, supplementary table views, vector panels and PDF compilation
```

Predictive dependencies remain in `.venv` unchanged. ReportLab handles academic typography/tables and embedded STIX fonts; pypdf places native vector figures; PyMuPDF renders every page for visual QA. Poppler/LaTeX are not installed and no global package is needed. The exact font licence is retained in `research/manuscript/STIX_FONT_NOTICE.txt`.

Canonical deliverables are `output/pdf/BandGapAtlas_Research_Paper.pdf` and `output/pdf/BandGapAtlas_Supplementary_Information.pdf`, with byte-identical suggested-path copies under `research/manuscript/`. Invariant PDF generation and frozen numerical/figure inputs make the toolchain reproducible on the recorded environment; independent-platform rendering is not claimed.

Rendered QA pages live only in `.cache/manuscript/`. Every final page must be inspected after a meaningful layout change. `scripts/validate_manuscript.py` checks exact source/figure/claim hashes, native vectors, text bounds, references, page counts and a visual-review record bound to the final PDF hashes. A recompile that changes a PDF invalidates the previous visual receipt. Do not write a successful receipt without actually inspecting every page.

Complete relevant table views use all saved rows matching the documented filters. The table-source manifest identifies full machine-readable aggregate CSVs, including additional columns/subgroups not typeset in the supplement. Raw records, experimental reference identities/values, individual model outputs and fitted models are excluded from the paper delivery.
