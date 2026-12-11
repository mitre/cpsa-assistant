# © 2026 The MITRE Corporation. All Rights Reserved.

from pathlib import Path
import sqlite3

from cpsa_assistant.augment_data.augmentations.file_functions import (
    next_protocol_filename,
    save_no_run_protocol,
)


def test_failure_names_follow_input_and_increment(augmentation_databases, tmp_path):
    _, _, _, no_run_db = augmentation_databases
    content = (Path(__file__).resolve().parents[2] / "test_questions/aug_data/blanchet_incorrect_4_sas.scm").read_text()
    source = tmp_path / "custom.protocol.scm"
    source.write_text(content)
    other = tmp_path / "another_protocol.scm"
    other.write_text(content)

    save_no_run_protocol(no_run_db, source, RuntimeError("first failure"))
    save_no_run_protocol(no_run_db, source, RuntimeError("second failure"))
    save_no_run_protocol(no_run_db, other, ValueError("another failure"))

    with sqlite3.connect(no_run_db) as connection:
        rows = connection.execute(
            "SELECT file_name, error, error_type FROM no_run_protocols ORDER BY id"
        ).fetchall()
    assert rows == [
        ("custom.protocol_0", "first failure", "RuntimeError"),
        ("custom.protocol_1", "second failure", "RuntimeError"),
        ("another_protocol_0", "another failure", "ValueError"),
    ]


def test_next_filename_checks_protocol_and_failure_tables(augmentation_databases):
    seeds_db, _, _, no_run_db = augmentation_databases
    with sqlite3.connect(seeds_db) as connection:
        connection.executemany(
            "INSERT INTO protocols (name, defprotocol) VALUES (?, ?)",
            [("example_4", "protocol 4"), ("example_99_extra", "unrelated protocol")],
        )
    assert next_protocol_filename("example", [seeds_db]) == "example_5"
    with sqlite3.connect(no_run_db) as connection:
        connection.execute(
            "INSERT INTO no_run_protocols (file_name, defprotocol, defgoal, error) VALUES (?, ?, ?, ?)",
            ("example_8", "protocol", "goal", "failure"),
        )
    assert next_protocol_filename("example", [seeds_db, no_run_db, None]) == "example_9"
