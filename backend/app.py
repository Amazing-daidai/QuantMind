from pathlib import Path

import psycopg
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def database_available() -> bool:
    try:
        with psycopg.connect(connect_timeout=2, autocommit=True, options="-c statement_timeout=2000") as connection:
            return connection.execute("SELECT 1").fetchone() == (1,)
    except psycopg.Error:
        return False


@app.get("/ready")
def ready(response: Response) -> dict[str, str]:
    response.headers["Cache-Control"] = "no-store"
    if not database_available():
        response.status_code = 503
        return {"status": "not_ready", "database": "unavailable"}
    return {"status": "ready", "database": "connected"}


web = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if web.is_dir():
    app.mount("/", StaticFiles(directory=web, html=True))
