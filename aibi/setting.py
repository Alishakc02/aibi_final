import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_MODEL = os.getenv("LLM_MODEL", "claude-sonnet-5-5")
    APP_USERNAME = os.getenv("APP_USERNAME", "admin")
    APP_PASSWORD = os.getenv("APP_PASSWORD", "")
    VIEWER_USERNAME = os.getenv("VIEWER_USERNAME", "viewer")
    VIEWER_PASSWORD = os.getenv("VIEWER_PASSWORD", "")
    VIEWER_REGION = os.getenv("VIEWER_REGION", "")
    APP_API_KEY = os.getenv("APP_API_KEY", "")
    REPORT_EVERY_HOURS = float(os.getenv("REPORT_EVERY_HOURS", "0"))
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    REPORT_TO = os.getenv("REPORT_TO", "")
    DATA_SOURCE = os.getenv("DATA_SOURCE", "csv")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    CSV_PATH = os.getenv("CSV_PATH", "examples/sales.csv")
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    DATABASE_TABLE = os.getenv("DATABASE_TABLE", "sales")
