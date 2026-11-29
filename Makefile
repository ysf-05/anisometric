PYTHON = .venv/bin/python
export PYTHONPATH := src
export MPLCONFIGDIR := $(CURDIR)/.cache/matplotlib
export XDG_CACHE_HOME := $(CURDIR)/.cache
export UV_CACHE_DIR := /private/tmp/bandgapatlas-uv
export DYLD_FALLBACK_LIBRARY_PATH := $(CURDIR)/.cache/openmp/libomp/23.1.6/lib:$(DYLD_FALLBACK_LIBRARY_PATH)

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
	.venv/bin/ruff check src tests scripts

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
