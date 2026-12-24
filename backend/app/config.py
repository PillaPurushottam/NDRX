"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # TMS sandbox
    tms_base_url: str = "https://d2fx6o52qv8n2b.cloudfront.net"
    tms_api_key: str = ""

    # LLM provider (configurable; do not hardcode a single provider into logic)
    llm_provider: str = "gnani"  # stub | gnani
    llm_model: str = "evon-v3.5"
    llm_api_key: str = ""
    llm_base_url: str = ""

    # Gnani AI configuration
    gnani_api_key: str = ""
    gnani_base_url: str = "https://api.vachana.ai"
    gnani_llm_model: str = "evon-v3.5"
    gnani_stt_model: str = "prisma-v3.0"
    gnani_tts_model: str = "timbre-v3.0"
    gnani_tts_voice: str = "Shivani"

    # Outbound calling - DISABLED by default for safety
    outbound_calls_enabled: bool = False
    outbound_call_max_retries: int = 2
    outbound_call_start_hour: int = 9
    outbound_call_end_hour: int = 18

    # Application
    app_env: str = "development"
    eval_mode: bool = False
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    api_key: str = ""
    database_path: str = "ndr_rescue.db"

    # Rate limiting for TMS (30 requests per minute per key)
    tms_rate_limit_per_minute: int = 30

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @model_validator(mode="after")
    def validate_runtime_safety(self):
        if self.outbound_calls_enabled:
            raise ValueError("OUTBOUND_CALLS_ENABLED must remain false; only mock telephony is supported")
        if self.app_env.lower() == "production":
            if len(self.api_key) < 32:
                raise ValueError("API_KEY must contain at least 32 characters in production")
            if not self.tms_api_key:
                raise ValueError("TMS_API_KEY is required in production")
            if self.llm_provider == "gnani" and not self.gnani_api_key:
                raise ValueError("GNANI_API_KEY is required when LLM_PROVIDER=gnani")
        return self


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
