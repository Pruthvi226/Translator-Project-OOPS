from functools import lru_cache
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
import secrets


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore', hide_input_in_errors=True)
    environment: str = 'development'
    database_url: str = 'sqlite:///./fluentflow.db'
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    token_minutes: int = Field(60, ge=1, le=1440)
    gemini_api_key: str = ''
    gemini_model: str = 'gemini-3.5-flash-lite'
    translation_queue_size: int = Field(64, ge=0, le=250)
    translation_queue_seconds: float = Field(2, gt=0, le=10)
    provider_order: str = 'gemini'
    enable_deep_translator: bool = False
    enable_marian: bool = False
    enable_experimental_routing: bool = False
    routing_allowed_user_ids: str = ''
    routing_providers: str = 'gemini,marian'
    routing_timeout: float = Field(18, ge=1, le=60)
    routing_logit_threshold: float = Field(0, ge=-20, le=20)
    enable_nllb: bool = False
    enable_speech: bool = False
    enable_rag: bool = False
    quality_enabled: bool = False
    quality_model: str = Field('structural', pattern='^(structural|char_tfidf)$')
    quality_artifact_path: str = ''
    quality_artifact_sha256: str = ''
    whisper_model: str = 'base'
    provider_timeout: float = Field(30, ge=1, le=120)
    provider_retries: int = Field(1, ge=0, le=3)
    rate_limit: int = Field(30, ge=1)
    max_upload_mb: int = Field(10, ge=1, le=25)
    retention_days: int = Field(30, ge=1)
    cors_origins: str = 'http://localhost:5173'
    frontend_dist: str = ''
    gemini_input_usd_per_million: float | None = None
    gemini_output_usd_per_million: float | None = None

    def routing_allowed(self, user_id):
        allowed = {item.strip() for item in self.routing_allowed_user_ids.split(',') if item.strip()}
        return self.enable_experimental_routing and user_id in allowed

    @field_validator('database_url', mode='before')
    @classmethod
    def postgres_driver(cls, value):
        for prefix in ('postgres://', 'postgresql://'):
            if value.startswith(prefix):
                return 'postgresql+psycopg://' + value[len(prefix):]
        return value

    @model_validator(mode='after')
    def production(self):
        if self.environment == 'production':
            if len(self.jwt_secret) < 32 or self.jwt_secret.startswith('change'):
                raise ValueError('A strong JWT_SECRET is required')
            if 'jwt_secret' not in self.model_fields_set:
                raise ValueError('Set JWT_SECRET explicitly in production')
            if not self.database_url.startswith('postgresql'):
                raise ValueError('Production requires PostgreSQL')
        return self


@lru_cache
def get_settings():
    return Settings()
