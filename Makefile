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

.PHONY: m3b-retrospective m3b-train m3b-analyze m3b-figures m3b-viewer m3b-check-viewer m3b-rebuild m3b-verify m3b-audit

m3b-retrospective:
	$(PYTHON) -m divide_rule.m3_retrospective --workers $(WORKERS)
	$(PYTHON) -m divide_rule.m3_retrospective_tables
	node scripts/m3_retrospective_check.cjs

m3b-train:
	$(PYTHON) -u -m divide_rule.m3b_run --workers $(WORKERS)

m3b-analyze:
	$(PYTHON) -m divide_rule.m3b_analysis
	$(PYTHON) -m divide_rule.m3b_cases
	$(PYTHON) -m divide_rule.m3b_background

m3b-figures:
	$(PYTHON) -m divide_rule.m3b_figures

m3b-viewer:
	$(PYTHON) -m divide_rule.m3b_explorer

m3b-check-viewer:
	node scripts/check_m3b_viewer.cjs --workers $(WORKERS)

m3b-verify:
	$(PYTHON) -m divide_rule.m3b_manifest
	$(PYTHON) scripts/check_m3b.py --workers $(WORKERS)

m3b-audit:
	$(PYTHON) scripts/check_m3b.py --deep --workers $(WORKERS)
	$(PYTHON) scripts/check_m3b_tables.py

m3b-rebuild: m3b-analyze
	$(MAKE) m3b-figures m3b-viewer

# Autonomous studies. Registration and release remain explicit Git decisions.
STUDIES ?= m4
STUDY ?= m4
.PHONY: lab-status lab-pilot lab-register lab-run lab-resume lab-inspect lab-analyze \
 lab-validate lab-deep lab-report lab-check-viewer lab-verify lab-figures lab-replay paper

lab-status:
	$(PYTHON) -m lab status

lab-register:
	$(PYTHON) -m lab register $(STUDY)

lab-pilot lab-run lab-resume lab-inspect lab-analyze lab-validate:
	$(PYTHON) -u -m lab $(@:lab-%=%) $(STUDY) --workers $(WORKERS)

lab-deep:
	$(PYTHON) -u -m lab validate $(STUDY) --deep --workers $(WORKERS)

lab-report:
	$(PYTHON) -m lab report $(STUDY)
	$(PYTHON) -m lab.viewer $(STUDY)

lab-check-viewer:
	node scripts/check_lab_viewer.cjs $(STUDY)

lab-verify:
	@set -e; for sid in $(STUDIES); do \
	    $(PYTHON) -m lab.bundle $$sid; \
	    $(PYTHON) -m lab inspect $$sid; \
	    $(PYTHON) -m lab validate $$sid; \
	    node scripts/check_lab_viewer.cjs $$sid; \
	done
	$(PYTHON) scripts/check_m4_accounting.py
	$(PYTHON) scripts/check_lab_figures.py $(STUDIES)
	$(PYTHON) scripts/check_lab_paper.py

lab-figures:
	@set -e; for sid in $(STUDIES); do $(MAKE) lab-report STUDY=$$sid; done

lab-replay:
	@set -e; for sid in $(STUDIES); do $(MAKE) lab-deep STUDY=$$sid; done

paper:
	$(PYTHON) -m lab.paper $(STUDIES)
	$(MAKE) -C manuscript pdf
