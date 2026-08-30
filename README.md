# Personalized Feed Ranking System

A two-stage feed ranking backend, similar in structure to how LinkedIn,
Twitter, and Instagram rank content — a fast SQL-based retrieval step
narrows candidates, then a trained LightGBM model ranks them by predicted
user engagement.

**Status:** Backend complete and fully functional. React frontend in
progress as the next phase.

---

## What it does

Given a `user_id`, the API returns a personalized, ranked list of posts —
ordered by predicted probability that the user will engage (click, like,
or share) with each one.

```
GET /feed/1

{
  "user_id": 1,
  "source": "fresh",
  "feed": [
    { "post_id": 359, "score": 0.9965 },
    { "post_id": 415, "score": 0.8989 },
    { "post_id": 20,  "score": 0.8835 }
  ]
}
```

A second call to the same endpoint returns `"source": "cache"` — served
from Redis in under 10ms instead of recomputing the ranking.

---

## Architecture

**Two-stage pipeline:**

1. **Retrieval** (`retrieval.py`) — a SQL query narrows ~500 posts down to
   50 candidates per user, combining three signals: posts from followed
   authors, globally trending posts, and a recency fallback for cold-start
   users.
2. **Ranking** (`ranker.py`) — the 50 candidates are scored by a trained
   LightGBM model and sorted by predicted engagement probability.

This split matters for the same reason it matters at scale: ranking is
expensive (it runs an ML model), retrieval is cheap (it's a SQL query).
Only running the expensive step on a short-listed 50 candidates instead
of the full catalog is what keeps real feed-ranking systems fast.

**Caching:** Redis stores each user's ranked feed for 5 minutes (TTL).
When a user logs an interaction via `POST /event`, their cached feed is
immediately invalidated, so the next request reflects their latest
behavior rather than serving stale results.

**Feature/model split:** `features.py` is shared between training
(`train.py`) and serving (`ranker.py`) — the same feature computation
logic runs in both places. This avoids training/serving skew, a common
production bug where offline and online feature logic quietly drift
apart and silently degrade model performance.

```
Request
   |
   v
GET /feed/{user_id}  ---->  Redis cache check
                                 |
                        hit -----+----- miss
                         |               |
                    return cached   retrieval.py (SQL, 50 candidates)
                                          |
                                    features.py (6 signals per post)
                                          |
                                    ranker.py + model.pkl (score + sort)
                                          |
                                    cache.py (store, 5 min TTL)
                                          |
                                    return ranked feed
```

---

## The 6 features

| Feature | What it measures | 
|---|---|
| `ctr_7d` | User's click-through rate on this author, last 7 days |
| `recency_score` | How fresh the post is (`1 / (hours_since + 1)`) |
| `user_post_affinity` | User's all-time engagement rate with this author |
| `social_score` | Whether the user follows this author (1.0 / 0.0) |
| `category_affinity` | User's engagement rate with this post's category |
| `post_like_count` | Global popularity of the post |

Labels for training: `click` / `like` / `share` → `1`, `skip` → `0` —
turning ranking into a binary classification problem where the model's
predicted probability becomes the ranking score.

---

## Model performance

Trained on 5,000 synthetic interaction events across 100 users and 500
posts (`db/seed.py`).

| Metric | Score |
|---|---|
| Train AUC | 0.986 |
| Test AUC | 0.973 |

**Top features by importance:** `post_like_count`, `recency_score`,
`category_affinity`.

**A known, deliberate limitation:** this AUC is unrealistically high
because the synthetic data has a clean, injected bias (users engage more
with followed authors and preferred categories). On real, noisier user
behavior, a more realistic AUC for this kind of task is typically
0.65–0.75. Real interaction datasets at this scale aren't publicly
available — companies treat them as sensitive, proprietary data — so
this project uses synthetic data with a realistic bias structure instead
of pure random noise, which would have given the model nothing to learn.

---

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| API | FastAPI | Async, automatic docs, standard for ML model serving |
| ML | LightGBM | Fast on tabular features, built-in feature importances |
| Database | SQLite | Data is relational (foreign keys, JOINs) — no need for a server for this scale |
| Cache | Redis | Standard in-memory cache for repeated read-heavy requests |
| Serialization | Joblib | Saves/loads the trained model without retraining on every server start |

---

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/feed/{user_id}` | Returns the ranked feed for a user |
| GET | `/feed/{user_id}?refresh=true` | Bypasses cache, forces a fresh ranking |
| POST | `/event` | Logs a user interaction, invalidates their cached feed |
| GET | `/health` | Health check |

Interactive docs available at `/docs` once the server is running.

---

## Setup

```bash
# clone and enter the project
git clone https://github.com/AryanNeolia/feed-ranking.git
cd feed-ranking

# create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux

# install dependencies
pip install -r requirements.txt

# start Redis (requires Docker)
docker run -d -p 6379:6379 --name redis redis

# generate the database
python db/seed.py

# train the model
python ml/train.py

# start the API
uvicorn app.main:app --reload
```

Visit `http://localhost:8000/docs` to test the endpoints interactively.

---

## Project structure

```
feed-ranking/
├── app/
│   ├── main.py         # FastAPI app — endpoints and request handling
│   ├── retrieval.py     # Stage 1: SQL candidate retrieval
│   ├── ranker.py        # Stage 2: LightGBM scoring and sorting
│   ├── features.py       # Shared feature engineering (train + serve)
│   └── cache.py          # Redis caching layer
├── db/
│   ├── schema.sql        # Table definitions
│   └── seed.py            # Synthetic data generator
├── ml/
│   ├── train.py            # Model training + evaluation
│   └── model.pkl            # Trained model (generated, gitignored)
└── requirements.txt
```

---

## Known limitations and next steps

- **Synthetic training data** — no publicly available real-world feed
  interaction dataset exists at usable scale; AUC is not representative
  of real-world performance for this reason.
- **`social_score` is binary** — limits how much a decision tree can
  learn from it. A continuous version (e.g. interaction frequency with
  a followed author) would likely be more informative.
- **No frontend yet** — currently testable via FastAPI's `/docs` UI.
  A React frontend is in progress as the next phase.
- **Single-instance Redis** — no cluster/replication; fine for a
  portfolio project, would need addressing at production scale.
