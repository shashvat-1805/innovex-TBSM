"""Runtime configuration, read from environment variables (see .env.example)."""
import os
import secrets
from functools import lru_cache


def _bool(v: str | None, default: bool = False) -> bool:
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    def __init__(self) -> None:
        self.app_name = "INNOVEX"
        self.env = os.getenv("INNOVEX_ENV", "development")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./innovex.db")
        # A fixed secret must be set in production; dev gets a random one per process.
        self.secret_key = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
        self.token_expire_minutes = int(os.getenv("TOKEN_EXPIRE_MINUTES", "720"))
        self.cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
        self.seed_demo = _bool(os.getenv("SEED_DEMO_DATA"), True)
        self.static_dir = os.getenv("STATIC_DIR", os.path.join(os.path.dirname(__file__), "..", "static"))

        # ---- AI provider ----
        # auto -> anthropic if ANTHROPIC_API_KEY, else openai(-compatible) if OPENAI_API_KEY, else local engine
        self.ai_provider = os.getenv("AI_PROVIDER", "auto").lower()
        self.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        self.openai_base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.ai_timeout = float(os.getenv("AI_TIMEOUT_SECONDS", "45"))

    @property
    def is_production(self) -> bool:
        return self.env == "production"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.is_production and not os.getenv("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be set when INNOVEX_ENV=production")
    return s
