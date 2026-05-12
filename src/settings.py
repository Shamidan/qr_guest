from pydantic_settings import BaseSettings, SettingsConfigDict



class Settings(BaseSettings):
    APP_NAME: str = "Hotel Backend"
    DEBUG: bool = True

    DATABASE_URL: str = "sqlite+aiosqlite:///./hotel.db"

    BAR_MOCK_URL: str = "http://localhost:8001"
    SERVICE_MOCK_URL: str = "http://localhost:8002"

    HTTP_TIMEOUT: float = 10.0

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True
    )


settings = Settings()