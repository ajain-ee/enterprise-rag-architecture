from __future__ import annotations

from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class OllamaSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    base_url: str
    timeout_seconds: float = Field(gt=0)

    @field_validator("base_url")
    @classmethod
    def _must_be_http_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("must be an http or https URL with a host")
        return value


class LLMSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model: str = Field(min_length=1)
    think: bool = False


class EmbedderSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model: str = Field(min_length=1)


class LocalFsSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    root: Path = Path("data/store")


class S3Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    bucket: str = Field(min_length=1)
    endpoint_url: str | None = None
    region: str | None = None

    @field_validator("endpoint_url")
    @classmethod
    def _must_be_http_url(cls, value: str | None) -> str | None:
        if value is None:
            return value
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("must be an http or https URL with a host")
        return value


class RegistrySettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: Path = Path("data/registry.duckdb")

    @field_validator("path", mode="before")
    @classmethod
    def _not_empty(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            raise ValueError("must not be empty")
        return value


class IngestSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    landing_dir: Path = Path("data/landing")

    @field_validator("landing_dir", mode="before")
    @classmethod
    def _not_empty(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            raise ValueError("must not be empty")
        return value


class StoreSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    backend: Literal["localfs", "s3"] = "localfs"
    localfs: LocalFsSettings = LocalFsSettings()
    s3: S3Settings | None = None

    @model_validator(mode="after")
    def _s3_block_required(self) -> StoreSettings:
        if self.backend == "s3" and self.s3 is None:
            raise ValueError("store.s3.bucket: required when store.backend is 's3'")
        return self


class AppSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ollama: OllamaSettings
    llm: LLMSettings
    embedder: EmbedderSettings
    store: StoreSettings = StoreSettings()
    registry: RegistrySettings = RegistrySettings()
    ingest: IngestSettings = IngestSettings()
