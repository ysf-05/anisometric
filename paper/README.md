# Editing the research documents

[Manuscript in Word](editable/manuscript.docx) · [Brief in Word](editable/brief.docx) · [Manuscript source](manuscript.md) · [Brief source](brief.md)

The two Markdown files are the authoritative editable prose for this candidate. They transcribe the existing edition. Researcher approval is pending. The original PDFs in [output/pdf](../output/pdf) and their [receipt](../results/publication/documents_receipt.json) are untouched.

## Make an edit

1. Edit a paragraph or heading in Markdown, keeping its HTML comment, heading marks and inline formatting. Each numbered block has a fixed role. Keep the blocks in order. The brief uses fixed space on each page, so check both pages after changing length.
2. For Word editing, use **Save As** and **Track Changes**. In Word, use **Review → Compare** with the supplied DOCX as the original. Resolve revisions in a copy. Find each changed passage by its opening words in Markdown, paste the accepted prose as plain text into the same block and preserve math, citation numbers and formatting tags. Review the Markdown diff against Word before building. There is no automatic import that might discard revisions. The Word layout is independent of the print layout.
3. Keep numerical claims, units, equations, references, tables and figures fixed during copy editing. A change of claim or structure needs a separate scientific and layout review. Never update a lock or receipt just to make an edit pass.

## Rebuild from the repository root

Use Python 3.11, uv, Node 24.12+ within 24.x and npm. No model or record files are needed.

```sh
npm --prefix apps/anisometric ci
uv venv --python 3.11 .cache/paper-venv
uv pip install --python .cache/paper-venv/bin/python -r paper/requirements-publication.lock
source .cache/paper-venv/bin/activate
python -c "import sys; sys.path.insert(0, 'scripts'); import build_paper_figures"
python scripts/build_papers.py
python scripts/build_word.py .cache/word-review-01
python scripts/verify_publication.py --word .cache/word-review-01 --baseline
```

The import prepares font files. Running the figure script as a program would regenerate scientific figures and is unnecessary. Word generation refuses to replace existing files. Choose a fresh directory on each run. Draft PDFs go to `.cache/publication/pdf` and page images to `.cache/manuscript_v2`. The build replaces those scratch outputs only. Do not edit them in place.

Use `--baseline` for the unedited transcription only. It compares extracted text and every page raster to the original in the same environment. After prose edits omit this flag, inspect the new Word documents and every PDF page, and compare the source diff. The brief must have exactly two pages and the paper 10–15. A changed PDF byte hash alone does not imply a visual change.

[Evidence keys](../research/evidence.md) are recomputed by [paper_evidence.py](../scripts/paper_evidence.py). The layout files associate blocks with evidence keys, protected text hashes and ordered numeric tokens. [publication_source.py](../scripts/publication_source.py) checks the frozen claim inventory, values, figures and numerical tokens. Tables, equations and bibliography entries are locked in this prose workflow. A failed check stops the build. These checks cannot detect a change in interpretation, sign expressed in words, or every change of unit. A researcher must check those, the authorship statement and distribution permissions. Neither rebuilding nor committing a draft approves publication.

## Returning a Word revision

Send the resolved copy alongside the tracked copy. Run `python scripts/review_word_edits.py manuscript path/to/resolved.docx` privately, substituting `brief` for the shorter document. This prints the main document's paragraph differences including table text and flags changed digit or unit sequences. It cannot check meaning, equations, figures, comments, headers, layout or all revision types. Use Word Compare for those. Transfer accepted changes by block as above and run the publication checks before approval.
