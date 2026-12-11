# © 2026 The MITRE Corporation. All Rights Reserved.

from importlib import import_module
import json
import sqlite3
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from cpsa_assistant.common.state import GoalState, ModifyProtocol, ProtocolState, ShapeState, SuggestionState
from cpsa_assistant.database.write_to_database import write_protocol_states


@pytest.fixture(params=[
    ("run_reward_over_db", "mv_rewards", "reward"),
    ("run_score_over_db", "generate_cpsa_with_suggestion_and_score", "score"),
])
def metrics_case(request, augmentation_databases):
    module_name, function, field = request.param
    db_path = augmentation_databases[0]
    write_protocol_states(db_path, [ProtocolState(
        file_name="example", defprotocol="original protocol",
        goals=[GoalState(defgoal="original goal", shapes=[ShapeState()], suggestions=[
            SuggestionState(
                suggestion_type="Missing_vars", reward=1, score=1,
                protocol_modifications=[ModifyProtocol(
                    role="init", message_locn=0, modified_message="proposed repair",
                )],
            ),
        ])],
    )])
    module = import_module(f"cpsa_assistant.cli.metrics.{module_name}")
    return module, function, field, db_path


@pytest.mark.parametrize("initial", [None, 1])
@pytest.mark.parametrize("computed", [1, 0.5, 0, -1])
def test_every_computed_metric_is_persisted(metrics_case, monkeypatch, initial, computed):
    module, function, field, db_path = metrics_case
    with sqlite3.connect(db_path) as connection:
        connection.execute(f"UPDATE suggestions SET {field} = ?", (initial,))
    metric = Mock(return_value=computed)
    monkeypatch.setattr(module, function, metric)

    module.main(db_path, force=True)

    metric.assert_called_once()
    with sqlite3.connect(db_path) as connection:
        stored = connection.execute("SELECT reward, score FROM suggestions").fetchone()
    assert stored == ((computed, 1) if field == "reward" else (1, computed))


@pytest.mark.parametrize("initial", [None, 1])
def test_calculation_errors_leave_stored_metric_unchanged(metrics_case, monkeypatch, capsys, initial):
    module, function, field, db_path = metrics_case
    with sqlite3.connect(db_path) as connection:
        connection.execute(f"UPDATE suggestions SET {field} = ?", (initial,))
    monkeypatch.setattr(module, function, Mock(side_effect=RuntimeError("calculation failed")))

    module.main(db_path, force=True)

    with sqlite3.connect(db_path) as connection:
        stored = connection.execute(f"SELECT {field} FROM suggestions").fetchone()[0]
    assert stored == initial
    assert "[ERROR]" in capsys.readouterr().out


@pytest.mark.parametrize("shapes", [[], [ShapeState().to_dict(), ShapeState().to_dict()]])
def test_exactly_one_shape_is_required(metrics_case, monkeypatch, capsys, shapes):
    module, function, field, db_path = metrics_case
    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE queries SET shapes = ?", (json.dumps(shapes),))
    metric = Mock(return_value=0)
    monkeypatch.setattr(module, function, metric)

    module.main(db_path, force=True)

    metric.assert_not_called()
    with sqlite3.connect(db_path) as connection:
        assert connection.execute(f"SELECT {field} FROM suggestions").fetchone()[0] == 1
    assert "Exactly one original CPSA shape is required" in capsys.readouterr().out


def test_cli_updates_the_selected_database(metrics_case, monkeypatch):
    module, function, field, db_path = metrics_case
    metric = Mock(return_value=0)
    monkeypatch.setattr(module, function, metric)

    result = CliRunner().invoke(module.app, ["--db", str(db_path), "--force"])

    assert result.exit_code == 0, result.output
    metric.assert_called_once()
    with sqlite3.connect(db_path) as connection:
        assert connection.execute(f"SELECT {field} FROM suggestions").fetchone()[0] == 0


@pytest.mark.parametrize("case", ["omitted", "missing", "directory"])
def test_cli_rejects_invalid_database_before_opening(metrics_case, monkeypatch, case):
    module, _, _, db_path = metrics_case
    missing = db_path.parent / "missing.db"
    args = {
        "omitted": [],
        "missing": ["--db", str(missing)],
        "directory": ["--db", str(db_path.parent)],
    }[case]
    connect = Mock()
    monkeypatch.setattr(module.sqlite3, "connect", connect)

    result = CliRunner().invoke(module.app, args)

    assert result.exit_code == 2, result.output
    connect.assert_not_called()
    assert not missing.exists()


