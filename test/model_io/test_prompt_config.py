# © 2026 The MITRE Corporation. All Rights Reserved.

from pathlib import Path

import pytest

from cpsa_assistant.model_io import config
from cpsa_assistant.model_io.experiments import Experiment
from cpsa_assistant.model_io.specs import PromptSpec


@pytest.fixture
def prompt_config(tmp_path, monkeypatch):
    config_file = tmp_path / "prompts.toml"
    monkeypatch.setattr(config, "PROMPT_CONFIG", config_file)
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    return config_file


def test_experiment_resolves_both_prompt_sections(prompt_config, tmp_path, monkeypatch):
    prompt_config.write_text(
        '[prompts]\n'
        'BASIC = "custom/basic.txt"\n'
        'EFP = "/data/custom-efp.txt"\n'
        'ESG = "~/custom-esg.txt"\n'
        '[agentic_prompts]\n'
        'BASIC = "instructions/basic.txt"\n'
        'EFP = "/data/agentic-efp.txt"\n'
        'ESG = "~/agentic-esg.txt"\n'
    )
    other_directory = tmp_path / "another-working-directory"
    other_directory.mkdir()
    monkeypatch.chdir(other_directory)
    expected = {
        "BASIC": (tmp_path / "custom/basic.txt", tmp_path / "instructions/basic.txt"),
        "EFP": (Path("/data/custom-efp.txt"), Path("/data/agentic-efp.txt")),
        "ESG": (Path.home() / "custom-esg.txt", Path.home() / "agentic-esg.txt"),
    }
    for name, (standard, agentic) in expected.items():
        experiment = Experiment(model="example", prompt_spec=name, database_spec="seeds")
        assert experiment.prompt_path == standard
        assert experiment.agentic_prompt_path == agentic


@pytest.mark.parametrize("section,agentic", [("prompts", False), ("agentic_prompts", True)])
@pytest.mark.parametrize("entry", ["", 'BASIC = ""', "BASIC = 123"])
def test_invalid_prompt_entry_identifies_config(prompt_config, section, agentic, entry):
    prompt_config.write_text(f"[{section}]\n{entry}\n")
    with pytest.raises(ValueError, match=rf"{section}\.BASIC") as error:
        config.get_prompt_path(PromptSpec.BASIC, agentic=agentic)
    assert str(prompt_config) in str(error.value)


def test_missing_prompt_config_identifies_file(prompt_config):
    with pytest.raises(FileNotFoundError, match="Prompt configuration not found") as error:
        config.get_prompt_path(PromptSpec.BASIC)
    assert str(prompt_config) in str(error.value)


@pytest.mark.parametrize("path, expected", [
    ("custom/agent.txt", "relative"),
    ("/data/agent.txt", "absolute"),
    ("~/agent.txt", "home"),
])
def test_agent_prompt_path_uses_shared_path_rules(prompt_config, tmp_path, monkeypatch, path, expected):
    prompt_config.write_text(f'[agentic_prompts]\nAGENT = "{path}"\n')
    other_directory = tmp_path / "other"
    other_directory.mkdir()
    monkeypatch.chdir(other_directory)
    paths = {
        "relative": tmp_path / "custom/agent.txt",
        "absolute": Path("/data/agent.txt"),
        "home": Path.home() / "agent.txt",
    }

    assert config.get_agentic_agent_prompt_path() == paths[expected]


@pytest.mark.parametrize("entry", ["", 'AGENT = ""', "AGENT = 123"])
def test_invalid_agent_prompt_entry_identifies_config(prompt_config, entry):
    prompt_config.write_text(f"[agentic_prompts]\n{entry}\n")

    with pytest.raises(ValueError, match=r"agentic_prompts\.AGENT") as error:
        config.get_agentic_agent_prompt_path()

    assert str(prompt_config) in str(error.value)
