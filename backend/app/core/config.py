
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


_BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Database
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "placementpilot_db"
    DB_USER: str = "postgres"
    DB_PASSWORD: str

    # JWT authentication
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Refresh tokens
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REFRESH_TOKEN_COOKIE_SECURE: bool = False
    REFRESH_TOKEN_COOKIE_SAMESITE: str = "lax"

    # Email configuration
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    SMTP_FROM_EMAIL: str
    SMTP_FROM_NAME: str = "PlacementPilot"

    # Email verification
    EMAIL_VERIFICATION_EXPIRE_HOURS: int = 24

    # Password reset
    PASSWORD_RESET_EXPIRE_MINUTES: int = 60

    # Backend and frontend URLs
    BACKEND_BASE_URL: str = "http://127.0.0.1:8000"
    FRONTEND_BASE_URL: str = "http://localhost:5173"

    # Resume files are stored on disk. The database keeps metadata only.
    RESUME_STORAGE_DIR: str = str(_BACKEND_ROOT / "storage" / "resumes")
    RESUME_MAX_BYTES: int = 5 * 1024 * 1024
    RESUME_MAX_COUNT: int = 3

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
