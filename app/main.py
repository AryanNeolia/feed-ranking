import sqlite3
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import retrieval
from . import ranker
from . import cache

DB_PATH = Path(__file__).parent.parent / "feed.db"

app = FastAPI(title="Feed Ranking API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    
    return sqlite3.connect(DB_PATH)


@app.get("/feed/{user_id}")
def get_feed(user_id: int, refresh: bool = False):
    
    
    if not refresh:
        cached = cache.get_cached_feed(user_id)
        if cached is not None:
            return {"user_id": user_id, "source": "cache", "feed": cached}

    
    conn = get_db()
    try:
        candidates = retrieval.get_candidates(conn, user_id, n=50)
        ranked_feed = ranker.rank(conn, user_id, candidates)
    finally:
        conn.close()

    
    cache.set_cached_feed(user_id, ranked_feed)

    return {"user_id": user_id, "source": "fresh", "feed": ranked_feed}


class Event(BaseModel):
    
    user_id: int
    post_id: int
    event_type: str  


@app.post("/event")
def log_event(event: Event):
    
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO events (user_id, post_id, event_type, timestamp) "
            "VALUES (?, ?, ?, ?)",
            (event.user_id, event.post_id, event.event_type, datetime.now().isoformat()),
        )
        conn.commit()
    finally:
        conn.close()

   
    cache.invalidate_feed(event.user_id)

    return {"status": "logged", "event": event}


@app.get("/health")
def health_check():
    """Simple endpoint to confirm the API is running."""
    return {"status": "ok"}