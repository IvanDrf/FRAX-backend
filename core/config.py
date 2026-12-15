from pydantic import PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str

    MINIO_HOST: str
    MINIO_PORT: int
    MINIO_USER: str
    MINIO_PASSWORD: str

    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_DB: int

    CATALOG_PAGE_SIZE: PositiveInt
    FEED_SIZE: PositiveInt
    FEED_TTL: PositiveInt
    FEED_LOCK_TIMEOUT: PositiveInt
    DEMO_COUNT: PositiveInt
    DEMO_DB: str

    APP_HOST: str
    APP_PORT: PositiveInt
    SESSION_EXP: PositiveInt
    BUCKET_NAME: str

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def MINIO_URL(self) -> str:
        return f"{self.MINIO_HOST}:{self.MINIO_PORT}"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()  # type: ignore
