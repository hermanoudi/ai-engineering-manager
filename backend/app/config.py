from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Conexões
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "ai_em_assistant"
    rabbitmq_uri: str = "amqp://guest:guest@localhost:5672/"
    redis_uri: str = "redis://localhost:6379/0"

    # Segurança
    gitlab_webhook_secret: str = "change-me-gitlab-secret"
    jwt_secret: str = "change-me-jwt-secret"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 480

    # Seed do usuário inicial
    admin_email: str = "admin@example.com"
    admin_password: str = "change-me"

    # Google Sheets
    google_service_account_file: str = "/secrets/service-account.json"
    sheets_spreadsheet_id: str = ""
    sheets_tab_name: str = "cards-squadiqueijo"

    # Ingestão
    sync_interval_minutes: int = 60
    monitored_branches: str = "main,master"
    gitlab_queue_name: str = "gitlab.events"
    idempotency_ttl_seconds: int = 86400

    # Observabilidade
    otel_exporter_otlp_endpoint: str = ""

    @property
    def monitored_branches_list(self) -> list[str]:
        return [b.strip() for b in self.monitored_branches.split(",") if b.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
