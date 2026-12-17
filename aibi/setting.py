import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_MODEL = os.getenv("LLM_MODEL", "gemini-flash-latest")
    USERS_DB_URL = os.getenv("USERS_DB_URL", "sqlite:///users.db")  # accounts, with hashed passwords
    AUTH_REQUIRED = os.getenv("AUTH_REQUIRED", "true").lower() != "false"
    APP_SECRET = os.getenv("APP_SECRET", "")  # signs login tokens; optional
    APP_API_KEY = os.getenv("APP_API_KEY", "")
    REPORT_EVERY_HOURS = float(os.getenv("REPORT_EVERY_HOURS", "0"))
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_FROM = os.getenv("SMTP_FROM", "")
    SMTP_TLS = os.getenv("SMTP_TLS", "true").lower() != "false"
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    REPORT_TO = os.getenv("REPORT_TO", "")
    DATA_SOURCE = os.getenv("DATA_SOURCE", "csv")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    CSV_PATH = os.getenv("CSV_PATH", "examples/sales.csv")
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    DATABASE_TABLE = os.getenv("DATABASE_TABLE", "sales")
