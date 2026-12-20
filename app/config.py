from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    test_database_url: str
    demo_auth_origin: str = "http://127.0.0.1:8000"
    demo_cookie_secure: bool = True
    business_timezone: ZoneInfo = ZoneInfo("UTC")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
