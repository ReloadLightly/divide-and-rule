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
