import pathlib

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    pg_dsn: str | None = None
    postgresql_addon_uri: str | None = Field(
        default=None,
        validation_alias="POSTGRESQL_ADDON_URI",
    )
    engine_echo: bool = False
    logging_configuration_file: pathlib.Path
    private_api_token: str
    public_api_token: str
    metrics_username: str | None = None
    metrics_password: str | None = None
    cutoff_days: int = 30

    embedding_hf_repo_id: str = "gregco/balance-tes-haters-classifier"
    embedding_threshold: float = 0.3
    embedding_max_batch_size: int = 64
    embedding_batch_timeout_s: float = 0.05

    model_config = SettingsConfigDict(env_prefix="BTH_")

    @model_validator(mode="after")
    def resolve_database_dsn(self):
        if self.postgresql_addon_uri:
            self.pg_dsn = self.postgresql_addon_uri

        if self.pg_dsn is None:
            raise ValueError(
                "A database DSN is required in BTH_PG_DSN or POSTGRESQL_ADDON_URI"
            )

        if self.pg_dsn.startswith("postgresql://"):
            self.pg_dsn = "postgresql+asyncpg://" + self.pg_dsn.removeprefix(
                "postgresql://"
            )

        return self
