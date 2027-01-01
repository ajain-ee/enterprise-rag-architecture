from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from pdf_helpers import HTML_BYTES, make_pdf, truncated_pdf
from typer.testing import CliRunner

from rag.cli import app
from rag.core.corpus import Registry, load_manifest

runner = CliRunner()
REAL = Path(__file__).resolve().parents[2] / "corpus" / "manifest.csv"
ROWS, _ = load_manifest(REAL)
A, B = ROWS[0], ROWS[1]


@pytest.fixture
def env(tmp_path: Path) -> dict[str, Path]:
    landing = tmp_path / "landing"
    landing.mkdir()
    config = tmp_path / "config.yaml"
    config.write_text(
        "ollama:\n  base_url: http://localhost:11434\n  timeout_seconds: 30\n"
        "llm:\n  model: m\nembedder:\n  model: e\n"
        f"store:\n  backend: localfs\n  localfs:\n    root: {tmp_path / 'store'}\n"
        f"registry:\n  path: {tmp_path / 'r.duckdb'}\n"
        f"ingest:\n  landing_dir: {landing}\n",
        encoding="utf-8",
    )
    return {"config": config, "landing": landing, "registry": tmp_path / "r.duckdb", "store": tmp_path / "store"}


def _sync(env: dict[str, Path]):
    return runner.invoke(
        app, ["corpus", "registry", "sync", "--manifest", str(REAL), "--config", str(env["config"])]
    )


def _ingest(env: dict[str, Path], *extra: str):
    return runner.invoke(app, ["corpus", "ingest", "--config", str(env["config"]), *extra])


def _land(env: dict[str, Path], row, data: bytes) -> None:
    path = env["landing"] / row.filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _objects(env: dict[str, Path]) -> list[str]:
    root = env["store"]
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) if root.exists() else []


def test_first_ingest_stores_v1(env) -> None:
    _sync(env)
    _land(env, A, make_pdf(1))
    _land(env, B, make_pdf(2))

    result = _ingest(env)

    assert result.exit_code == 0, result.output
    assert result.output.count("stored") >= 3  # two lines plus the summary
    assert f"{A.filename}  v1" in result.output
    assert "stored 2, unchanged 0, unregistered 0, quarantined 0, failed 0" in result.output
    assert "23 document(s) with no file" in result.output
    assert len(_objects(env)) == 2


def test_second_run_is_a_noop(env) -> None:
    _sync(env)
    _land(env, A, make_pdf(1))
    _ingest(env)
    before = _objects(env)

    result = _ingest(env)

    assert result.exit_code == 0
    assert "stored 0, unchanged 1" in result.output
    assert _objects(env) == before


def test_edited_file_becomes_v2(env) -> None:
    _sync(env)
    _land(env, A, make_pdf(1))
    _land(env, B, make_pdf(2))
    _ingest(env)
    _land(env, A, make_pdf(3))

    result = _ingest(env)

    assert result.exit_code == 0
    assert f"stored  {A.filename}  v2" in result.output
    assert f"unchanged  {B.filename}" in result.output


def test_unregistered_file_exits_zero(env) -> None:
    _sync(env)
    (env["landing"] / "stray.pdf").write_bytes(b"x")

    result = _ingest(env)

    assert result.exit_code == 0
    assert "unregistered  stray.pdf" in result.output
    assert "unregistered 1" in result.output


def test_missing_registry_gives_hint_and_creates_nothing(env) -> None:
    result = _ingest(env)

    assert result.exit_code == 1
    assert "registry sync" in result.output
    assert not env["registry"].exists()


def test_missing_landing_directory(env) -> None:
    _sync(env)

    result = _ingest(env, "--landing", str(env["landing"] / "nope"))

    assert result.exit_code == 1
    assert "nope" in result.output
    assert "Traceback" not in result.output


def test_failed_file_sets_exit_code(env) -> None:
    _sync(env)
    _land(env, A, make_pdf(1))
    _land(env, B, make_pdf(2))
    key = env["store"] / "raw" / "rbi" / A.document_id / "v1.pdf"
    key.parent.mkdir(parents=True)
    key.write_bytes(b"someone else")

    result = _ingest(env)

    assert result.exit_code == 1
    assert f"failed  {A.filename}" in result.output
    assert f"stored  {B.filename}  v1" in result.output
    assert key.read_bytes() == b"someone else"


def test_registry_override_option(env, tmp_path: Path) -> None:
    other = tmp_path / "other.duckdb"
    runner.invoke(app, ["corpus", "registry", "sync", "--manifest", str(REAL), "--registry", str(other)])
    _land(env, A, make_pdf(1))

    result = _ingest(env, "--registry", str(other))

    assert result.exit_code == 0 and "stored 1" in result.output
    with Registry(other) as reg:
        assert reg.latest_version(A.document_id) is not None


def test_locked_registry_one_line_error(env) -> None:
    _sync(env)
    holder = "import sys,duckdb;c=duckdb.connect(sys.argv[1]);print('ready',flush=True);sys.stdin.readline()"
    proc = subprocess.Popen(
        [sys.executable, "-I", "-c", holder, str(env["registry"])],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert proc.stdout is not None and proc.stdout.readline().strip() == "ready"
        result = _ingest(env)
        assert result.exit_code == 1
        assert "locked" in result.output
        assert "Traceback" not in result.output
    finally:
        assert proc.stdin is not None
        proc.stdin.write("\n")
        proc.stdin.flush()
        proc.wait(timeout=10)


def test_html_renamed_pdf_is_quarantined_with_exit_one(env) -> None:
    _sync(env)
    _land(env, A, HTML_BYTES)
    _land(env, B, make_pdf(1))

    result = _ingest(env)

    assert result.exit_code == 1
    assert f"quarantined  {A.filename}  not_pdf: " in result.output
    assert f"stored  {B.filename}  v1" in result.output
    assert "quarantined 1" in result.output
    objects = _objects(env)
    assert any(o.startswith(f"quarantine/rbi/{A.document_id}/") and o.endswith(".bin") for o in objects)
    assert not any(o.startswith(f"raw/rbi/{A.document_id}/") for o in objects)
    with Registry(env["registry"]) as reg:
        assert reg.latest_version(A.document_id) is None


def test_truncated_pdf_is_quarantined_as_unreadable(env) -> None:
    _sync(env)
    _land(env, A, truncated_pdf())

    result = _ingest(env)

    assert result.exit_code == 1
    assert f"quarantined  {A.filename}  unreadable: " in result.output
    assert "Traceback" not in result.output


def test_corrected_file_is_stored_on_the_next_run(env) -> None:
    _sync(env)
    _land(env, A, HTML_BYTES)
    assert _ingest(env).exit_code == 1
    _land(env, A, make_pdf(1))

    result = _ingest(env)

    assert result.exit_code == 0
    assert f"stored  {A.filename}  v1" in result.output
