# © 2026 The MITRE Corporation. All Rights Reserved.

"""Installed commands for evaluation, data generation, and metrics."""

from importlib import import_module
from importlib.resources import files
from pathlib import Path
from typing import Annotated

import typer


app = typer.Typer(no_args_is_help=True, help="CPSA protocol repair evaluation and dataset tools.")


@app.command("init")
def initialize(
    directory: Annotated[Path, typer.Option(help="Directory for configuration, prompts, and .env.example.")] = Path("."),
):
    """Create a workspace without replacing existing files."""
    directory = directory.expanduser().resolve()
    resources = files("cpsa_assistant").joinpath("resources")
    created = 0

    def copy_missing(source, destination: Path):
        nonlocal created
        if source.is_dir():
            for child in source.iterdir():
                copy_missing(child, destination / child.name)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                with destination.open("xb") as output:
                    output.write(source.read_bytes())
            except FileExistsError:
                return
            created += 1

    copy_missing(resources, directory)
    typer.echo(f"Workspace: {directory} ({created} files created; existing files preserved).")
    typer.echo("Set database paths in config/databases.toml and copy .env.example to .env for your model settings.")


def register(name: str, module: str, description: str) -> None:
    def dispatch(context: typer.Context):
        command = import_module(f"cpsa_assistant.cli.{module}").app
        command(args=context.args, prog_name=f"cpsa-assistant {name}", standalone_mode=False)

    dispatch.__doc__ = description
    app.command(
        name,
        add_help_option=False,
        context_settings={"allow_extra_args": True, "ignore_unknown_options": True},
    )(dispatch)


for name, module, description in (
    ("evaluate", "evaluation.evaluate", "Evaluate using OpenAI, Claude, Azure, or a compatible server."),
    ("azure", "evaluation.azure.single_shot", "Run Azure single-shot evaluation."),
    ("agentic", "evaluation.azure.agentic_models", "Run Azure agentic evaluation."),
    ("vllm", "evaluation.vllm.vllm_models", "Evaluate a hosted vLLM model."),
    ("augmentations", "augment_data.run_augmentations_over_seeds", "Generate and validate payload augmentations."),
    ("interleavings", "augment_data.run_interleavings_over_seeds", "Generate interleavings without CPSA validation."),
    ("validate-interleavings", "augment_data.validate_interleavings", "Validate saved interleavings."),
    ("score", "metrics.run_score_over_db", "Compute scores in a database."),
    ("reward", "metrics.run_reward_over_db", "Compute rewards in a database."),
):
    register(name, module, description)


if __name__ == "__main__":
    app()
