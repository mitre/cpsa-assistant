# © 2026 The MITRE Corporation. All Rights Reserved.

"""Refresh the default files shipped in a wheel from the repository sources."""

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    resources = ROOT / "src" / "cpsa_assistant" / "resources"
    for source in (ROOT / "prompts").rglob("*.txt"):
        destination = resources / source.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    for source, relative in (
        (ROOT / "config/prompts.toml", "config/prompts.toml"),
        (ROOT / ".env.example", ".env.example"),
    ):
        destination = resources / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    print("Updated packaged defaults; database templates retain portable paths.")


if __name__ == "__main__":
    main()
