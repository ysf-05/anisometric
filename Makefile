PYTHON = .venv/bin/python
export PYTHONPATH := src:secondary:inference
export MPLCONFIGDIR := $(CURDIR)/.cache/matplotlib
export XDG_CACHE_HOME := $(CURDIR)/.cache
ifeq ($(shell uname -s),Darwin)
UV_CACHE_DIR ?= /private/tmp/bandgapatlas-uv
export DYLD_FALLBACK_LIBRARY_PATH := $(CURDIR)/.cache/openmp/libomp/23.1.6/lib:$(DYLD_FALLBACK_LIBRARY_PATH)
else
UV_CACHE_DIR ?= $(HOME)/.cache/uv
endif
export UV_CACHE_DIR

.PHONY: setup download audit smoke figures reproduce test lint features baselines baseline-smoke baseline-figures verify-baselines
setup:
	uv venv --python 3.11 --allow-existing .venv
	uv pip sync --python $(PYTHON) requirements.lock
	uv pip install --python $(PYTHON) --no-deps --no-build-isolation -e .
	$(PYTHON) scripts/setup_openmp.py

download:
	$(PYTHON) -m bandgap_atlas.cli download

audit:
	$(PYTHON) -m bandgap_atlas.cli audit

smoke:
	$(PYTHON) -m bandgap_atlas.cli audit --smoke

figures:
	$(PYTHON) -m bandgap_atlas.cli figures

features:
	$(PYTHON) -m bandgap_atlas.cli features

baseline-smoke:
	$(PYTHON) -m bandgap_atlas.cli baselines --smoke

baselines:
	$(PYTHON) -m bandgap_atlas.cli baselines

baseline-figures:
	$(PYTHON) -m bandgap_atlas.cli baseline-figures

verify-baselines:
	$(PYTHON) -m bandgap_atlas.cli verify-baselines

reproduce: download audit features baseline-smoke baselines baseline-figures verify-baselines

test:
	$(PYTHON) -m pytest -q --junitxml=results/manifests/pytest.xml

lint:
	.venv/bin/ruff check src secondary inference tests scripts

.PHONY: milestone3-smoke milestone3 verify-milestone3 milestone3-figures
milestone3-smoke:
	$(PYTHON) -m bandgap_atlas.milestone3 smoke

milestone3:
	$(PYTHON) -m bandgap_atlas.milestone3 run

verify-milestone3:
	$(PYTHON) -m bandgap_atlas.milestone3 verify

milestone3-figures:
	$(PYTHON) -m bandgap_atlas.milestone3_figures

.PHONY: repeat-milestone3 analyse-milestone3 reproduce-milestone3
repeat-milestone3:
	$(PYTHON) scripts/verify_milestone3_reproduction.py

analyse-milestone3:
	$(PYTHON) scripts/analyse_milestone3.py

reproduce-milestone3: milestone3-smoke milestone3 verify-milestone3 analyse-milestone3 milestone3-figures

.PHONY: milestone4-smoke milestone4 verify-milestone4 reconstruct-inputs
milestone4-smoke:
	$(PYTHON) -m bandgap_atlas.milestone4 smoke

milestone4:
	$(PYTHON) -m bandgap_atlas.milestone4 run

verify-milestone4:
	$(PYTHON) -m bandgap_atlas.milestone4 verify

reconstruct-inputs:
	$(PYTHON) -c 'from pathlib import Path; from bandgap_atlas.reconstruction import reconstruct; print(reconstruct(Path.cwd()))'

.PHONY: verify-reconstruction
verify-reconstruction:
	$(PYTHON) scripts/verify_input_reconstruction.py

.PHONY: milestone4-freeze milestone4-calibrate milestone4-figures
milestone4-freeze:
	$(PYTHON) -m bandgap_atlas.m4_calibration freeze

milestone4-calibrate:
	$(PYTHON) -m bandgap_atlas.m4_calibration calibrate

milestone4-figures:
	$(PYTHON) -m bandgap_atlas.milestone4_figures

.PHONY: repeat-milestone4
repeat-milestone4:
	$(PYTHON) scripts/verify_milestone4_reproduction.py

.PHONY: restore-milestone4
restore-milestone4:
	$(PYTHON) scripts/restore_milestone4_local.py

.PHONY: milestone5-prepare milestone5-smoke milestone5-freeze milestone5-calibrate milestone5-predict milestone5-evaluate
milestone5-prepare:
	$(PYTHON) -m bandgap_atlas.milestone5 prepare

milestone5-smoke:
	$(PYTHON) -m bandgap_atlas.milestone5 smoke

milestone5-freeze:
	$(PYTHON) -m bandgap_atlas.milestone5 freeze

