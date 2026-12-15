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
	uv pip sync --python $(PYTHON) requirements.lock inference/local_scientific_api/requirements.lock inference/local_crystallography/requirements.lock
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
