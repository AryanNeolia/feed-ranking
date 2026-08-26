# Personalized Feed Ranking System

A two-stage ML-powered feed ranking system built with FastAPI, LightGBM, Redis, and SQLite.

## How it works
1. **Retrieval** — SQL query shortlists 50 candidate posts per user
2. **Ranking** — LightGBM model scores candidates by predicted engagement probability
3. **Caching** — Redis caches ranked feeds with 5-minute TTL

## Stack
- Backend: FastAPI + SQLite + Redis
- ML: LightGBM (AUC: 0.973)
- Frontend: React (in progress)

## Setup
```bash
pip install -r requirements.txt
python db/seed.py        # generate database
python ml/train.py       # train model → model.pkl
uvicorn app.main:app --reload  # start API
```