"""Configuração por ambiente (variáveis de ambiente, com padrões seguros para desenvolvimento)."""
import os
import secrets


def _csv(name: str, default: str) -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///./horimetro.db")
    # Provedores como Render e Heroku entregam "postgres://" ou "postgresql://".
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


ENV = os.getenv("ENV", "development").lower()
IS_PRODUCTION = ENV == "production"

DATABASE_URL = _database_url()
CORS_ORIGINS = _csv("CORS_ORIGINS", "http://localhost:5173,http://localhost:8080")
MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "5"))
MAX_HOURS_PER_ENTRY = float(os.getenv("MAX_HOURS_PER_ENTRY", "24"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

SECRET_KEY = os.getenv("SECRET_KEY", "")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "480"))
LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "900"))

BOOTSTRAP_ORG_NAME = os.getenv("BOOTSTRAP_ORG_NAME", "Minha Empresa")
BOOTSTRAP_ADMIN_EMAIL = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "")
BOOTSTRAP_ADMIN_PASSWORD = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")

MIN_PASSWORD_LENGTH = 10

if not SECRET_KEY:
    if IS_PRODUCTION:
        raise RuntimeError("SECRET_KEY é obrigatória quando ENV=production (use: openssl rand -hex 32)")
    SECRET_KEY = secrets.token_urlsafe(48)  # só desenvolvimento: sessões invalidam ao reiniciar
elif IS_PRODUCTION and len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY deve ter ao menos 32 caracteres em produção")
