# © 2026 The MITRE Corporation. All Rights Reserved.

import json
import sqlite3
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from cpsa_assistant.cli.augment_data import run_interleavings_over_seeds as script
from cpsa_assistant.common.list_functions import cpsa_to_lst



def test_generates_remapped_data_without_cpsa_and_retains_existing_scores(interleaving_seeds, monkeypatch):
    db_in, db_out, seeds = interleaving_seeds
    no_cpsa = Mock(side_effect=AssertionError("Generation must not run subprocesses"))
    monkeypatch.setattr("subprocess.run", no_cpsa)
    args = ["--db-in", str(db_in), "--db-out", str(db_out),
            "--max-pairs", "1", "--max-interleavings", "2"]
    runner = CliRunner()
    result = runner.invoke(script.app, args)
    assert result.exit_code == 0, result.output
    with sqlite3.connect(db_out) as connection:
        rows = connection.execute("""
            SELECT p.defprotocol, p.augmented_from, q.defgoal, q.shapes, q.cpsa_analysis,
                   s.modify_protocol, s.type, s.rationale, s.reward, s.score
            FROM protocols p JOIN queries q ON q.protocol_id = p.id
            JOIN suggestions s ON s.query_id = q.id
        """).fetchall()
        assert len(rows) == 4  # Two merged variants, each with goals from both seeds.
        for prot, origin, goal, shapes, analysis, mods, kind, rationale, reward, score in rows:
            assert prot not in [seed.defprotocol for seed in seeds]
            assert origin == "[blanchet, ns]"
            assert goal not in [seed.goals[0].defgoal for seed in seeds]
            assert json.loads(mods) != [
                mod.to_dict() for mod in seeds[0].goals[0].suggestions[0].protocol_modifications
            ]
            assert kind == "Missing_vars"
            assert rationale in {"Repair blanchet", "Repair ns"}
            assert shapes is analysis is reward is score is None
        connection.execute("UPDATE suggestions SET reward = 0.5, score = -1")
    result = runner.invoke(script.app, args)
    assert result.exit_code == 0, result.output
    assert "new suggestions saved: 0" in result.output
    with sqlite3.connect(db_out) as connection:
        assert connection.execute("SELECT reward, score FROM suggestions").fetchall() == [(0.5, -1)] * 4
    no_cpsa.assert_not_called()


def test_provenance_uses_cpsa_names_instead_of_filenames(interleaving_seeds):
    db_in, db_out, seeds = interleaving_seeds
    with sqlite3.connect(db_in) as connection:
        connection.execute("UPDATE protocols SET name = 'unrelated_file_' || name")

    result = CliRunner().invoke(script.app, [
        "--db-in", str(db_in), "--db-out", str(db_out),
        "--max-pairs", "1", "--max-interleavings", "1",
    ])

    assert result.exit_code == 0, result.output
    expected = [
        cpsa_to_lst(seed.defprotocol)[1]
        for seed in sorted(seeds, key=lambda seed: seed.defprotocol)
    ]
    with sqlite3.connect(db_out) as connection:
        origins = connection.execute("SELECT augmented_from FROM protocols").fetchall()
    assert origins
    assert all(origin == f"[{expected[0]}, {expected[1]}]" for (origin,) in origins)


def test_defaults_to_configured_input(interleaving_seeds, monkeypatch):
    db_in, db_out, _ = interleaving_seeds
    monkeypatch.setattr(script, "get_database_path", lambda spec: db_in)
    result = CliRunner().invoke(script.app, [
        "--db-out", str(db_out), "--max-pairs", "1", "--max-interleavings", "1",
    ])
    assert result.exit_code == 0, result.output


def test_mapping_failure_is_reported_without_saving_invalid_rows(interleaving_seeds, monkeypatch):
    db_in, db_out, _ = interleaving_seeds
    def invalid_mapping(*args, **kwargs):
        raise ValueError("Cannot remap role 'init', message index 2")
    monkeypatch.setattr(script, "iter_interleaved_protocols", invalid_mapping)
    result = CliRunner().invoke(script.app, ["--db-in", str(db_in), "--db-out", str(db_out)])
    assert result.exit_code == 1
    assert "Cannot remap role 'init', message index 2" in result.output
    with sqlite3.connect(db_out) as connection:
        assert connection.execute("SELECT COUNT(*) FROM suggestions").fetchone()[0] == 0


@pytest.mark.parametrize("case", ["missing-output", "same-file", "missing-input", "zero-limit"])
def test_bad_options_do_not_initialize(interleaving_seeds, monkeypatch, case):
    db_in, db_out, _ = interleaving_seeds
    initialize = Mock()
    monkeypatch.setattr(script, "initialize_database", initialize)
    args = ["--db-in", str(db_in), "--db-out", str(db_out)]
    if case == "missing-output":
        args = ["--db-in", str(db_in)]
    elif case == "same-file":
        args = ["--db-in", str(db_in), "--db-out", str(db_in)]
    elif case == "missing-input":
        args = ["--db-in", str(db_in.parent / "missing.db"), "--db-out", str(db_out)]
    else:
        args += ["--max-pairs", "0"]
    result = CliRunner().invoke(script.app, args)
    assert result.exit_code == 2, result.output
    initialize.assert_not_called()
