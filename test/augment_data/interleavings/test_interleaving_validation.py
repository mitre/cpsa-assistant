# © 2026 The MITRE Corporation. All Rights Reserved.

import json
import sqlite3
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from cpsa_assistant.augment_data.interleavings import validate_database
from cpsa_assistant.common.state import GoalState, SuggestionState
from cpsa_assistant.cli.augment_data import run_interleavings_over_seeds as generate
from cpsa_assistant.cli.augment_data import validate_interleavings as validate


@pytest.fixture
def pending_interleavings(interleaving_seeds):
    db_in, db_out, _ = interleaving_seeds
    result = CliRunner().invoke(generate.app, [
        "--db-in", str(db_in), "--db-out", str(db_out),
        "--max-pairs", "1", "--max-interleavings", "1",
    ])
    assert result.exit_code == 0, result.output
    return db_out


def test_real_cpsa_validation_populates_all_fields_and_resumes(pending_interleavings):
    db = pending_interleavings
    with sqlite3.connect(db) as connection:
        original = connection.execute("""
            SELECT p.defprotocol, q.defgoal, s.modify_protocol
            FROM protocols p JOIN queries q ON q.protocol_id = p.id
            JOIN suggestions s ON s.query_id = q.id ORDER BY s.id
        """).fetchall()
    runner = CliRunner()
    args = ["--db", str(db), "--limit", "1"]
    for expected_completed in (1, 2):
        result = runner.invoke(validate.app, args)
        assert result.exit_code == 0, result.output
        assert "completed: 1" in result.output
        with sqlite3.connect(db) as connection:
            completed = connection.execute("""
                SELECT q.cpsa_analysis, q.shapes, s.reward, s.score
                FROM queries q JOIN suggestions s ON s.query_id = q.id
                WHERE s.reward IS NOT NULL AND s.score IS NOT NULL
            """).fetchall()
        assert len(completed) == expected_completed
        for raw, condensed, reward, score in completed:
            assert "defskeleton" in raw
            assert isinstance(json.loads(condensed), list)
            assert isinstance(reward, (float, int))
            assert isinstance(score, (float, int))
    result = runner.invoke(validate.app, args)
    assert result.exit_code == 0, result.output
    assert "Attempted: 0" in result.output
    with sqlite3.connect(db) as connection:
        assert connection.execute("""
            SELECT p.defprotocol, q.defgoal, s.modify_protocol
            FROM protocols p JOIN queries q ON q.protocol_id = p.id
            JOIN suggestions s ON s.query_id = q.id ORDER BY s.id
        """).fetchall() == original


def test_failures_remain_pending_and_zero_scores_are_complete(pending_interleavings, monkeypatch):
    db = pending_interleavings
    def fake_validation(protocol, goal, suggestion, **kwargs):
        if suggestion.suggestion_id == 1:
            raise RuntimeError("CPSA unavailable")
        return 0, 0, GoalState(defgoal=goal, cpsa_analysis="full CPSA output", shapes=[])
    monkeypatch.setattr(validate, "validate_one", fake_validation)
    runner = CliRunner()
    result = runner.invoke(validate.app, ["--db", str(db)])
    assert result.exit_code == 1
    assert "completed: 1; failed: 1" in result.output
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT reward, score FROM suggestions ORDER BY id").fetchall() == [
            (None, None), (0, 0),
        ]
    success = Mock(return_value=(0, 0, GoalState(cpsa_analysis="full output", shapes=[])))
    monkeypatch.setattr(validate, "validate_one", success)
    result = runner.invoke(validate.app, ["--db", str(db)])
    assert result.exit_code == 0, result.output
    assert success.call_count == 1
    assert success.call_args.args[2].suggestion_id == 1
    result = runner.invoke(validate.app, ["--db", str(db)])
    assert "Attempted: 0" in result.output
    result = runner.invoke(validate.app, ["--db", str(db), "--force"])
    assert result.exit_code == 0, result.output
    assert "completed: 2" in result.output


def test_missing_analysis_is_not_scored(monkeypatch):
    monkeypatch.setattr(validate_database, "run_and_parse_analysis", lambda *args: GoalState())
    score = Mock()
    monkeypatch.setattr(validate_database, "generate_cpsa_with_suggestion_and_score", score)
    with pytest.raises(RuntimeError, match="remains pending"):
        validate_database.validate_one("protocol", "goal", SuggestionState())
    score.assert_not_called()


def test_defaults_to_configured_database_and_rejects_missing_path(pending_interleavings, monkeypatch):
    monkeypatch.setattr(validate, "get_database_path", lambda spec: pending_interleavings)
    monkeypatch.setattr(validate, "validate_one", Mock(return_value=(
        1, 1, GoalState(cpsa_analysis="full output", shapes=[]),
    )))
    result = CliRunner().invoke(validate.app, ["--limit", "1"])
    assert result.exit_code == 0, result.output
    missing = pending_interleavings.parent / "missing.db"
    result = CliRunner().invoke(validate.app, ["--db", str(missing)])
    assert result.exit_code == 2
    assert not missing.exists()
