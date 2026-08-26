import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "feed.db"

def get_candidates(conn, user_id:int , n:int =50) -> list[int]:

 followed_posts = conn.execute(
        """
        SELECT p.post_id
        FROM posts p
        JOIN social_graph sg
          ON p.author_id = sg.followee_id
        WHERE sg.follower_id = ?
          AND p.created_at >= datetime('now', '-14 days')
        ORDER BY p.created_at DESC
        LIMIT ?
        """,
        (user_id, n),
    ).fetchall()

 popular_posts = conn.execute(
        """
        SELECT p.post_id
        FROM posts p
        WHERE p.created_at >= datetime('now', '-7 days')
        ORDER BY p.like_count DESC
        LIMIT ?
        """,
        (n,),
    ).fetchall()

 recent_posts = conn.execute(
        """
        SELECT p.post_id
        FROM posts p
        ORDER BY p.created_at DESC
        LIMIT ?
        """,
        (n,),
    ).fetchall()

 seen={}

 for pool in [followed_posts,popular_posts,recent_posts]:
  for(post_id,) in pool:
   seen[post_id] =True

 candidates= list(seen.keys())[:n]
 return candidates

if __name__ == "__main__":
 conn=sqlite3.connect(DB_PATH)

 for test_user in [1,2,3]:
  candidates= get_candidates(conn, test_user , n=50)
  print(f"user {test_user}: {len(candidates)} candidates -> {candidates[:5]}...")

  conn.close()