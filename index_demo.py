"""Seed the configured database or compare query plans in the demo database."""

import argparse
import asyncio
from secrets import token_urlsafe

from sqlalchemy import text

from core.config import settings
from db.session import engine

SEED = """
WITH owner AS (
    INSERT INTO users (username, password)
    VALUES ('frax-index-demo-' || md5(random()::text), :password)
    RETURNING id
)
INSERT INTO risk_factors
    (name, description, weight, prevalence, publication_status, creator_id, created_at, formated_at, image_url, video_url)
SELECT 'Демо-фактор №' || n, 'Демонстрационные данные FRAX', (100 + n % 101) / 100.0, n % 101,
       'published', owner.id, now(), now(), '/default.png', '/default.mp4'
FROM owner CROSS JOIN generate_series(1, :count) AS n
"""


async def seed() -> None:
    async with engine.begin() as connection:
        await connection.execute(text("SELECT pg_advisory_xact_lock(hashtext('frax-index-demo'))"))
        exists = await connection.scalar(text("SELECT EXISTS (SELECT FROM users WHERE username LIKE 'frax-index-demo-%')"))

        if exists:
            print("Демонстрационные данные уже загружены")
            return

        await connection.execute(text(SEED), {"password": token_urlsafe(), "count": settings.DEMO_COUNT})
        await connection.execute(text("ANALYZE risk_factors"))
        print(settings.DB_NAME, settings.DEMO_COUNT)


async def benchmark() -> None:
    if settings.DB_NAME != settings.DEMO_DB:
        raise ValueError("Запускайте замеры только в демонстрационной БД")

    query = text("""
        EXPLAIN (ANALYZE, BUFFERS)
        SELECT f.*, (SELECT count(*) FROM likes l WHERE l.risk_factor_id = f.id) AS likes
        FROM risk_factors f
        WHERE publication_status = 'published' AND weight > :weight
        ORDER BY weight, id LIMIT :size
    """)

    async with engine.connect() as connection:
        for indexed in (True, False):
            if not indexed:
                await connection.execute(text("DROP INDEX ix_factors_status_weight_id"))

            print("С индексом" if indexed else "Без индекса")
            rows = await connection.scalars(query, {"weight": 1.9, "size": settings.CATALOG_PAGE_SIZE + 1})
            print(*rows, sep="\n")

        await connection.rollback()


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("seed", "benchmark"))
    args = parser.parse_args()

    try:
        await (seed() if args.action == "seed" else benchmark())
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