@pytest.mark.parametrize("initial", [None, 1, 0, -1])
def test_default_only_processes_missing_metric_and_resumes(metrics_case, monkeypatch, initial):
    module, function, field, db_path = metrics_case
    other = "score" if field == "reward" else "reward"
    with sqlite3.connect(db_path) as connection:
        connection.execute(f"UPDATE suggestions SET {field} = ?, {other} = NULL", (initial,))
    metric = Mock(return_value=0)
    monkeypatch.setattr(module, function, metric)
    runner = CliRunner()

    result = runner.invoke(module.app, ["--db", str(db_path)])

    assert result.exit_code == 0, result.output
    assert metric.call_count == int(initial is None)
    expected = 0 if initial is None else initial
    with sqlite3.connect(db_path) as connection:
        assert connection.execute(f"SELECT {field}, {other} FROM suggestions").fetchone() == (expected, None)

    result = runner.invoke(module.app, ["--db", str(db_path)])
    assert result.exit_code == 0, result.output
    assert metric.call_count == int(initial is None)


@pytest.mark.parametrize("stored_field", ["modify_protocol", "shapes"])
@pytest.mark.parametrize("bad_json", ["not JSON", "[", "null", "{}", "[1]"])
def test_invalid_json_is_reported_without_changing_metric(
    metrics_case, monkeypatch, capsys, stored_field, bad_json,
):
    module, function, field, db_path = metrics_case
    table = "suggestions" if stored_field == "modify_protocol" else "queries"
    with sqlite3.connect(db_path) as connection:
        connection.execute(f"UPDATE {table} SET {stored_field} = ?", (bad_json,))
    metric = Mock(return_value=0)
    monkeypatch.setattr(module, function, metric)

    module.main(db_path, force=True)

    metric.assert_not_called()
    with sqlite3.connect(db_path) as connection:
        assert connection.execute(f"SELECT {field} FROM suggestions").fetchone()[0] == 1
    output = capsys.readouterr().out
    assert "[ERROR] suggestion_id=1" in output
    assert f"{table}.{stored_field}" in output


def test_malformed_row_does_not_prevent_processing_valid_rows(metrics_case, monkeypatch, capsys):
    module, function, field, db_path = metrics_case
    write_protocol_states(db_path, [ProtocolState(
        file_name="valid example", defprotocol="another protocol",
        goals=[GoalState(defgoal="another goal", shapes=[ShapeState()], suggestions=[SuggestionState(
            suggestion_type="Missing_vars",
            protocol_modifications=[ModifyProtocol(
                role="init", message_locn=0, modified_message="another repair",
            )],
        )])],
    )])
    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE suggestions SET modify_protocol = ? WHERE id = 1", ("invalid",))
    metric = Mock(return_value=0)
    monkeypatch.setattr(module, function, metric)

    module.main(db_path, force=True)

    metric.assert_called_once()
    with sqlite3.connect(db_path) as connection:
        assert connection.execute(f"SELECT {field} FROM suggestions ORDER BY id").fetchall() == [(1,), (0,)]
    assert "suggestions.modify_protocol" in capsys.readouterr().out

@pytest.mark.parametrize("suggestion_type", ["Missing_vars", "missing_vars"])
@pytest.mark.parametrize("force", [False, True])
def test_cli_accepts_both_missing_variable_type_spellings(
    metrics_case, monkeypatch, suggestion_type, force,
):
    module, function, field, db_path = metrics_case
    other = "score" if field == "reward" else "reward"
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            f"UPDATE suggestions SET type = ?, {field} = NULL", (suggestion_type,),
        )
    metric = Mock(return_value=0.5)
    monkeypatch.setattr(module, function, metric)

    args = ["--db", str(db_path)]
    if force:
        args.append("--force")
    result = CliRunner().invoke(module.app, args)

    assert result.exit_code == 0, result.output
    metric.assert_called_once()
    with sqlite3.connect(db_path) as connection:
        assert connection.execute(
            f"SELECT type, {field}, {other} FROM suggestions"
        ).fetchone() == (suggestion_type, 0.5, 1)
