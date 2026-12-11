# © 2026 The MITRE Corporation. All Rights Reserved.

"""Load database and prompt locations shared by training and evaluation."""

from pathlib import Path
import tomllib

from .specs import DatabaseSpec, PromptSpec
from cpsa_assistant.workspace import get_project_root


PROJECT_ROOT = get_project_root()
DATABASE_CONFIG = PROJECT_ROOT / "config" / "databases.toml"
PROMPT_CONFIG = PROJECT_ROOT / "config" / "prompts.toml"

_DATABASE_KEYS = {
    DatabaseSpec.SEEDS: "seeds",
    DatabaseSpec.AUGMENTATIONS: "payload_augs",
    DatabaseSpec.INTERLEAVINGS: "interleavings",
}


def get_database_path(database: DatabaseSpec) -> Path:
    """Resolve a configured path without opening or creating a database."""
    return _get_configured_path(DATABASE_CONFIG, "databases", _DATABASE_KEYS[database])


def get_prompt_path(prompt: PromptSpec, *, agentic: bool = False) -> Path:
    """Resolve a standard prompt or Agentic instruction file from configuration."""
    section = "agentic_prompts" if agentic else "prompts"
    return _get_configured_path(PROMPT_CONFIG, section, prompt.name)


def get_agentic_agent_prompt_path() -> Path:
    """Resolve the common agent instructions used by the Agentic evaluator."""
    return _get_configured_path(PROMPT_CONFIG, "agentic_prompts", "AGENT")


def _get_configured_path(config_path: Path, section: str, key: str) -> Path:
    try:
        with config_path.open("rb") as config_file:
            config = tomllib.load(config_file)
    except FileNotFoundError as error:
        label = "Database" if section == "databases" else "Prompt"
        raise FileNotFoundError(
            f"{label} configuration not found: {config_path}. "
            f"Create {config_path.name} with a [{section}] section."
        ) from error

    entries = config.get(section, {})
    value = entries.get(key) if isinstance(entries, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"Set {section}.{key} to a nonempty file path in {config_path}."
        )

    path = Path(value).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path
