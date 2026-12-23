import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)


class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:YOUR_DB_PASSWORD@localhost:5433/flight_finder_db"
    )
    SECRET_KEY: str = os.getenv("SECRET_KEY", "smart_flight_finder_secret_key_dev_2026")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
    FLIGHT_API_PROVIDER: str = os.getenv("FLIGHT_API_PROVIDER", "both")
    AMADEUS_CLIENT_ID: str = os.getenv("AMADEUS_CLIENT_ID", "")
    AMADEUS_CLIENT_SECRET: str = os.getenv("AMADEUS_CLIENT_SECRET", "")
    AMADEUS_BASE_URL: str = os.getenv("AMADEUS_BASE_URL", "")
    AMADEUS_ENV: str = os.getenv("AMADEUS_ENV", "test")
    DUFFEL_API_TOKEN: str = os.getenv("DUFFEL_API_TOKEN", "")
    SERPAPI_API_KEY: str = os.getenv("SERPAPI_API_KEY", "")
    CORS_ORIGINS: list = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
        if origin.strip()
    ]

    def reload_env(self):
        """Re-read .env so manually saved API keys take effect without restarting the server."""
        load_dotenv(dotenv_path=env_path, override=True)
        self.FLIGHT_API_PROVIDER = os.getenv("FLIGHT_API_PROVIDER", self.FLIGHT_API_PROVIDER)
        self.DUFFEL_API_TOKEN = os.getenv("DUFFEL_API_TOKEN", "")
        self.SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "")
        self.AMADEUS_CLIENT_ID = os.getenv("AMADEUS_CLIENT_ID", "")
        self.AMADEUS_CLIENT_SECRET = os.getenv("AMADEUS_CLIENT_SECRET", "")
        self.AMADEUS_BASE_URL = os.getenv("AMADEUS_BASE_URL", "")
        self.AMADEUS_ENV = os.getenv("AMADEUS_ENV", "test")


settings = Settings()
