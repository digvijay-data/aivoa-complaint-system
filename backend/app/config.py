"""Settings from environment variables (or backend/.env)."""

import os

from dotenv import load_dotenv

load_dotenv()

# PostgreSQL in production, e.g. postgresql+psycopg2://user:pass@localhost:5432/complaints
# Falls back to a local SQLite file so the API runs with zero setup.
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./complaints.db"

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if o.strip()]

MAX_COMPLAINT_CHARS = 20_000
MAX_PDF_BYTES = 5 * 1024 * 1024
