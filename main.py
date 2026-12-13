from contextlib import asynccontextmanager

from fastapi import FastAPI
from uvicorn import run

from api.risk_factors import risk_factor_router
from api.users import user_router
from core.config import settings
from db.minio import minio_client
from db.redis import redis_client


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await minio_client.close_session()
    await redis_client.aclose()


app = FastAPI(lifespan=lifespan)
app.include_router(risk_factor_router)
app.include_router(user_router)


if __name__ == "__main__":
    run(app, host=settings.APP_HOST, port=settings.APP_PORT)
