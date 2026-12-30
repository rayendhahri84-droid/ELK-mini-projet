"""Redis cache and rate limiting helpers."""
import json

from config import CACHE_TTL, REDIS_DB, REDIS_HOST, REDIS_PORT


def get_client():
    import redis

    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)


def cached_search(key, producer):
    client = get_client()
    cached = client.get(key)
    if cached:
        return json.loads(cached)
    value = producer()
    client.setex(key, CACHE_TTL, json.dumps(value, default=str))
    return value


def allow_request(user, limit=60):
    """Simple fixed-window rate limiter: max `limit` requests per minute."""
    from datetime import datetime, timezone

    minute = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
    key = f"ratelimit:{user}:{minute}"
    client = get_client()
    current = client.incr(key)
    if current == 1:
        client.expire(key, 60)
    return current <= limit
