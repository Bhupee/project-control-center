.PHONY: install run test clean-db

install:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

run:
	.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

test:
	.venv/bin/pytest -v

clean-db:
	rm -f data/project_control_center.db
