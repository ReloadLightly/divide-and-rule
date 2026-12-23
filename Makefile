PYTHON ?= .venv/bin/python
WORKERS ?= 3
export OPENBLAS_NUM_THREADS=1

.PHONY: test verify train analysis figures rebuild

test:
	$(PYTHON) -m unittest discover -s tests -v

verify:
	$(PYTHON) -m divide_rule.verify --node
	sha256sum -c results/SHA256SUMS

# Existing cells are verified, missing batches resume at the next group boundary.
train:
	$(PYTHON) -m divide_rule.study --workers $(WORKERS)

analysis: train
	$(PYTHON) -m divide_rule.theory
	$(PYTHON) -m divide_rule.analysis
	$(PYTHON) -m divide_rule.diagnostics

figures:
	$(PYTHON) -m divide_rule.figures
	$(PYTHON) -m divide_rule.explorer

rebuild: analysis
	$(MAKE) figures
	$(MAKE) test

.PHONY: h3-train h3-analyze h3-figures h3-rebuild h3-verify

h3-train:
	$(PYTHON) -m divide_rule.h3_run --workers $(WORKERS)

h3-analyze: h3-train
	$(PYTHON) -m divide_rule.h3_analysis

h3-figures:
	$(PYTHON) -m divide_rule.h3_figures
	$(PYTHON) -m divide_rule.h3_explorer

h3-rebuild: h3-analyze
	$(MAKE) h3-figures
	$(MAKE) h3-verify

h3-verify:
	$(PYTHON) -m divide_rule.h3_manifest
	$(PYTHON) scripts/check_h3.py

.PHONY: m3-train m3-analyze m3-figures m3-report m3-verify m3-rebuild m3-check-viewer

m3-train:
	$(PYTHON) -m divide_rule.m3_run --workers $(WORKERS)

m3-analyze: m3-train
	$(PYTHON) -m divide_rule.m3_analysis
	$(PYTHON) -m divide_rule.m3_dynamics

m3-figures:
	$(PYTHON) -m divide_rule.m3_figures
	$(PYTHON) -m divide_rule.m3_explorer

m3-report:
	$(PYTHON) -m divide_rule.m3_report

m3-verify:
	$(PYTHON) -m divide_rule.m3_manifest
	$(PYTHON) scripts/check_m3.py

m3-check-viewer:
	node scripts/check_m3_viewer.cjs

m3-rebuild: m3-analyze
	$(MAKE) m3-figures
	$(MAKE) m3-report
	$(MAKE) m3-verify
