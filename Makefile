PYTHON ?= python3

.PHONY: verify check article browser
verify:
	$(PYTHON) scripts/verify.py
	$(PYTHON) scripts/verify_pelican.py
	$(PYTHON) -m unittest discover -s tests -v

article:
	$(PYTHON) blog/build.py

check: verify article
	$(PYTHON) scripts/summarize.py
	git diff --exit-code HEAD -- results blog/index.html blog/measurements.csv

browser:
	$(PYTHON) blog/test.py
	$(PYTHON) blog/test_sharing.py
