# Requires pdflatex. Regenerate the included estimates with "make paper" at root.
OUT := ../.lab-work/tex
export SOURCE_DATE_EPOCH := 1797984000
export FORCE_SOURCE_DATE := 1
TEX := pdflatex -halt-on-error -interaction=nonstopmode -file-line-error -output-directory=$(OUT)

.PHONY: pdf
pdf:
	mkdir -p $(OUT)
	@set -e; for pass in 1 2 3; do \
	  $(TEX) paper.tex > $(OUT)/stdout.txt || { tail -50 $(OUT)/stdout.txt; exit 1; }; \
	done
	@if grep -E 'undefined (references|citations)|Reference .* undefined|Citation .* undefined|Overfull' $(OUT)/paper.log; then exit 1; fi
	cp $(OUT)/paper.pdf paper.pdf
