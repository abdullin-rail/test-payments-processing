from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "payments-service"
    api_key: str = "dev-secret-key"

    db_host: str = "postgres"
    db_port: int = 5432
    db_user: str = "payments"
    db_password: str = "payments"
    db_name: str = "payments"

    rabbitmq_url: str = "amqp://guest:guest@rabbitmq:5672/"
    outbox_poll_seconds: float = 1.0

    webhook_retries: int = 3
    webhook_retry_base_delay_seconds: float = 1.0

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


settings = Settings()
