# YEEM Backend

FastAPI service for secure local expense ingestion, split automation, reporting, and backup.

## Run
1. `python -m venv .venv`
2. `.venv\\Scripts\\activate`
3. `pip install -e .[dev]`
4. `uvicorn app.main:app --reload --port 8000`

## Test
- `pytest`

