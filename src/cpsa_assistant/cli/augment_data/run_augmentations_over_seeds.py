# © 2026 The MITRE Corporation. All Rights Reserved.

from pathlib import Path
import logging
from typing import Annotated

import typer

from cpsa_assistant.augment_data.augmentations.augment_and_compare import auto_augment_and_compare
from cpsa_assistant.database.initialize import initialize_database
from cpsa_assistant.model_io.config import get_database_path
from cpsa_assistant.model_io.specs import DatabaseSpec

app = typer.Typer(help="Generate payload augmentations from a seeds database.")


@app.command()
def main(
    db_out: Annotated[Path, typer.Option(
        "--db-out", dir_okay=False, resolve_path=True,
        help="Output SQLite database. Created if missing; existing rows are retained.",
    )],
    db_in: Annotated[Path | None, typer.Option(
        "--db-in", exists=True, dir_okay=False, readable=True, resolve_path=True,
        help="Input SQLite database. Defaults to seeds in config/databases.toml.",
    )] = None,
    aug_goal: Annotated[int, typer.Option(
        min=1, help="Number of augmentation candidates to process per seed protocol.",
    )] = 9,
    payload: Annotated[str, typer.Option(help="Payload variable name to insert.")] = "payload",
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
                "Update config/databases.toml or provide --db-in.",
                param_hint="--db-in",
            )
    if db_in.resolve() == db_out.resolve() or (
        db_out.exists() and db_in.samefile(db_out)
    ):
        raise typer.BadParameter(
            "Input and output databases must be different files.", param_hint="--db-out"
        )

    initialize_database(db_out)
    typer.echo(f"Generating payload augmentations from {db_in} into {db_out}...")
    auto_augment_and_compare(aug_goal, payload, db_in, db_out)
    typer.echo(f"Payload augmentation finished. Output database: {db_out}")


if __name__ == "__main__":
    app()
