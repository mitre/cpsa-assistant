# © 2026 The MITRE Corporation. All Rights Reserved.

"""Locate editable user configuration independently of the installed package."""

import os
from pathlib import Path


def get_project_root() -> Path:
    """Use an explicit workspace, a source checkout, or the current directory."""
    configured = os.getenv("CPSA_ASSISTANT_HOME", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    if (Path.cwd() / "config" / "prompts.toml").is_file():
        return Path.cwd()
    checkout = Path(__file__).resolve().parents[2]
    if (checkout / "pyproject.toml").is_file() and (checkout / "config").is_dir():
        return checkout
    return Path.cwd()
