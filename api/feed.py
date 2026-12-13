from uuid import UUID, uuid4

from fastapi import Request, Response
from redis.asyncio import Redis
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from models.risk_factor import PublicationStatus, RiskFactor


async def feed_factor(
    session: AsyncSession,
    redis: Redis,
    request: Request,
    response: Response,
    user_id: int | None,
    current: int | None,
    advance: bool,
) -> int | None:
    try:
        token = UUID(request.cookies.get("feed_id", ""))
    except ValueError:
        token = uuid4()
        response.set_cookie("feed_id", str(token), httponly=True, samesite="lax")

    key = f"feed:{user_id or 'guest'}:{token}"
    cursor = f"{key}:position"
    response.headers["Cache-Control"] = "private, no-store"

    async with redis.lock(f"{key}:lock", timeout=settings.FEED_LOCK_TIMEOUT):
        position = int(await redis.get(cursor) or 0)
        if advance and current is not None:
            rank = await redis.zrank(key, str(current))
            if isinstance(rank, int) and rank == position:
                position = rank + 1

        published = select(RiskFactor.id).where(RiskFactor.publication_status == PublicationStatus.PUBLISHED)
        remaining = await redis.zrange(key, position, -1)
        selected = None

        if remaining:
            ids = [int(value) for value in remaining if isinstance(value, (bytes, str))]
            available = set(await session.scalars(published.where(RiskFactor.id.in_(ids))))
            for index, candidate in enumerate(ids, position):
                if candidate in available:
                    position, selected = index, candidate
                    break

        if selected is None:
            ids = list(await session.scalars(published.order_by(func.random()).limit(settings.FEED_SIZE)))
            if not ids:
                await redis.delete(key, cursor)
                return None

            if advance and len(ids) > 1 and ids[0] == current:
                ids[0], ids[1] = ids[1], ids[0]

            position, selected = 0, ids[0]
            async with redis.pipeline() as pipe:
                pipe.delete(key)
                pipe.zadd(key, {str(value): i for i, value in enumerate(ids, 1)})
                pipe.expire(key, settings.FEED_TTL)
                pipe.setex(cursor, settings.FEED_TTL, position)
                await pipe.execute()
        else:
            await redis.expire(key, settings.FEED_TTL)
            await redis.setex(cursor, settings.FEED_TTL, position)

        return current if current is not None and not advance else selected
