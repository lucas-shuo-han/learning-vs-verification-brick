PYTHON ?= python
TECTONIC ?= tectonic

.PHONY: setup verify figures paper poster reproduce-lite clean

setup:
	$(PYTHON) -m pip install -r requirements-lock.txt

verify:
	$(PYTHON) paper/final/verify_v6_claims.py

verify-v5:
	$(PYTHON) paper/v5/check_numbers.py

figures:
	$(PYTHON) paper/v5/make_figs_v5.py

paper:
	cd paper/final && pdflatex main && bibtex main && pdflatex main && pdflatex main

poster:
	cd paper/v5/poster && $(TECTONIC) -X compile poster.tex

reproduce-lite:
	$(PYTHON) scripts/reproduce_lite.py

clean:
	$(PYTHON) -c "import pathlib; [p.unlink() for p in pathlib.Path('paper/v5').glob('*.aux')]"
