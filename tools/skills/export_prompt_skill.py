# © 2026 The MITRE Corporation. All Rights Reserved.

"""Bundle the configured prompts as references for a portable repair skill."""

from pathlib import Path
from typing import Annotated
import tomllib

import typer


ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(__file__).resolve().parent / "cpsa-protocol-repair"
REFERENCES = {
    "basic.txt": ("prompts", "BASIC"),
    "efp.txt": ("prompts", "EFP"),
    "esg.txt": ("prompts", "ESG"),
}
app = typer.Typer()


def export_skill(config_path: Path, output: Path) -> None:
    """Read all sources before writing; copy prompt contents without reformatting."""
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    contents = {}
    for name, (section, key) in REFERENCES.items():
        value = config.get(section, {}).get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Set {section}.{key} in {config_path}.")
        source = Path(value).expanduser()
        if not source.is_absolute():
            source = ROOT / source
        contents[name] = source.read_bytes()
    entrypoint = (SKILL / "SKILL.md").read_bytes()
    references = output / "references"
    references.mkdir(parents=True, exist_ok=True)
    if output.resolve() != SKILL.resolve():
        (output / "SKILL.md").write_bytes(entrypoint)
    for name, content in contents.items():
        (references / name).write_bytes(content)


@app.command()
def export(
    config: Annotated[Path, typer.Option(help="Prompt configuration; relative prompt paths start at the project root.")] = ROOT / "config" / "prompts.toml",
    output: Annotated[Path, typer.Option(help="Skill bundle directory; existing exported prompt references are replaced.")] = SKILL,
):
    try:
        export_skill(config, output)
    except (OSError, ValueError) as error:
        raise typer.BadParameter(str(error)) from error
    typer.echo(f"Exported {len(REFERENCES)} prompt references to {output}.")


if __name__ == "__main__":
    app()
