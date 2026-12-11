# © 2026 The MITRE Corporation. All Rights Reserved.

import json
import re

import pytest
from typer.testing import CliRunner

from tools.skills import export_prompt_skill as exporter


def configured_prompts(tmp_path, monkeypatch):
    monkeypatch.setattr(exporter, "ROOT", tmp_path)
    config = {}
    expected = {}
    for name, (section, key) in exporter.REFERENCES.items():
        source = tmp_path / "prompts" / name
        source.parent.mkdir(exist_ok=True)
        content = f"Instructions for {name}\r\n  Keep whitespace.\t\n".encode()
        source.write_bytes(content)
        expected[name] = content
        config.setdefault(section, {})[key] = source.relative_to(tmp_path).as_posix()
    path = tmp_path / "prompts.toml"
    path.write_text("\n".join(
        f"[{section}]\n" + "\n".join(f"{key} = {json.dumps(value)}" for key, value in values.items())
        for section, values in config.items()
    ))
    return path, expected


def test_exported_skill_is_self_contained_and_preserves_prompt_bytes(tmp_path, monkeypatch):
    config, expected = configured_prompts(tmp_path, monkeypatch)
    output = tmp_path / "portable-skill"

    result = CliRunner().invoke(exporter.app, ["--config", str(config), "--output", str(output)])

    assert result.exit_code == 0, result.output
    assert (output / "SKILL.md").read_bytes() == (exporter.SKILL / "SKILL.md").read_bytes()
    for name, content in expected.items():
        assert (output / "references" / name).read_bytes() == content
        assert (tmp_path / "prompts" / name).read_bytes() == content
    links = re.findall(r"\]\((references/[^)]+)\)", (output / "SKILL.md").read_text())
    assert len(links) == 3
    assert all((output / path).is_file() for path in links)


def test_missing_prompt_does_not_leave_partial_export(tmp_path, monkeypatch):
    config, _ = configured_prompts(tmp_path, monkeypatch)
    (tmp_path / "prompts" / "esg.txt").unlink()
    output = tmp_path / "portable-skill"

    result = CliRunner().invoke(exporter.app, ["--config", str(config), "--output", str(output)])

    assert result.exit_code != 0
    assert not output.exists()
