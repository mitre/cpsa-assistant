# © 2026 The MITRE Corporation. All Rights Reserved.

from pathlib import Path
import sqlite3
import tomllib

from typer.testing import CliRunner

from cpsa_assistant.cli.main import app
from cpsa_assistant.database.initialize import initialize_database
from cpsa_assistant.workspace import get_project_root


def test_init_creates_portable_workspace_and_preserves_user_files(tmp_path):
    workspace = tmp_path / "workspace"
    result = CliRunner().invoke(app, ["init", "--directory", str(workspace)])
    assert result.exit_code == 0, result.output
    config = tomllib.loads((workspace / "config/databases.toml").read_text())
    assert all(not Path(path).is_absolute() for path in config["databases"].values())
    prompts = tomllib.loads((workspace / "config/prompts.toml").read_text())
    for section in ("prompts", "agentic_prompts"):
        assert all((workspace / path).is_file() for path in prompts[section].values())
    assert (workspace / ".env.example").is_file()
    assert not (workspace / ".env").exists()

    (workspace / "config/databases.toml").write_text("user database configuration")
    (workspace / "prompts/basic.txt").write_text("user prompt")
    result = CliRunner().invoke(app, ["init", "--directory", str(workspace)])
    assert result.exit_code == 0
    assert (workspace / "config/databases.toml").read_text() == "user database configuration"
    assert (workspace / "prompts/basic.txt").read_text() == "user prompt"


def test_explicit_workspace_takes_precedence(tmp_path, monkeypatch):
    monkeypatch.setenv("CPSA_ASSISTANT_HOME", str(tmp_path / "configured"))
    monkeypatch.chdir(tmp_path)
    assert get_project_root() == tmp_path / "configured"


def test_current_workspace_takes_precedence_over_source_checkout(tmp_path, monkeypatch):
    monkeypatch.delenv("CPSA_ASSISTANT_HOME", raising=False)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/prompts.toml").touch()
    monkeypatch.chdir(tmp_path)
    assert get_project_root() == tmp_path


def test_packaged_defaults_match_repository_sources():
    root = Path(__file__).resolve().parents[2]
    resources = root / "src/cpsa_assistant/resources"
    sources = [*root.joinpath("prompts").rglob("*.txt"), root / ".env.example",
               root / "config/prompts.toml"]
    for source in sources:
        assert (resources / source.relative_to(root)).read_bytes() == source.read_bytes(), (
            "Refresh package data with python -m tools.packaging.prepare_resources"
        )


def test_sql_schema_is_usable_from_package(tmp_path):
    database = tmp_path / "data" / "output.db"
    initialize_database(database)
    with sqlite3.connect(database) as connection:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"protocols", "queries", "suggestions"} <= tables
