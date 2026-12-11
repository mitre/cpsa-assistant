# © 2026 The MITRE Corporation. All Rights Reserved.

"""Shared temporary database fixtures for integration tests."""

from pathlib import Path
import sqlite3

import pytest

from cpsa_assistant.database.initialize import initialize_database
from cpsa_assistant.common.extract_from_scm import extract_block
from cpsa_assistant.common.state import GoalState, ModifyProtocol, ProtocolState, SuggestionState
from cpsa_assistant.database.write_to_database import write_protocol_states


@pytest.fixture
def augmentation_databases(tmp_path):
    paths = [tmp_path / name for name in ("seeds.db", "augmented.db", "bad.db")]
    for path in paths:
        initialize_database(path)
    no_run = tmp_path / "no_run.db"
    schema_path = Path(__file__).resolve().parents[1] / "src/cpsa_assistant/database/no_run_schema.sql"
    with sqlite3.connect(no_run) as connection:
        connection.executescript(schema_path.read_text())
    return (*paths, no_run)



@pytest.fixture
def interleaving_seeds(augmentation_databases):
    db_in, db_out, _, _ = augmentation_databases
    source = Path(__file__).parent / "test_questions/aug_data/blanchet_incorrect_4_sas.scm"
    content = source.read_text()
    protocol = extract_block(content, "defprotocol")[0]
    goal = extract_block(content, "defgoal")[0]
    seeds = []
    for name in ("blanchet", "ns"):
        seeds.append(ProtocolState(
            file_name=name, defprotocol=protocol.replace("blanchet", name),
            goals=[GoalState(
                defgoal=goal.replace("blanchet", name), goal_type="authentication",
                suggestions=[SuggestionState(
                    suggestion_type="Missing_vars", rationale=f"Repair {name}",
                    reward=1, score=1,
                    protocol_modifications=[
                        ModifyProtocol(role=role, message_locn=0,
                                       modified_message="(enc (enc s b (privk a)) (pubk b))")
                        for role in ("init", "resp")
                    ],
                )],
            )],
        ))
    write_protocol_states(db_in, seeds)
    return db_in, db_out, seeds

