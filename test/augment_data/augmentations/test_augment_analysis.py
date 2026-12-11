# © 2026 The MITRE Corporation. All Rights Reserved.

import os
import shutil

import pytest
from pathlib import Path

from cpsa_assistant.augment_data.augmentations import auto_augment_and_compare, suggested_message_with_aug
import cpsa_assistant.augment_data.augmentations as aa
from cpsa_assistant.common.file_functions import load_from_file
from cpsa_assistant.common.extract_from_scm import extract_block
from cpsa_assistant.common.state import ProtocolState, ShapeState, DiffVar, GoalState

import sqlite3

from cpsa_assistant.common.state import ModifyProtocol, SuggestionState
from cpsa_assistant.database.write_to_database import write_protocol_states
from cpsa_assistant.database.get_from_database import fetch_protocols_queries_suggestions

def clear_database(db_path: str):
    """
    Delete all rows from all tables in the SQLite database,
    preserving the schema.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enforce FK behavior
    cur.execute("PRAGMA foreign_keys = ON;")

    tables = [
        "protocol_suggestions",
        "protocol_state",
        "no_run_protocols"
    ]

    for table in tables:
        try:
            cur.execute(f"DELETE FROM {table};")
        except sqlite3.OperationalError:
            # Table does not exist, skip
            pass   

    conn.commit()
    conn.close()

# Function to clear directories
def clear_directories(directories):
    for directory in directories:
        if os.path.exists(directory):
            shutil.rmtree(directory)  # Remove directory and all contents
        os.makedirs(directory, exist_ok=True)  # Recreate empty directory

@pytest.mark.parametrize(
    "original,augmented,expected",
    [
        (
            "(enc (enc s b (privk a)) (pubk b))",
            "(enc (enc payload s (privk a)) (pubk b))",
            "(enc (enc s b payload (privk a)) (pubk b))",
        ),
        (
            "(enc (enc s b (privk a)) (pubk b))",
            "(enc payload (enc s (privk a)) (pubk b))",
            "(enc (enc s b (privk a)) payload (pubk b))",
        ),
        (
            "(enc (enc s b (privk a)) (pubk b))",
            "(cat payload (enc (enc s (privk a)) (pubk b)))",
            "(cat payload (enc (enc s b (privk a)) (pubk b)))",
        ),
        (
            "(enc (enc s b (privk a)) (pubk b))",
            "(enc (cat payload (enc s (privk a))) (pubk b))",
            "(enc (cat payload (enc s b (privk a))) (pubk b))",
        ),
        (
            "(enc (enc s b (privk a)) (pubk b))",
            "(enc (enc (cat payload payload s) (privk a)) (pubk b))",
            "(enc (enc b (cat payload payload s) (privk a)) (pubk b))",
        ),
        (
            "(enc (enc n b (privk a)) (pubk b))",
            "(enc (cat payload (enc n (privk a))) (pubk b))",
            "(enc (cat payload (enc n b (privk a))) (pubk b))",
        ),
    ],
    ids=["inner-payload", "outer-payload", "outer-cat", "inner-cat", "nested-cat", "data-cat"],
)
def test_augment_analysis_mesg(original, augmented, expected):
    modifications = [
        ModifyProtocol(role=role, message_locn=0, modified_message=original)
        for role in ("init", "resp")
    ]
    protocol = f"""(defprotocol example basic
        (defrole init
            (vars (a b name) (s skey) (n data) (payload text))
            (trace (send {augmented})))
        (defrole resp
            (vars (a b name) (s skey) (n data) (payload text))
            (trace (recv {augmented}))))"""

    suggested_message_with_aug(modifications, protocol)

    for modification in modifications:
        assert modification.modified_message == expected


def test_save_no_run_protocol(tmp_path):
    db_path = tmp_path / "no_run_protocols.db"
    project_root = Path(__file__).resolve().parents[3]
    schema_path = project_root / "src/cpsa_assistant/database/no_run_schema.sql"
    with sqlite3.connect(db_path) as connection:
        connection.executescript(schema_path.read_text())

    #this file will actually run, but we can use it to test saving no run protocols
    file_name = str(project_root / 'test/test_questions/aug_data/blanchet_incorrect_4_sas.scm')

    content = load_from_file(file_name)
    block = extract_block(content, 'defprotocol')
    assert len(block) == 1, "Expected exactly one defprotocol block."
    defprotocol = block[0] 

    error_msg = "Test error message"
    aa.save_no_run_protocol(db_path, file_name, Exception(error_msg))

    # Assert
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("""
        SELECT defprotocol, defgoal, error
        FROM no_run_protocols
        WHERE defprotocol = ?
    """, (defprotocol,))

    row = cur.fetchone()
    conn.close()

    assert row is not None, "Protocol was not inserted into no_run_protocols"
    defprotocol, defgoal, error = row

    assert "(defprotocol" in defprotocol
    assert "(defgoal" in defgoal
    assert error == error_msg
    
def test_augment_analysis_protocol(augmentation_databases):

    suggestion=SuggestionState(suggestion_type='Missing_vars', rationale="This query is asking about authentication from the resp's pov.                   CPSA shows the init must exist; however, the init (message 2) and resp (message 2) are not in agreement. Therefore, the init is not fully authenticated from the resp's pov.                   The init and resp are not in agreement about the value b. Init (message 1) and resp (message 1) are authenticated, but this message does not contain the value 'b'.                   Try adding the value 'b' to this message.", protocol_modifications=[ModifyProtocol(role='init', message_locn=1, modified_message='(enc n1 n2 b (pubk a))'), ModifyProtocol(role='resp', message_locn=1, modified_message='(enc n1 n2 b (pubk a))')])

    goal = GoalState(
        defgoal='(defgoal ns\n  (forall ((n2 n1 text) (a b name) (z strd))\n    (implies\n      (and (p "resp" z 3) (p "resp" "n2" z n2) (p "resp" "n1" z n1)\n        (p "resp" "b" z b) (p "resp" "a" z a) (non (privk a))\n        (non (privk b)) (uniq-at n2 z 1))\n      (exists ((z-0 strd))\n        (and (p "init" z-0 3) (p "init" "n1" z-0 n1)\n          (p "init" "n2" z-0 n2) (p "init" "a" z-0 a)\n          (p "init" "b" z-0 b) (prec z 1 z-0 1) (prec z-0 2 z 2))))))', goal_type='authentication', goal_satisfied_in_all_shapes=False, listener_vars=[], shapes=[ShapeState(must_exist_roles=['resp', 'init'], message_flow=['resp (message 1) --> init (message 1) \t:message authenticated; encrypted message', 'init (message 2) --> resp (message 2) \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc n2 (pubk b-0))) but resp receives (recv (enc n2 (pubk b)))'], diff_vars=[DiffVar(role='init', values={'b': 'b-0'})], goal_not_satisfied='(p "init" "b" z-0 b) (n2 n2) (n1 n1) (a a) (b b) (z 0)')],
        suggestions=[suggestion]
    )

    protocol = ProtocolState(
        file_name='ns_7_sas', 
        defprotocol='(defprotocol ns basic\n  (defrole init\n    (vars (a b name) (n1 n2 text))\n    (trace (send (enc n1 a (pubk b))) (recv (enc n1 n2 (pubk a)))\n      (send (enc n2 (pubk b)))))\n  (defrole resp\n    (vars (b a name) (n2 n1 text))\n    (trace (recv (enc n1 a (pubk b))) (send (enc n1 n2 (pubk a)))\n      (recv (enc n2 (pubk b)))))\n  (comment "Needham-Schroeder"))',
        goals = [goal]
    )

    db_path, db_path_out, bad_aug_db, no_run_db = augmentation_databases
    write_protocol_states(db_path, [protocol])
    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE suggestions SET reward = 1, score = 1")

    auto_augment_and_compare(
        aug_goal=1, payload="payload", db_path=db_path, db_path_out=db_path_out,
        bad_aug_db=bad_aug_db, no_run_db=no_run_db,
    )

    augmented = fetch_protocols_queries_suggestions(db_path_out)
    assert len(augmented) == 1
    assert augmented[0].augmented_from == protocol.file_name
    assert augmented[0].defprotocol != protocol.defprotocol
    assert "payload" in augmented[0].defprotocol
    assert augmented[0].goals[0].defgoal == goal.defgoal
    assert augmented[0].goals[0].suggestions[0].protocol_modifications
    
