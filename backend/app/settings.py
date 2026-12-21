"""Configuração por ambiente (variáveis de ambiente, com padrões seguros para desenvolvimento)."""
import os


def _csv(name: str, default: str) -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./horimetro.db")
CORS_ORIGINS = _csv("CORS_ORIGINS", "http://localhost:5173,http://localhost:8080")
MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "5"))
MAX_HOURS_PER_ENTRY = float(os.getenv("MAX_HOURS_PER_ENTRY", "24"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
