from redis.asyncio import Redis

from app.core.exceptions.errors import APIRateLimitError

RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("PEXPIRE", KEYS[1], ARGV[1])
end

local ttl = redis.call("PTTL", KEYS[1])

return {current, ttl}
"""


async def consume_rate_limit(
    redis: Redis,
    key: str,
    limit: int,
    window_seconds: int,
) -> None:
    window_ms = window_seconds * 1000

    result = await redis.eval(
        RATE_LIMIT_SCRIPT,
        1,
        key,
        window_ms,
    )

    request_count = int(result[0])
    ttl_ms = int(result[1])

    if request_count > limit:
        retry_after = max(1, (ttl_ms + 999) // 1000)
        raise APIRateLimitError(retry_after)