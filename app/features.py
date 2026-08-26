import sqlite3
from datetime import datetime
import pandas as pd

def get_recency_score(post_created_at: str)-> float:
    created=datetime.fromisoformat(post_created_at)
    hours_since=(datetime.now()-created).total_seconds()/3600

    return 1/ (hours_since + 1)

def get_ctr_7d(conn, user_id:int, author_id:int)->float:
    row=conn.execute(
        """
        SELECT
            SUM(CASE WHEN e.event_type IN ('click','like','share') THEN 1 ELSE 0 END) as clicks,
            COUNT(*) as impressions
        FROM events e
        JOIN posts p ON e.post_id = p.post_id
        WHERE e.user_id = ?
          AND p.author_id = ?
          AND e.timestamp >= datetime('now', '-7 days')
        """,
        (user_id,author_id)
    ).fetchone()
    clicks,impression=row
    clicks=clicks or 0
    impression= impression or 0
    return clicks/(impression+1)

def get_user_post_affinity(conn,user_id:int , author_id:int)-> float:
    row = conn.execute(
        """
        SELECT
            SUM(CASE WHEN e.event_type IN ('click','like','share') THEN 1 ELSE 0 END) as engaged,
            COUNT(*) as total
        FROM events e
        JOIN posts p ON e.post_id = p.post_id
        WHERE e.user_id = ? AND p.author_id = ?
        """,
        (user_id,author_id),
    ).fetchone()

    engaged,total=row
    engaged=engaged or 0
    total= total or 0 
    return engaged/(total+1)

def get_social_score(conn, user_id :int , author_id:int)->float:
    row=conn.execute(
        "SELECT 1 FROM social_graph WHERE follower_id=? AND followee_id=?",
        (user_id,author_id),
    ).fetchone()

    return 1.0 if row else 0.0

def get_category_affinity(conn,user_id:int,category:str)->float:
    row = conn.execute(
        """
        SELECT
            SUM(CASE WHEN e.event_type IN ('click','like','share') THEN 1 ELSE 0 END) as engaged,
            COUNT(*) as total
        FROM events e
        JOIN posts p ON e.post_id = p.post_id
        WHERE e.user_id = ? AND p.category = ?
        """,
        (user_id, category),
    ).fetchone()
    engaged, total = row
    engaged = engaged or 0
    total = total or 0
    return engaged / (total + 1)

def get_features(conn,user_id:int,post_ids:list[int])-> pd.DataFrame:
    placeholders = ",".join("?" * len(post_ids))
    posts = conn.execute(
        f"SELECT post_id, author_id, created_at, category, like_count "
        f"FROM posts WHERE post_id IN ({placeholders})",
        post_ids,
    ).fetchall()

    rows = []
    for post_id, author_id, created_at, category, like_count in posts:
        rows.append({
            "post_id": post_id,
            "ctr_7d": get_ctr_7d(conn, user_id, author_id),
            "recency_score": get_recency_score(created_at),
            "user_post_affinity": get_user_post_affinity(conn, user_id, author_id),
            "social_score": get_social_score(conn, user_id, author_id),
            "category_affinity": get_category_affinity(conn, user_id, category),
            "post_like_count": like_count,
        })

    return pd.DataFrame(rows)

if __name__ == "__main__":
    
    conn = sqlite3.connect("feed.db")
    test_user_id = 1
    test_post_ids = [p[0] for p in conn.execute(
        "SELECT post_id FROM posts LIMIT 10"
    ).fetchall()]
 
    df = get_features(conn, test_user_id, test_post_ids)
    print(f"Features for user {test_user_id} on {len(test_post_ids)} posts:\n")
    print(df.to_string(index=False))
    print(f"\nShape: {df.shape}")
    conn.close()