milestone5-calibrate:
	$(PYTHON) -m bandgap_atlas.milestone5 calibrate

milestone5-predict:
	$(PYTHON) -m bandgap_atlas.milestone5 predict

milestone5-evaluate:
	$(PYTHON) -m bandgap_atlas.milestone5 evaluate

.PHONY: milestone5-figures milestone5-smoke-figures
milestone5-figures:
	$(PYTHON) -m bandgap_atlas.milestone5_figures

milestone5-smoke-figures:
	$(PYTHON) -m bandgap_atlas.milestone5_figures --smoke

.PHONY: milestone5-pretest
milestone5-pretest:
	$(PYTHON) scripts/validate_milestone5_pretest.py

.PHONY: verify-milestone5-predictions repeat-milestone5
verify-milestone5-predictions:
	$(PYTHON) scripts/verify_milestone5_predictions.py

repeat-milestone5:
	$(PYTHON) scripts/verify_milestone5_reproduction.py

.PHONY: restore-milestone5 verify-milestone5-models
restore-milestone5:
	$(PYTHON) scripts/restore_milestone5_local.py

verify-milestone5-models:
	$(PYTHON) scripts/restore_milestone5_local.py --verify-refit

.PHONY: verify-milestone5
verify-milestone5:
	$(PYTHON) scripts/validate_milestone5.py

.PHONY: verify-milestone5-mutation
verify-milestone5-mutation:
	$(PYTHON) scripts/verify_milestone5_mutation.py

.PHONY: superconductivity-audit superconductivity-smoke superconductivity-pretest superconductivity-prepare superconductivity-freeze superconductivity-predict superconductivity-evaluate
superconductivity-audit:
	$(PYTHON) -m bandgap_superconductivity.experiment audit
superconductivity-smoke:
	$(PYTHON) -m bandgap_superconductivity.experiment smoke
superconductivity-pretest:
	$(PYTHON) scripts/validate_superconductivity_pretest.py
superconductivity-prepare:
	$(PYTHON) -m bandgap_superconductivity.experiment prepare
superconductivity-freeze:
	$(PYTHON) -m bandgap_superconductivity.experiment freeze
superconductivity-predict:
	$(PYTHON) -m bandgap_superconductivity.experiment predict
superconductivity-evaluate:
	$(PYTHON) -m bandgap_superconductivity.experiment evaluate

.PHONY: verify-superconductivity-preparation verify-superconductivity-predictions repeat-superconductivity superconductivity-figures audit-deployment-readiness verify-superconductivity
verify-superconductivity-preparation:
	$(PYTHON) scripts/validate_superconductivity_preparation.py
verify-superconductivity-predictions:
	$(PYTHON) scripts/verify_superconductivity_predictions.py
repeat-superconductivity:
	$(PYTHON) scripts/verify_superconductivity_reproduction.py
superconductivity-figures:
	$(PYTHON) -m bandgap_superconductivity.figures
audit-deployment-readiness:
	$(PYTHON) scripts/audit_deployment_readiness.py
verify-superconductivity:
	$(PYTHON) scripts/validate_milestone6.py

.PHONY: inference-bundle inference inference-demo inference-parity inference-benchmark inference-schema manuscript manuscript-sources paper-setup verify-application-schema verify-milestone7
inference-bundle:
	$(PYTHON) scripts/build_research_evidence.py
	$(PYTHON) scripts/build_inference_bundle.py
inference:
	$(PYTHON) -m bandgap_engine $(ARGS)
inference-demo:
	$(PYTHON) scripts/build_inference_fixtures.py
inference-parity:
	$(PYTHON) scripts/verify_inference_parity.py
inference-benchmark:
	$(PYTHON) scripts/benchmark_inference.py
inference-schema:
	$(PYTHON) scripts/build_application_schema.py
paper-setup:
	uv venv --python $(PYTHON) --allow-existing .cache/paper-venv
	uv pip sync --python .cache/paper-venv/bin/python paper/requirements.lock
manuscript-sources:
	$(PYTHON) scripts/audit_manuscript_evidence.py
	$(PYTHON) scripts/build_supplementary.py
	$(PYTHON) scripts/build_manuscript_figures.py
manuscript: manuscript-sources
	.cache/paper-venv/bin/python scripts/compile_manuscript.py
verify-application-schema:
	.cache/paper-venv/bin/python scripts/validate_application_schema.py
verify-milestone7:
	.cache/paper-venv/bin/python scripts/validate_manuscript.py
	.cache/paper-venv/bin/python scripts/validate_application_schema.py
	$(PYTHON) scripts/build_milestone7_documents.py
	$(PYTHON) scripts/validate_milestone7.py
