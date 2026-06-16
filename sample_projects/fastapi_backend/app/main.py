from fastapi import FastAPI

app = FastAPI(title="Sample API")

@app.get("/")
def root():
    # TODO: Add health check endpoint
    return {"status": "ok"}

@app.get("/items")
def list_items():
    # FIXME: MEDIUM - Pagination not implemented
    # BUG: Returns empty list when DB connection fails silently
    return []
