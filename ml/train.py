import sqlite3
import sys
from pathlib import Path
import joblib
import lightgbm as lgb
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

sys.path.append(str(Path(__file__).parent.parent / "app"))
from features import get_features
DB_PATH = Path(__file__).parent.parent / "feed.db"
MODEL_PATH = Path(__file__).parent / "model.pkl"
POSITIVE_EVENTS = {"click", "like", "share"}

def biuld_training_set(conn)-> pd.DataFrame:
    events=conn.execute(
        "SELECT user_id, post_id, event_type from events"
    ).fetchall()

    print(f"Building train data from {len(events)} events")

    row=[]

    from collections import defaultdict

    by_user=defaultdict(list)
    for user_id , post_id, event_type in events:
        by_user[user_id].append((post_id,event_type))

    for i, (user_id,post_events) in enumerate(by_user.items()):
        post_ids=[pid for pid, _ in post_events]
        feat_df=get_features(conn, user_id,post_ids)
        feat_df=feat_df.set_index("post_id")

        for post_id, event_type in post_events:
            if post_id not in feat_df.index:
             continue

            feat_row=feat_df.loc[post_id].to_dict()
            feat_row["label"]=1 if event_type in POSITIVE_EVENTS else 0 
            row.append(feat_row)

    if (i + 1) % 20 == 0:
         print(f"  processed {i + 1}/{len(by_user)} users")

    return pd.DataFrame(row)
def main():
    conn = sqlite3.connect(DB_PATH)
 
    df = biuld_training_set(conn)
    print(f"\nTraining set shape: {df.shape}")
    print(f"Label balance:\n{df['label'].value_counts()}\n")
 
    feature_cols = [
        "ctr_7d", "recency_score", "user_post_affinity",
        "social_score", "category_affinity", "post_like_count",
    ]
    X = df[feature_cols]
    y = df["label"]
 
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
 
    model = lgb.LGBMClassifier(
        n_estimators=110,
        learning_rate=0.05,
        num_leaves=20,
        random_state=42,
        verbosity=-1,
    )
    model.fit(X_train, y_train)

    train_auc = roc_auc_score(y_train, model.predict_proba(X_train)[:, 1])
    test_auc = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
    print(f"Train AUC: {train_auc:.3f}")
    print(f"Test AUC:  {test_auc:.3f}")
 
    print("\nFeature importances:")
    importances = sorted(
        zip(feature_cols, model.feature_importances_),
        key=lambda x: -x[1],
    )
    for name, score in importances:
        print(f"  {name}: {score}")
 
    
    joblib.dump(model, MODEL_PATH)
    print(f"\nModel saved to {MODEL_PATH}")
 
    conn.close()


if __name__=="__main__":
   main()
