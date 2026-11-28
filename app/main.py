import os
from contextlib import asynccontextmanager

import psycopg
import redis
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://atlas_user:atlas_pass@localhost:5432/atlas_db")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

db_connection = None
cache_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_connection, cache_client
    db_connection = psycopg.connect(DATABASE_URL)
    db_connection.autocommit = True
    cache_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    with db_connection.cursor() as cursor:
        cursor.execute("CREATE TABLE IF NOT EXISTS items (id SERIAL PRIMARY KEY, name TEXT NOT NULL)")
    yield
    if db_connection:
        db_connection.close()
    if cache_client:
        cache_client.close()


app = FastAPI(title="Project Atlas API", lifespan=lifespan)


class ItemIn(BaseModel):
    name: str


@app.get("/")
def root():
    return {"service": "project-atlas", "environment": os.getenv("APP_ENV", "unknown")}


@app.get("/health")
def health():
    try:
        with db_connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        cache_client.ping()
        return {"status": "ok", "postgres": "ok", "redis": "ok"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/items")
def create_item(item: ItemIn):
    try:
        with db_connection.cursor() as cursor:
            cursor.execute("INSERT INTO items (name) VALUES (%s) RETURNING id", (item.name,))
            item_id = cursor.fetchone()[0]
        cache_client.incr("atlas:item_requests")
        return {"id": item_id, "name": item.name}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/items")
def list_items():
    try:
        with db_connection.cursor() as cursor:
            cursor.execute("SELECT id, name FROM items ORDER BY id")
            rows = cursor.fetchall()
        cache_count = cache_client.get("atlas:item_requests") or "0"
        return {"items": [{"id": row[0], "name": row[1]} for row in rows], "request_count": int(cache_count)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
