# Contributing

Start with a [good first issue](https://github.com/ysf-05/anisometric/labels/good%20first%20issue) or describe your proposal in an issue. Fork the project, create a branch for one change and open a pull request against `main`. Follow our [code of conduct](CODE_OF_CONDUCT.md) and [report vulnerabilities privately](SECURITY.md).

## Examples

These checks use the Python standard library and public data only.

```sh
python3 examples/compare_models.py
python3 -m unittest discover -s examples
```

## Web app

Use Node 24.12 or newer in the 24.x series. From the repository root:

```sh
npm --prefix apps/anisometric ci
npm --prefix apps/anisometric test
npm --prefix apps/anisometric run format:check
npm --prefix apps/anisometric run build
npm --prefix apps/anisometric run build:research
python3 apps/anisometric/scripts/research_evidence.py
```

Run `npm --prefix apps/anisometric run dev` and open <http://127.0.0.1:5173/research/> for aggregate evidence. The optional `/?mode=synthetic` workspace uses invented outputs. It is not a predictor. The live workspace requires separately authorised local services.

## Scientific library

For the Python library, install Python 3.11 and uv, then run `make setup`, `make lint` and `make test`. Tests needing private datasets or a trusted bundle skip when those inputs are absent. Small synthetic test cases and aggregate checks do not need those files.

## Before opening a pull request

Keep changes focused. Include a test or reproducible example, and screenshots at desktop and phone widths for layout changes. Use invented inputs in bug reports. Never attach trained models, data extracts, user projects, API logs or real exports. Scientific changes must distinguish tuning from evaluation and document population, units and limitations.
