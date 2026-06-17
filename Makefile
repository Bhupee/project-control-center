.PHONY: install run test clean-db audit help

help:
	@echo "Project Control Center — common commands"
	@echo "  make install   Install Python dependencies"
	@echo "  make run       Start Flask app on 0.0.0.0:3030"
	@echo "  make test      Run pytest"
	@echo "  make clean-db  Remove SQLite database (re-seeds on next run)"
	@echo "  make audit     Run security-focused tests"

install:
	python3 -m pip install -r requirements.txt

run:
	python3 run.py

test:
	python3 -m pytest -v

clean-db:
	rm -f data/project_control_center.db
	@echo "Database removed. Run 'make run' to re-seed."

audit:
	python3 -m pytest tests/test_security_audit.py tests/test_git_service.py -q
