PYTHON = .venv/bin/python
export PYTHONPATH := src
export MPLCONFIGDIR := $(CURDIR)/.cache/matplotlib
export XDG_CACHE_HOME := $(CURDIR)/.cache
export UV_CACHE_DIR := /private/tmp/bandgapatlas-uv

.PHONY: setup download audit smoke figures reproduce test lint
setup:
	uv venv --python 3.11 --allow-existing .venv
	uv pip sync --python $(PYTHON) requirements.lock
	uv pip install --python $(PYTHON) --no-deps --no-build-isolation -e .

download:
	$(PYTHON) -m bandgap_atlas.cli download

audit:
	$(PYTHON) -m bandgap_atlas.cli audit

smoke:
	$(PYTHON) -m bandgap_atlas.cli audit --smoke

figures:
	$(PYTHON) -m bandgap_atlas.cli figures

reproduce: download audit

test:
	$(PYTHON) -m pytest -q --junitxml=results/manifests/pytest.xml

lint:
	.venv/bin/ruff check src tests scripts
