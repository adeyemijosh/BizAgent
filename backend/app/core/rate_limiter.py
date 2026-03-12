import redis.asyncio as redis
from fastapi import HTTPException

from app.core.config import settings

# Requests per minute per plan
PLAN_LIMITS = {
    "starter":    20,
    "pro":        100,
    "enterprise": 1000,
}

redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


class RateLimiter:
    @staticmethod
    async def check(api_key: str, plan: str = "starter") -> int:
        """Check rate limit. Raises 429 if exceeded."""
        limit = PLAN_LIMITS.get(plan, 20)
        key = f"rate:{api_key}"

        pipe = redis_client.pipeline()
        await pipe.incr(key)
        await pipe.expire(key, 60)
        results = await pipe.execute()

        count = results[0]
        if count > limit:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Your {plan} plan allows {limit} requests/minute.",
                headers={
                    "Retry-After": "60",
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                },
            )
        return count