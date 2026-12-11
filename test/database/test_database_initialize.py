# © 2026 The MITRE Corporation. All Rights Reserved.

import runpy
import sqlite3
from pathlib import Path
from unittest.mock import patch

from cpsa_assistant.database.initialize import initialize_database
from cpsa_assistant.database.get_from_database import fetch_protocols_queries_suggestions


def test_initialize_creates_usable_database_and_preserves_data(tmp_path):
    path = tmp_path / "nested" / "protocols.db"
    initialize_database(path)
    assert fetch_protocols_queries_suggestions(path) == []
    with sqlite3.connect(path) as connection:
        connection.execute(
            "INSERT INTO protocols (name, defprotocol) VALUES (?, ?)",
            ("example", "(defprotocol example basic)"),
        )

    initialize_database(str(path))

    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT name FROM protocols").fetchall() == [("example",)]


def test_importing_augmentation_script_does_not_initialize_or_run():
    with (
        patch("cpsa_assistant.database.initialize.initialize_database") as initialize,
        patch(
            "cpsa_assistant.augment_data.augmentations.augment_and_compare.auto_augment_and_compare"
        ) as augment,
    ):
        script = Path(__file__).resolve().parents[2] / "src/cpsa_assistant/cli/augment_data/run_augmentations_over_seeds.py"
        runpy.run_path(str(script), run_name="import_check")
    initialize.assert_not_called()
    augment.assert_not_called()
