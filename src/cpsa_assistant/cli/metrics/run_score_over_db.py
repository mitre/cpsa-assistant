# © 2026 The MITRE Corporation. All Rights Reserved.

"""Compute score once per suggestion; each query must have exactly one CPSA shape."""

import sqlite3
import json
from pathlib import Path
from typing import Annotated

import typer

from cpsa_assistant.common.state import ProtocolScoringState, ShapeState, ModifyProtocol, SuggestionState
from cpsa_assistant.score.generate_cpsa_with_suggestion_and_score import generate_cpsa_with_suggestion_and_score

app = typer.Typer(help="Compute missing-variable scores in an existing database.")


def load_json(value, field_name):
    """Decode a stored list of objects, identifying invalid or missing fields."""
    if value is None:
        raise ValueError(f"Missing JSON in {field_name}.")
    try:
        decoded = json.loads(value)
    except (json.JSONDecodeError, TypeError, UnicodeDecodeError) as error:
        raise ValueError(f"Invalid JSON in {field_name}: {error}") from error
    if not isinstance(decoded, list) or not all(isinstance(item, dict) for item in decoded):
        raise ValueError(f"Expected a JSON list of objects in {field_name}.")
    return decoded


@app.command()
def main(
    db: Annotated[Path, typer.Option(
        "--db", exists=True, dir_okay=False, readable=True, writable=True, resolve_path=True,
        help="Existing SQLite database to update in place.",
    )],
    force: Annotated[bool, typer.Option(help="Recompute existing scores as well as missing values.")] = False,
):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    query = """
    SELECT
        s.id AS suggestion_id,
        s.modify_protocol,
        s.type,
        s.rationale,

        q.defgoal,
        q.shapes,

        p.name AS protocol_name,
        p.defprotocol

    FROM suggestions s
    JOIN queries q ON s.query_id = q.id
    JOIN protocols p ON q.protocol_id = p.id

    WHERE s.type IN ('Missing_vars', 'missing_vars')
      AND (? OR s.score IS NULL)
    """

    cur.execute(query, (force,))

    results = []
    count = 0

    for row in cur.fetchall():
        try:
            mods = load_json(row["modify_protocol"], "suggestions.modify_protocol")
            shapes = load_json(row["shapes"], "queries.shapes")

            protocol = row["defprotocol"]

            if not isinstance(shapes, list) or len(shapes) != 1:
                raise ValueError("Exactly one original CPSA shape is required per query.")

            ps = ProtocolScoringState(
                defprotocol=protocol,
                defgoal=row["defgoal"],
                shapes=[ShapeState.from_dict(shapes[0])]
            )

            ss = SuggestionState(
                protocol_modifications=[
                    ModifyProtocol.from_dict(mod) for mod in mods
                ]
            )

            score = generate_cpsa_with_suggestion_and_score(ps, ss)

            results.append({
                "suggestion_id": row["suggestion_id"],
                "protocol": row["protocol_name"],
                "score": score,
            })

            if score != 1:
                count += 1
                print(
                    f"[OK] protocol={row['protocol_name']} "
                    f"suggestion={row['suggestion_id']} "
                    f"score={score:.4f}"
                )
            cur.execute("""
                UPDATE suggestions
                SET score = ?
                WHERE id = ?
            """, (score, row["suggestion_id"]))
            conn.commit()
        except Exception as e:
            print(
                f"[ERROR] suggestion_id={row['suggestion_id']} "
                f"protocol={row['protocol_name']} "
                f"error={e}"
            )

    conn.close()

    print(f"\nFinished. Computed {len(results)} scores.")
    print(f"Number of non-optimal scores: {count}")


if __name__ == "__main__":
    app()
