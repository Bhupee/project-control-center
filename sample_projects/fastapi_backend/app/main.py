"""FastAPI backend sample application."""
from fastapi import FastAPI

app = FastAPI(title="Sample API", version="1.0.0")

# TODO: Add rate limiting middleware
# TODO: Add request logging middleware
# FIXME: CORS origins too permissive in development config
# BUG: Token expiry not checked on WebSocket connections

@app.get("/health")
def health_check():
    # NOTE: Add database connectivity check here
    return {"status": "ok"}

@app.get("/")
def root():
    return {"message": "FastAPI Backend Sample"}
