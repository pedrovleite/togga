import redis.asyncio as aioredis

from config import settings


async def create_redis() -> aioredis.Redis:
    """Create and return an async Redis client."""
    client = aioredis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
    )
    # Verify connection
    await client.ping()
    return client


async def close_redis(client: aioredis.Redis) -> None:
    """Gracefully close the Redis connection."""
    await client.close()
