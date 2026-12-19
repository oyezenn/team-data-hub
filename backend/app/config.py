from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    database_url: str = Field(..., alias="DATABASE_URL")
    google_client_id: str | None = Field(default=None, alias="GOOGLE_CLIENT_ID")
    google_client_secret: str | None = Field(default=None, alias="GOOGLE_CLIENT_SECRET")
    session_secret: str = Field(..., alias="SESSION_SECRET")
    enable_demo_auth: bool = Field(default=True, alias="ENABLE_DEMO_AUTH")
    github_token: str | None = Field(default=None, alias="GITHUB_TOKEN")
    llm_api_key: str | None = Field(default=None, alias="LLM_API_KEY")
    sync_cron_secret: str | None = Field(default=None, alias="SYNC_CRON_SECRET")


settings = Settings()
