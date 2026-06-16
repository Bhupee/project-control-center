# Local Ubuntu Setup

## Prerequisites

- Ubuntu 22.04+ (or similar Debian-based distro)
- Python 3.11 or newer
- Git (optional, for Git status features)

## Install

```bash
cd project-control-center
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Or use the Makefile:

```bash
make install
```

## Run (localhost only)

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open: http://127.0.0.1:8000

## First Run

On first startup the app will:

1. Create `data/project_control_center.db`
2. Seed default settings
3. Register five sample projects from `sample_projects/`

## Add Your Own Projects

1. Open http://127.0.0.1:8000/projects/add
2. Enter name and absolute path to your project folder
3. Click **Register Project**

## Run Tests

```bash
pytest
# or
make test
```

## Reset Database

```bash
make clean-db
```

Restart the app to re-seed sample projects.
