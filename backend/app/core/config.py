from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    #TODO: Change the url, maybe use a env variable for the url
    DATABASE_URL: str = "postgresql+psycopg://user:password@localhost:5432/job_assistant"

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Optional, so the app and the tests start without it; only generating a cover letter needs it
    OPENAI_API_KEY: str | None = None


settings = Settings()
