# © 2026 The MITRE Corporation. All Rights Reserved.

from pathlib import Path
import sqlite3

import pytest

from cpsa_assistant.augment_data.augmentations import augment_and_compare as runner
from cpsa_assistant.augment_data.augmentations import check_augmentation as check
from cpsa_assistant.augment_data.augmentations.file_functions import suggestion_is_complete
from cpsa_assistant.common.extract_from_scm import extract_block
from cpsa_assistant.common.state import GoalState, ModifyProtocol, ProtocolState, ShapeState, SuggestionState
from cpsa_assistant.database.get_from_database import fetch_protocols_queries_suggestions
from cpsa_assistant.database.write_to_database import write_protocol_states


@pytest.mark.parametrize("first_reward", [0, 1])
def test_restart_finishes_missing_suggestions_and_goals(augmentation_databases, monkeypatch, first_reward):
    db_in, accepted_db, rejected_db, no_run_db = augmentation_databases
    source = Path(__file__).resolve().parents[2] / "test_questions/aug_data/blanchet_incorrect_4_sas.scm"
    protocol = extract_block(source.read_text(), "defprotocol")[0]
    seed = ProtocolState(file_name="seed", defprotocol=protocol, goals=[
        GoalState(defgoal=goal, suggestions=[
            SuggestionState(
                rationale=repair, reward=1, score=1,
                protocol_modifications=[ModifyProtocol(
                    role="init", message_locn=0,
                    modified_message=f"(enc (enc s {extra} (privk a)) (pubk b))",
                )],
            )
            for repair, extra in (("repair A", "b"), ("repair B", "a b"))
        ])
        for goal in ("goal A", "goal B")
    ])
    write_protocol_states(db_in, [seed])
    analyzed = []
    evaluated = []
    def analyze(protocol, goal):
        analyzed.append(goal)
        return GoalState(defgoal=goal, cpsa_analysis="full analysis " + goal, shapes=[ShapeState()])
    def reward(state, suggestion):
        evaluated.append((state.defgoal, suggestion.rationale))
        if len(evaluated) == 2:
            raise KeyboardInterrupt("Simulated interruption after one committed suggestion")
        return first_reward if suggestion.rationale == "repair A" else 1
    monkeypatch.setattr(runner, "run_and_parse_analysis", analyze)
    monkeypatch.setattr(check, "mv_rewards", reward)
    monkeypatch.setattr(check, "generate_cpsa_with_suggestion_and_score", lambda *args: 1)
    args = (1, "payload", db_in, accepted_db, rejected_db, no_run_db)

    with pytest.raises(KeyboardInterrupt):
        runner.auto_augment_and_compare(*args)
    partial = fetch_protocols_queries_suggestions(accepted_db if first_reward else rejected_db)
    assert len(partial[0].goals) == 1
    assert len(partial[0].goals[0].suggestions) == 1

    evaluated.clear()
    monkeypatch.setattr(check, "mv_rewards", lambda state, suggestion: (
        evaluated.append((state.defgoal, suggestion.rationale))
        or (first_reward if suggestion.rationale == "repair A" else 1)
    ))
    runner.auto_augment_and_compare(*args)
    assert evaluated == [("goal A", "repair B"), ("goal B", "repair A"), ("goal B", "repair B")]
    completed = (fetch_protocols_queries_suggestions(accepted_db)
                 + fetch_protocols_queries_suggestions(rejected_db))
    goals = [goal for protocol in completed for goal in protocol.goals]
    assert {goal.defgoal for goal in goals} == {"goal A", "goal B"}
    assert sum(len(goal.suggestions) for goal in goals) == 4
    assert all(goal.cpsa_analysis for goal in goals)

    analyzed.clear()
    evaluated.clear()
    runner.auto_augment_and_compare(*args)
    assert analyzed == evaluated == []


@pytest.mark.parametrize("destination", ["accepted", "rejected"])
def test_partial_rows_are_completed_without_overwriting_results(augmentation_databases, destination):
    _, accepted_db, rejected_db, _ = augmentation_databases
    db = accepted_db if destination == "accepted" else rejected_db
    suggestion = SuggestionState(protocol_modifications=[ModifyProtocol(
        role="init", message_locn=0, modified_message="repair",
    )], reward=None, score=0)
    goal = GoalState(defgoal="goal", suggestions=[suggestion])
    protocol = ProtocolState(file_name="augmented", defprotocol="protocol", goals=[goal])
    write_protocol_states(db, [protocol])
    paths = [accepted_db, rejected_db]
    assert not suggestion_is_complete("protocol", "goal", suggestion, paths)

    goal.cpsa_analysis = "full analysis"
    goal.shapes = [ShapeState()]
    suggestion.reward = 0.5
    suggestion.score = 1
    write_protocol_states(db, [protocol])
    assert suggestion_is_complete("protocol", "goal", suggestion, paths)
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT COUNT(*), reward, score FROM suggestions").fetchone() == (1, 0.5, 0)
        assert connection.execute("SELECT cpsa_analysis FROM queries").fetchone()[0] == "full analysis"
    assert not suggestion_is_complete("protocol", "another goal", suggestion, paths)
    suggestion.protocol_modifications[0].modified_message = "different repair"
    assert not suggestion_is_complete("protocol", "goal", suggestion, paths)
