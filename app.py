import os
from functools import lru_cache
from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from analytics import read, analyze

app = FastAPI(title="DairyIQ", version="1.0")
path = os.getenv("SALES_FILE")
data = read(path)


@app.get("/health")
def health():
    return {"status": "ready"}


@app.get("/api/plan")
@lru_cache(maxsize=24)
def plan(lead: int = Query(2, ge=1, le=3), service: int = Query(90, ge=50, le=99)):
    return {"demo": not bool(path), **analyze(data, lead, service)}


app.mount("/", StaticFiles(directory="web", html=True))
