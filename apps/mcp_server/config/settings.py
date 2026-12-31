from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    data_dir: str = "data"
    index_path: str = "data/index/fhir_index.sqlite"
    packages_dir: str = "data/packages"
    fixtures_dir: str = "data/fixtures"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    storage_backend: Literal["sqlite", "postgres", "postgresql"] = "sqlite"
    pg_host: str = "localhost"
    pg_port: int = Field(default=5432, ge=1, le=65535)
    pg_database: str = "fhir_mcp"
    pg_user: str = "fhir_mcp"
    pg_password: SecretStr = SecretStr("")
    allowed_hosts: list[str] = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
    allowed_origins: list[str] = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"]
    model_config = SettingsConfigDict(env_prefix="FHIR_MCP_")
