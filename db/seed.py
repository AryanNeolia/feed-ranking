"""
feed-ranking/db/seed.py

Generates realistic-looking synthetic data so you have something to build
and test against before any real users exist.

Run with:  python db/seed.py
Produces:  feed-ranking/feed.db
"""

import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker

fake = Faker()
random.seed(42)  # reproducible data — same seed = same dataset every run

# --- config -----------------------------------------------------------
N_USERS = 100
N_POSTS = 500
N_EVENTS = 5000
CATEGORIES = ["tech", "sport", "news", "food", "music", "travel"]
EVENT_TYPES = ["click", "like", "share", "skip"]
# weighted so "skip" is most common — realistic feed behavior
EVENT_WEIGHTS = [0.25, 0.15, 0.05, 0.55]

DB_PATH = Path(__file__).parent.parent / "feed.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def random_timestamp(days_back=30):
    """Random datetime within the last `days_back` days, as ISO string."""
    delta = timedelta(
        days=random.randint(0, days_back),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return (datetime.now() - delta).isoformat()


def main():
    # Fresh start every time you re-run this script.
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text())

    # --- users ----------------------------------------------------------
    users = []
    for uid in range(1, N_USERS + 1):
        users.append((uid, fake.name(), random_timestamp(days_back=180)))
    conn.executemany("INSERT INTO users VALUES (?, ?, ?)", users)
    print(f"Inserted {len(users)} users")

    # --- posts ------------------------------------------------------------
    posts = []
    for pid in range(1, N_POSTS + 1):
        author_id = random.randint(1, N_USERS)
        posts.append((
            pid,
            author_id,
            fake.sentence(nb_words=12),
            random_timestamp(days_back=14),  # posts are more recent than users
            random.choice(CATEGORIES),
            random.randint(0, 300),  # like_count
        ))
    conn.executemany("INSERT INTO posts VALUES (?, ?, ?, ?, ?, ?)", posts)
    print(f"Inserted {len(posts)} posts")

    # --- social_graph -----------------------------------------------------
    # Each user follows 3-15 random other users (not themselves).
    edges = set()
    for uid in range(1, N_USERS + 1):
        n_follows = random.randint(3, 15)
        possible = [u for u in range(1, N_USERS + 1) if u != uid]
        followees = random.sample(possible, min(n_follows, len(possible)))
        for f in followees:
            edges.add((uid, f))
    conn.executemany("INSERT INTO social_graph VALUES (?, ?)", list(edges))
    print(f"Inserted {len(edges)} social_graph edges")

    # --- events -------------------------------------------------------------
    # Build a slight bias: users click more on posts from people they follow,
    # and more on posts in categories they've engaged with before.
    # This bias is what gives your LightGBM model something real to learn.
    follow_map = {}
    for follower, followee in edges:
        follow_map.setdefault(follower, set()).add(followee)

    user_category_pref = {
        uid: random.choice(CATEGORIES) for uid in range(1, N_USERS + 1)
    }

    events = []
    for _ in range(N_EVENTS):
        uid = random.randint(1, N_USERS)
        post = random.choice(posts)
        pid, author_id, _, _, category, _ = post

        follows_author = author_id in follow_map.get(uid, set())
        likes_category = category == user_category_pref[uid]

        # bias the event type based on these two signals
        if follows_author and likes_category:
            event_type = random.choices(EVENT_TYPES, weights=[0.45, 0.30, 0.15, 0.10])[0]
        elif follows_author or likes_category:
            event_type = random.choices(EVENT_TYPES, weights=[0.30, 0.20, 0.08, 0.42])[0]
        else:
            event_type = random.choices(EVENT_TYPES, weights=EVENT_WEIGHTS)[0]

        events.append((uid, pid, event_type, random_timestamp(days_back=7)))

    conn.executemany(
        "INSERT INTO events (user_id, post_id, event_type, timestamp) VALUES (?, ?, ?, ?)",
        events,
    )
    print(f"Inserted {len(events)} events")

    conn.commit()

    # --- quick sanity check ---------------------------------------------
    print("\nSanity check:")
    for table in ["users", "posts", "events", "social_graph"]:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table}: {count} rows")

    print("\nEvent type breakdown:")
    for row in conn.execute(
        "SELECT event_type, COUNT(*) FROM events GROUP BY event_type ORDER BY 2 DESC"
    ):
        print(f"  {row[0]}: {row[1]}")

    conn.close()
    print(f"\nDone. Database written to {DB_PATH}")


if __name__ == "__main__":
    main()