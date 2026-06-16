.PHONY: install run run-lan test clean-db help

VENV    := .venv
PYTHON  := $(VENV)/bin/python
PIP     := $(VENV)/bin/pip
UVICORN := $(VENV)/bin/uvicorn
PYTEST  := $(VENV)/bin/pytest

help:
	@echo "Project Control Center — available commands:"
	@echo ""
	@echo "  make install     Create venv and install dependencies"
	@echo "  make run         Start server on 127.0.0.1:8000 (local only)"
	@echo "  make run-lan     Start server on 0.0.0.0:8000 (LAN — trusted networks only!)"
	@echo "  make test        Run pytest test suite"
	@echo "  make clean-db    Delete the SQLite database (resets all data)"
	@echo ""

install:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	$(PIP) install pytest httpx
	@echo ""
	@echo "Installation complete. Run 'make run' to start."

run:
	$(UVICORN) app.main:app --reload --host 127.0.0.1 --port 8000

run-lan:
	@echo "WARNING: Starting in LAN mode. Only use on a trusted private network."
	$(UVICORN) app.main:app --host 0.0.0.0 --port 8000

test:
	$(PYTEST) -v

clean-db:
	rm -f data/project_control_center.db
	@echo "Database deleted. It will be re-created with sample data on next start."
