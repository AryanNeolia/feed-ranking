-- feed-ranking/db/schema.sql
-- Run this once to set up the database structure.

CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS posts (
    post_id     INTEGER PRIMARY KEY,
    author_id   INTEGER NOT NULL,
    content     TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    category    TEXT NOT NULL,
    like_count  INTEGER DEFAULT 0,
    FOREIGN KEY (author_id) REFERENCES users(user_id)
);

-- Every click / like / share / skip a user does on a post.
-- This is your training data for the LightGBM model.
CREATE TABLE IF NOT EXISTS events (
    event_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    post_id     INTEGER NOT NULL,
    event_type  TEXT NOT NULL,   -- 'click' | 'like' | 'share' | 'skip'
    timestamp   TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (post_id) REFERENCES posts(post_id)
);

-- Who follows whom. Used for the social_score feature.
CREATE TABLE IF NOT EXISTS social_graph (
    follower_id  INTEGER NOT NULL,
    followee_id  INTEGER NOT NULL,
    PRIMARY KEY (follower_id, followee_id),
    FOREIGN KEY (follower_id) REFERENCES users(user_id),
    FOREIGN KEY (followee_id) REFERENCES users(user_id)
);

-- Indexes that make feature queries fast later.
CREATE INDEX IF NOT EXISTS idx_events_user   ON events(user_id);
CREATE INDEX IF NOT EXISTS idx_events_post   ON events(post_id);
CREATE INDEX IF NOT EXISTS idx_posts_author  ON posts(author_id);
CREATE INDEX IF NOT EXISTS idx_social_follower ON social_graph(follower_id);