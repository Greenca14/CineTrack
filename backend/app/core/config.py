from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        extra = "ignore",
    )

    APP_NAME: str = "CineTrack"
    DEBUG: bool = False

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REFRESH_COOKIE_SECURE: bool | None = None

    DATABASE_URL: str
    REDIS_URL: str

    POISKKINO_API_KEY: str
    POISKKINO_BASE_URL: str = "https://api.poiskkino.dev/v1.4"
    # The demo PoiskKino plan serves only pages 1..10. Raise this after
    # upgrading the plan so the UI can advertise deeper pages.
    POISKKINO_MAX_PAGE: int = 10
    # Without Redis the app keeps working: sessions lose token revocation and
    # the search cache falls back to an in-process cache.
    ALLOW_DEGRADED_AUTH_STORE: bool = True

settings = Settings()