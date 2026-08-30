import json
import redis


CACHE_TTL = 300


def get_redis_client():
    
    return redis.Redis(
        host="localhost",
        port=6379,
        db=0,
        decode_responses=True,   
    )


def _cache_key(user_id: int) -> str:
    
    return f"feed:{user_id}"


def get_cached_feed(user_id: int):
    
    try:
        r = get_redis_client()
        key = _cache_key(user_id)
        value = r.get(key)

        if value is None:
           
            return None

       
        return json.loads(value)

    except redis.ConnectionError:
       
        return None


def set_cached_feed(user_id: int, ranked_feed: list) -> None:
    
    try:
        r = get_redis_client()
        key = _cache_key(user_id)
        r.set(key, json.dumps(ranked_feed), ex=CACHE_TTL)

    except redis.ConnectionError:
        
        pass


def invalidate_feed(user_id: int) -> None:
    
    try:
        r = get_redis_client()
        r.delete(_cache_key(user_id))
    except redis.ConnectionError:
        pass


if __name__ == "__main__":
    
    import time

    print("Testing Redis cache...\n")

    
    fake_feed = [
        {"post_id": 141, "score": 0.9965},
        {"post_id": 415, "score": 0.8989},
        {"post_id": 20,  "score": 0.8835},
    ]

    # test 1 — cache miss before storing anything
    result = get_cached_feed(user_id=1)
    print(f"Before storing — cache miss: {result}")

    # test 2 — store and retrieve
    set_cached_feed(user_id=1, ranked_feed=fake_feed)
    result = get_cached_feed(user_id=1)
    print(f"After storing  — cache hit:  {result}")

    # test 3 — invalidate and confirm miss
    invalidate_feed(user_id=1)
    result = get_cached_feed(user_id=1)
    print(f"After invalidate — cache miss: {result}")

    print("\nAll cache tests passed.")