from redis.asyncio import Redis
from fastapi import Request, HTTPException
import time
from typing import Optional

from app.core.config import settings


class RateLimiter:
    def __init__(self, redis_url: str = settings.REDIS_URL):
        self.redis = Redis.from_url(redis_url, decode_responses=True)
        self.requests_per_minute = 60  # Adjust as needed

    async def is_rate_limited(self, key: str) -> bool:
        """Check if the key has exceeded rate limits."""
        current_time = int(time.time())
        window_start = current_time - 60  # 1 minute window
        
        # Clean old entries
        await self.redis.zremrangebyscore(key, 0, window_start)
        
        # Count requests in current window
        request_count = await self.redis.zcard(key)
        
        if request_count >= self.requests_per_minute:
            return True
            
        # Add current request
        await self.redis.zadd(key, {str(current_time): current_time})
        await self.redis.expire(key, 60)  # Expire key after 1 minute
        
        return False

    async def check_rate_limit(self, request: Request) -> None:
        """Middleware to check rate limits for incoming requests."""
        # Get client IP or API key for rate limiting
        client_ip = request.client.host
        api_key = request.headers.get("X-API-Key", "anonymous")
        
        key = f"rate_limit:{api_key}:{client_ip}"
        
        if await self.is_rate_limited(key):
            raise HTTPException(
                status_code=429, 
                detail="Rate limit exceeded. Please try again later."
            )


# Global rate limiter instance
rate_limiter = RateLimiter()
