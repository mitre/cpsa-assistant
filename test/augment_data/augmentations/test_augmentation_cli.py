# © 2026 The MITRE Corporation. All Rights Reserved.

from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from cpsa_assistant.cli.augment_data import run_augmentations_over_seeds as script


@pytest.fixture
def cli_setup(tmp_path, monkeypatch):
    db_in = tmp_path / "seeds.db"
    db_in.touch()
    db_out = tmp_path / "generated" / "protocol_augmentations.db"
    augment = Mock()
    monkeypatch.setattr(script, "auto_augment_and_compare", augment)
    monkeypatch.setattr(script, "get_database_path", lambda spec: db_in)
    return CliRunner(), db_in, db_out, augment


def test_configured_input_initializes_output_and_runs(cli_setup):
    runner, db_in, db_out, augment = cli_setup
    result = runner.invoke(script.app, ["--db-out", str(db_out)])
    assert result.exit_code == 0, result.output
    assert db_out.is_file()
    augment.assert_called_once_with(9, "payload", db_in, db_out)


def test_explicit_input_bypasses_config(cli_setup, monkeypatch):
    runner, db_in, db_out, augment = cli_setup
    get_path = Mock(side_effect=AssertionError("Config should not be read"))
    monkeypatch.setattr(script, "get_database_path", get_path)
    result = runner.invoke(script.app, [
        "--db-in", str(db_in), "--db-out", str(db_out),
        "--aug-goal", "2", "--payload", "extra",
    ])
    assert result.exit_code == 0, result.output
    get_path.assert_not_called()
    augment.assert_called_once_with(2, "extra", db_in, db_out)


@pytest.mark.parametrize("case", ["missing-output", "missing-input", "same-file", "invalid-count"])
def test_invalid_options_do_not_initialize_or_run(cli_setup, monkeypatch, case):
    runner, db_in, db_out, augment = cli_setup
    initialize = Mock()
    monkeypatch.setattr(script, "initialize_database", initialize)
    args = ["--db-out", str(db_out)]
    if case == "missing-output":
        args = []
    elif case == "missing-input":
        args += ["--db-in", str(db_in.parent / "missing.db")]
    elif case == "same-file":
        args = ["--db-out", str(db_in)]
    else:
        args += ["--aug-goal", "0"]
    result = runner.invoke(script.app, args)
    assert result.exit_code == 2, result.output
    initialize.assert_not_called()
    augment.assert_not_called()


def test_missing_configured_input_identifies_remedy(cli_setup, monkeypatch):
    runner, db_in, db_out, augment = cli_setup
    monkeypatch.setattr(script, "get_database_path", lambda spec: db_in.parent / "missing.db")
    result = runner.invoke(script.app, ["--db-out", str(db_out)])
    assert result.exit_code == 2
    assert "config/databases.toml" in result.output
    assert not db_out.exists()
    augment.assert_not_called()
