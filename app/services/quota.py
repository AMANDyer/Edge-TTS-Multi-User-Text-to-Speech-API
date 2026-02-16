import redis.asyncio as aioredis
from datetime import datetime
from fastapi import HTTPException, status
from app.config import settings
from app.models.db import User

# Single Redis client (shared across the app)
redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)


async def check_and_increment_quota(user: User, characters: int) -> int:
    """
    Check if user has enough monthly characters left.
    If yes → increment the counter in Redis.
    If no → raise 429 error.
    
    Returns: current total used this month
    """
    if characters <= 0:
        return 0  # no-op for empty text

    now = datetime.utcnow()
    month_key = f"quota:monthly:{user.id}:{now.strftime('%Y-%m')}"

    # Get current usage (0 if key doesn't exist)
    current_used_str = await redis_client.get(month_key)
    current_used = int(current_used_str) if current_used_str else 0

    # Check against user's limit
    if current_used + characters > user.monthly_limit_chars:
        remaining = user.monthly_limit_chars - current_used
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Monthly character limit exceeded. Used: {current_used}/{user.monthly_limit_chars}. Remaining: {remaining}"
        )

    # Increment atomically
    new_total = await redis_client.incrby(month_key, characters)

    # Set expiration ~40 days (so old months clean up automatically)
    await redis_client.expire(month_key, 3456000)  # 40 * 24 * 3600

    return new_total