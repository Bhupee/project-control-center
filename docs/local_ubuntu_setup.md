# Local Ubuntu Setup

## Prerequisites

- Ubuntu 20.04 LTS or later
- Python 3.11 or later
- git (for Git status features)

Check Python version:

```bash
python3 --version
```

If Python 3.11 is not installed:

```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-pip
```

## Install

```bash
cd /path/to/project-control-center

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

## Run (local only)

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open your browser at:

```
http://127.0.0.1:8000
```

## Run with auto-reload (development)

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Makefile shortcuts

```bash
make install   # create venv and install deps
make run       # start the server
make test      # run pytest
make clean-db  # delete the SQLite database (resets all data)
```

## Adding your first real project

1. Open http://127.0.0.1:8000
2. Click **+ Add Project**
3. Enter the project name and full path (e.g. `/home/yourname/projects/my-app`)
4. Select the project type
5. Click **Register Project**

The dashboard will scan the filesystem immediately.

## Notes

- The SQLite database is stored in `data/project_control_center.db`.
- Mindmap exports are stored in `data/exports/mindmaps/`.
- The `.venv` folder is automatically ignored during scans.
