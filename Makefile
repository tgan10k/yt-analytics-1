VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: setup install bq-setup bootstrap daily-run weekly-run

setup:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

install:
	$(PIP) install -r requirements.txt

bq-setup:
	$(PYTHON) main.py -w=init

bootstrap: setup bq-setup weekly-run

daily-run:
	$(PYTHON) main.py -w=daily

weekly-run:
	$(PYTHON) main.py -w=weekly