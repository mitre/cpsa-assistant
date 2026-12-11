# © 2026 The MITRE Corporation. All Rights Reserved.

"""Generate interleavings and persist remapped goals and suggestions."""

from contextlib import closing
from pathlib import Path
import logging
import sqlite3
from typing import Annotated

import typer

from cpsa_assistant.augment_data.interleavings.merge_database import iter_interleaved_protocols
from cpsa_assistant.database.get_from_database import fetch_protocols_queries_suggestions_with_score_reward_1
from cpsa_assistant.database.initialize import initialize_database
from cpsa_assistant.database.write_to_database import write_protocol_states
from cpsa_assistant.model_io.config import get_database_path
from cpsa_assistant.model_io.specs import DatabaseSpec


app = typer.Typer(help="Generate interleavings without running CPSA or scoring.")


@app.command()
def main(
    db_out: Annotated[Path, typer.Option(
        "--db-out", dir_okay=False, resolve_path=True,
        help="Output database. Created if missing; existing data is retained.",
    )],
    db_in: Annotated[Path | None, typer.Option(
        "--db-in", exists=True, dir_okay=False, readable=True, resolve_path=True,
        help="Input seeds database. Defaults to seeds in config/databases.toml.",
    )] = None,
    max_pairs: Annotated[int | None, typer.Option(
        min=1, help="Limit source protocol pairs. Default: all pairs.",
    )] = None,
    max_interleavings: Annotated[int | None, typer.Option(
        min=1, help="Limit saved merged variants per pair. Default: all variants.",
    )] = None,
    verbose: Annotated[bool, typer.Option(help="Show detailed diagnostic logging.")] = False,
):
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    if db_in is None:
        try:
            db_in = get_database_path(DatabaseSpec.SEEDS).resolve()
        except (OSError, ValueError) as error:
            raise typer.BadParameter(str(error), param_hint="--db-in") from error
        if not db_in.is_file():
            raise typer.BadParameter(
                f"Configured seeds database is not a file: {db_in}. "
                "Update config/databases.toml or supply --db-in.", param_hint="--db-in",
            )
    if db_in.resolve() == db_out.resolve() or (db_out.exists() and db_in.samefile(db_out)):
        raise typer.BadParameter(
            "Input and output databases must be different files.", param_hint="--db-out",
        )
    seeds = fetch_protocols_queries_suggestions_with_score_reward_1(db_in)
    if len(seeds) < 2:
        raise typer.BadParameter(
            "At least two seed protocols with reward = 1 and score = 1 are required.",
            param_hint="--db-in",
        )

    initialize_database(db_out)
    typer.echo(f"Generating interleavings from {len(seeds)} eligible seed protocols...")
    with closing(sqlite3.connect(db_out)) as connection:
        before = connection.execute("SELECT COUNT(*) FROM suggestions").fetchone()[0]
        processed = 0
        try:
            for candidate in iter_interleaved_protocols(
                seeds, max_pairs=max_pairs, max_interleavings=max_interleavings,
            ):
                write_protocol_states(db_out, [candidate])
                processed += 1
        except ValueError as error:
            typer.echo(f"Interleaving generation stopped: {error}", err=True)
            raise typer.Exit(code=1) from error
        after = connection.execute("SELECT COUNT(*) FROM suggestions").fetchone()[0]
    typer.echo(f"Prepared candidates: {processed}; new suggestions saved: {after - before}.")
    typer.echo("CPSA analysis, shapes, reward, and score remain pending for later validation.")


if __name__ == "__main__":
    app()
