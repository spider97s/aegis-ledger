from dataclasses import dataclass
from redis.asyncio import Redis 
from app.config.settings import settings

@dataclass(frozen=True)
class RateLimitResult:
    allowed : bool
    limit : int
    remaining: int
    retry_after: int
    reset_after: int

class RateLimiter:
    #script lua
    _SCRIPT = """
        local count = redis.call("INCR", KEYS[1])

        if count == 1 then
            redis.call("EXPIRE", KEYS[1], ARGV[1])
        end

        local ttl = redis.call("TTL", KEYS[1])

        return {count, ttl}
    """

    def __init__(self, redis_client : Redis, max_requests: int = settings.RATE_LIMIT_REQUESTS, window_seconds: int = settings.RATE_LIMIT_WINDOW):
        if max_requests <= 0:
            raise ValueError("max_requests deve ser positivo.")

        if window_seconds <= 0:
            raise ValueError("window_seconds deve ser positivo.")
        
        self.redis = redis_client
        self.max_requests = max_requests
        self.window_seconds = window_seconds
    
    async def check(self, identifier: str) -> RateLimitResult:

        if not identifier:
            raise ValueError("O identificador não pode ser vazio.")

        key = f"rate_limit:{identifier}"

        count, ttl = await self.redis.eval(
            self._SCRIPT,
            1,
            key,
            self.window_seconds
        )

        allowed = count <= self.max_requests

        return RateLimitResult(
            allowed=allowed,
            limit=self.max_requests,
            remaining=max(0, self.max_requests - count),
            retry_after=max(0, ttl) if not allowed else 0,
            reset_after=max(0, ttl)
        )