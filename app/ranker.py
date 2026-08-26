

import sqlite3
import joblib
from pathlib import Path
import sys


sys.path.append(str(Path(__file__).parent))
from features import get_features

DB_PATH = Path(__file__).parent.parent / "feed.db"
MODEL_PATH = Path(__file__).parent.parent / "ml" / "model.pkl"

model = joblib.load(MODEL_PATH)

FEATURE_COLS = [
    "ctr_7d", "recency_score", "user_post_affinity",
    "social_score", "category_affinity", "post_like_count",
]


def rank(conn, user_id: int, post_ids: list[int]) -> list[dict]:
    """
    Scores and sorts candidate posts for a given user.

    Returns a list of dicts, each with:
      - post_id
      - score  (predicted engagement probability, 0 to 1)
    Sorted by score descending (best post first).
    """
    if not post_ids:
        return []

    feat_df = get_features(conn, user_id, post_ids)

    if feat_df.empty:
        return []

    scores = model.predict_proba(feat_df[FEATURE_COLS])[:, 1]

    feat_df["score"] = scores

    feat_df = feat_df.sort_values("score", ascending=False)

    result = [
        {"post_id": int(row["post_id"]), "score": round(float(row["score"]), 4)}
        for _, row in feat_df.iterrows()
    ]
    return result


if __name__ == "__main__":
    conn = sqlite3.connect(DB_PATH)

    
    sys.path.append(str(Path(__file__).parent))
    from retrieval import get_candidates

    for test_user in [1, 2, 3]:
        candidates = get_candidates(conn, test_user, n=50)
        ranked = rank(conn, test_user, candidates)

        print(f"\nUser {test_user} — top 5 ranked posts:")
        for i, item in enumerate(ranked[:5], 1):
            print(f"  {i}. post_id={item['post_id']}  score={item['score']}")

    conn.close()