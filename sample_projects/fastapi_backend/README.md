# FastAPI Backend

A REST API microservice built with FastAPI, SQLAlchemy, and Pydantic.

## Features

- JWT authentication
- SQLite / PostgreSQL support
- Pydantic v2 validation
- OpenAPI docs at `/docs`
- Alembic migrations

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Testing

```bash
pytest
```
