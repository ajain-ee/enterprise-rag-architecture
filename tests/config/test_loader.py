from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from rag.config import ConfigError, load_config

VALID_YAML = """\
ollama:
  base_url: http://localhost:11434
  timeout_seconds: 30
llm:
  model: llama3.1:8b
embedder:
  model: bge-m3
"""


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def valid_path(tmp_path: Path) -> Path:
    return _write(tmp_path, VALID_YAML)


def test_valid_config_loads_with_typed_values(valid_path: Path) -> None:
    settings = load_config(valid_path)

    assert settings.ollama.base_url == "http://localhost:11434"
    assert isinstance(settings.ollama.timeout_seconds, float)
    assert settings.ollama.timeout_seconds == 30
    assert settings.llm.model == "llama3.1:8b"
    assert settings.embedder.model == "bge-m3"


def test_settings_are_immutable(valid_path: Path) -> None:
    settings = load_config(valid_path)

    with pytest.raises(ValidationError):
        settings.llm.model = "other"  # type: ignore[misc]
    assert settings.llm.model == "llama3.1:8b"


def test_missing_field_is_named_in_error(tmp_path: Path) -> None:
    text = VALID_YAML.replace("llm:\n  model: llama3.1:8b", "llm: {}")
    with pytest.raises(ConfigError, match=r"llm\.model: Field required"):
        load_config(_write(tmp_path, text))


def test_wrong_type_is_named_in_error(tmp_path: Path) -> None:
    text = VALID_YAML.replace("timeout_seconds: 30", 'timeout_seconds: "thirty"')
    with pytest.raises(ConfigError, match=r"ollama\.timeout_seconds"):
        load_config(_write(tmp_path, text))


@pytest.mark.parametrize("value", ["0", "-5"])
def test_out_of_range_timeout_is_rejected(tmp_path: Path, value: str) -> None:
    text = VALID_YAML.replace("timeout_seconds: 30", f"timeout_seconds: {value}")
    with pytest.raises(ConfigError, match=r"ollama\.timeout_seconds"):
        load_config(_write(tmp_path, text))


@pytest.mark.parametrize("url", ["localhost:11434", "ftp://host", "http://"])
def test_malformed_base_url_is_rejected(tmp_path: Path, url: str) -> None:
    text = VALID_YAML.replace("http://localhost:11434", url)
    with pytest.raises(ConfigError, match=r"ollama\.base_url"):
        load_config(_write(tmp_path, text))


def test_unknown_key_is_rejected(tmp_path: Path) -> None:
    text = VALID_YAML.replace("  model: llama3.1:8b", "  modle: llama3.1:8b")
    with pytest.raises(ConfigError, match=r"llm\.modle"):
        load_config(_write(tmp_path, text))


def test_missing_file_reports_path(tmp_path: Path) -> None:
    missing = tmp_path / "nope.yaml"
    with pytest.raises(ConfigError, match="nope.yaml"):
        load_config(missing)


def test_invalid_yaml_reports_path(tmp_path: Path) -> None:
    path = _write(tmp_path, "ollama: [unclosed\n")
    with pytest.raises(ConfigError, match=str(path)):
        load_config(path)


def test_empty_file_is_rejected(tmp_path: Path) -> None:
    path = _write(tmp_path, "")
    with pytest.raises(ConfigError, match="empty"):
        load_config(path)


def test_unsafe_yaml_tag_is_not_executed(tmp_path: Path) -> None:
    text = VALID_YAML.replace("bge-m3", "!!python/object/apply:os.getcwd []")
    with pytest.raises(ConfigError, match="invalid YAML"):
        load_config(_write(tmp_path, text))


def test_store_defaults_to_localfs(valid_path: Path) -> None:
    settings = load_config(valid_path)

    assert settings.store.backend == "localfs"
    assert settings.store.localfs.root == Path("data/store")


def test_valid_s3_store_loads(tmp_path: Path) -> None:
    text = VALID_YAML + (
        "store:\n  backend: s3\n  s3:\n    bucket: raw\n    endpoint_url: http://localhost:5000\n"
    )

    settings = load_config(_write(tmp_path, text))

    assert settings.store.backend == "s3"
    assert settings.store.s3 is not None
    assert settings.store.s3.bucket == "raw"


@pytest.mark.parametrize(
    ("store_yaml", "expected"),
    [
        ("store:\n  backend: s3\n", "store.s3.bucket"),
        ("store:\n  backend: s3\n  s3:\n    bucket: ''\n", "store.s3.bucket"),
        ("store:\n  backend: gcs\n", "store.backend"),
        (
            "store:\n  backend: s3\n  s3:\n    bucket: b\n    endpoint_url: ftp://x\n",
            "store.s3.endpoint_url",
        ),
        ("store:\n  backend: s3\n  s3:\n    bucket: b\n    access_key: k\n", "access_key"),
    ],
)
def test_invalid_store_config_is_rejected(tmp_path: Path, store_yaml: str, expected: str) -> None:
    with pytest.raises(ConfigError) as exc:
        load_config(_write(tmp_path, VALID_YAML + store_yaml))

    assert expected in str(exc.value)
