from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from rag.config.models import AppSettings


class ConfigError(Exception):
    """Raised when a config file is missing, unparseable, or invalid."""


def load_config(path: Path) -> AppSettings:
    if not path.is_file():
        raise ConfigError(f"config file not found: {path}")

    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {path}: {exc}") from exc

    if raw is None:
        raise ConfigError(f"config file is empty: {path}")

    try:
        return AppSettings.model_validate(raw)
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(str(part) for part in err['loc']) or '<root>'}: {err['msg']}"
            for err in exc.errors()
        )
        raise ConfigError(f"invalid config in {path}: {details}") from exc
