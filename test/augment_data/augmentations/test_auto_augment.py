# © 2026 The MITRE Corporation. All Rights Reserved.

"""Exercise augmentation with an isolated database in the current format."""

from pathlib import Path
import sqlite3

from cpsa_assistant.augment_data.augmentations import auto_augment_and_compare
from cpsa_assistant.common.extract_from_scm import extract_block
from cpsa_assistant.common.state import ModifyProtocol, ProtocolState, SuggestionState
from cpsa_assistant.database.get_from_database import (
    fetch_protocols_queries_suggestions,
    fetch_protocols_queries_suggestions_with_score_reward_1,
)
from cpsa_assistant.database.write_to_database import write_protocol_states
from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_and_parse_analysis



def test_auto_augment(augmentation_databases):
    db_path, db_path_out, bad_aug_db, no_run_db = augmentation_databases
    source = Path(__file__).resolve().parents[2] / "test_questions/aug_data/blanchet_incorrect_4_sas.scm"
    content = source.read_text()
    protocol = extract_block(content, "defprotocol")[0]
    goal = extract_block(content, "defgoal")[0]
    analysis = run_and_parse_analysis(protocol, goal)
    analysis.suggestions = [SuggestionState(
        protocol_modifications=[
            ModifyProtocol(role=role, message_locn=0,
                           modified_message="(enc (enc s b (privk a)) (pubk b))")
            for role in ("init", "resp")
        ]
    )]
    write_protocol_states(db_path, [ProtocolState(
        file_name="blanchet", defprotocol=protocol, goals=[analysis]
    )])
    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE suggestions SET reward = 1, score = 1")

    auto_augment_and_compare(1, "payload", db_path, db_path_out, bad_aug_db, no_run_db)

    augmented = fetch_protocols_queries_suggestions(db_path_out)
    assert len(augmented) == 1
    assert augmented[0].augmented_from == "blanchet"
    assert augmented[0].defprotocol != protocol
    assert "payload" in augmented[0].defprotocol
    assert augmented[0].goals[0].suggestions
    saved_analysis = augmented[0].goals[0].cpsa_analysis
    assert "(defprotocol" in saved_analysis
    assert "defskeleton" in saved_analysis
    assert "payload" in saved_analysis
    assert augmented[0].goals[0].shapes
    saved_suggestion = augmented[0].goals[0].suggestions[0]
    assert saved_suggestion.reward == 1
    assert saved_suggestion.score == 1
    eligible = fetch_protocols_queries_suggestions_with_score_reward_1(db_path_out)
    assert len(eligible) == 1
    assert eligible[0].defprotocol == augmented[0].defprotocol
