# © 2026 The MITRE Corporation. All Rights Reserved.

"""Run resumable CPSA validation on a generated interleaving database."""

from contextlib import closing
from pathlib import Path
import logging
import sqlite3
from typing import Annotated

import typer

from cpsa_assistant.augment_data.interleavings.validate_database import validate_one
from cpsa_assistant.database.get_from_database import fetch_protocols_queries_suggestions
from cpsa_assistant.database.write_to_database import write_score_reward_shapes
from cpsa_assistant.model_io.config import get_database_path
from cpsa_assistant.model_io.specs import DatabaseSpec


app = typer.Typer(help="Populate CPSA analysis, condensed shapes, reward, and score in place.")


@app.command()
def main(
    db: Annotated[Path | None, typer.Option(
        "--db", exists=True, dir_okay=False, readable=True, writable=True, resolve_path=True,
        help="Generated database to update. Defaults to interleavings in config/databases.toml.",
    )] = None,
    limit: Annotated[int | None, typer.Option(
        min=1, help="Maximum suggestions to attempt in this run. Default: all pending.",
    )] = None,
    force: Annotated[bool, typer.Option(help="Revalidate completed suggestions too.")] = False,
    verbose: Annotated[bool, typer.Option(help="Show detailed diagnostic logging.")] = False,
):
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    if db is None:
        try:
            db = get_database_path(DatabaseSpec.INTERLEAVINGS).resolve()
        except (OSError, ValueError) as error:
            raise typer.BadParameter(str(error), param_hint="--db") from error
        if not db.is_file():
            raise typer.BadParameter(
                f"Configured interleavings database is not a file: {db}. "
                "Update config/databases.toml or provide --db.", param_hint="--db",
            )

    # An empty shapes list is a completed analysis; only SQL NULL means missing.
    requirement = None if force else """(
        s.reward IS NULL OR s.score IS NULL OR q.shapes IS NULL
        OR COALESCE(TRIM(q.cpsa_analysis), '') = ''
    )"""
    try:
        protocols = fetch_protocols_queries_suggestions(db, requirement=requirement)
    except sqlite3.Error as error:
        raise typer.BadParameter(f"Cannot read interleaving database: {error}", param_hint="--db") from error

    attempted = completed = failed = 0
    with closing(sqlite3.connect(db)) as connection:
        for protocol in protocols:
            for goal in protocol.goals:
                analysis = None
                for suggestion in goal.suggestions:
                    if limit is not None and attempted >= limit:
                        break
                    attempted += 1
                    typer.echo(f"Validating suggestion {suggestion.suggestion_id} ({protocol.file_name})...")
                    try:
                        score, reward, analysis = validate_one(
                            protocol.defprotocol, goal.defgoal, suggestion,
                            analysis=analysis, augmented_from=protocol.augmented_from,
                        )
                        write_score_reward_shapes(
                            conn=connection, suggestion_id=suggestion.suggestion_id,
                            query_id=goal.query_id, score=score, reward=reward,
                            orig_analysis=analysis,
                        )
                        connection.commit()
                        completed += 1
                        typer.echo(f"Saved suggestion {suggestion.suggestion_id}: reward={reward}, score={score}")
                    except Exception as error:
                        connection.rollback()
                        failed += 1
                        typer.echo(f"Suggestion {suggestion.suggestion_id} failed: {error}", err=True)
                if limit is not None and attempted >= limit:
                    break
            if limit is not None and attempted >= limit:
                break
    typer.echo(f"Attempted: {attempted}; completed: {completed}; failed: {failed}.")
    if failed:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
