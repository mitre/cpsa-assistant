# © 2026 The MITRE Corporation. All Rights Reserved.

# file_structure.py

import os
from contextlib import closing

import re
import logging
import json
from pathlib import Path
from cpsa_assistant.common.file_functions import load_from_file
import sqlite3
from cpsa_assistant.common.extract_from_scm import extract_block
from typing import List

logger = logging.getLogger(__name__)


def suggestion_is_complete(defprotocol, defgoal, suggestion, db_paths):
    """Return whether this protocol, goal, and repair have a saved evaluation.

    Check accepted and optional rejected databases. Missing analysis, shapes,
    reward, or score leaves the repair pending; zero and negative scores count
    as completed evaluations. Compare decoded modifications to ignore JSON layout.
    """
    modifications = [mod.to_dict() for mod in suggestion.protocol_modifications]
    for db_path in db_paths:
        if db_path is None or not Path(db_path).is_file():
            continue
        with closing(sqlite3.connect(db_path)) as connection:
            rows = connection.execute("""
                SELECT s.modify_protocol
                FROM protocols p JOIN queries q ON q.protocol_id = p.id
                JOIN suggestions s ON s.query_id = q.id
                WHERE p.defprotocol = ? AND q.defgoal = ?
                  AND s.reward IS NOT NULL AND s.score IS NOT NULL
                  AND q.shapes IS NOT NULL
                  AND COALESCE(TRIM(q.cpsa_analysis), '') != ''
            """, (defprotocol, defgoal)).fetchall()
            if any(json.loads(row[0]) == modifications for row in rows):
                return True
    return False


def list_all_txt_files(directory):
    """Return paths to files ending in _orig.txt beneath the supplied directory."""
    file_list = []
    # Walk through the directory and its subdirectories
    for root, dirs, files in os.walk(directory):
        # Iterate through each file in the current directory
        for file in files:
            # Check if the file has a .txt extension
            if file.endswith('_orig.txt'):
                # Print the full path of the file
                file_list.append(os.path.join(root, file))

    return file_list

def save_no_run_protocol(
    db_path: str,
    file_name: str,
    error: Exception
):
    """Save protocol text, its goal, and failure details to no_run_protocols.

    Derive a numbered record name from the input filename. Skip saving when
    db_path is None; otherwise the failure table must already exist.
    """
    if db_path is None:
        logger.debug("No database path provided; not saving failed protocol")
        return
    content = load_from_file(file_name)
    block = extract_block(content, 'defprotocol')
    assert len(block) == 1, "Expected exactly one defprotocol block."
    defprotocol = block[0]

    block = extract_block(content, 'defgoal')
    assert len(block) == 1, "Expected exactly one defgoal block."
    defgoal = block[0]

    file_name = next_protocol_filename(Path(file_name).stem, [db_path])

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO no_run_protocols (
            file_name,
            defprotocol,
            defgoal,
            error,
            error_type
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        file_name,
        defprotocol,
        defgoal,
        str(error),
        type(error).__name__
    ))

    conn.commit()
    conn.close()

def next_protocol_filename(base_name: str, db_paths: List[str]) -> str:
    """Return the next numbered name across protocol and failure tables.

    Inspect protocols.name and no_run_protocols.file_name in the supplied
    databases. Match base_name_N exactly and return one above the largest N;
    start at 0 if no matching name exists. Ignore None database paths.
    """
    max_index = -1  # track the highest index found
    db_paths = [db_path for db_path in db_paths if db_path is not None]
    for db_path in db_paths:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        # Get the list of tables in the database
        cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cur.fetchall()]

        # Check each relevant table
        for table, column in [('protocols', 'name'), ('no_run_protocols', 'file_name')]:
            if table not in tables:
                continue
            # Select all file_names or protocol names
            cur.execute(f"SELECT {column} FROM {table};")
            for (file_name,) in cur.fetchall():
                # Match base_name_#
                if not isinstance(file_name, str):
                    continue
                match = re.fullmatch(rf"{re.escape(base_name)}_(\d+)", file_name)
                if match:
                    idx = int(match.group(1))
                    if idx > max_index:
                        max_index = idx
        conn.close()

    # Next available index
    next_index = max_index + 1
    return f"{base_name}_{next_index}"
