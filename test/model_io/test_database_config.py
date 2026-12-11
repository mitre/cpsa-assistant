# © 2026 The MITRE Corporation. All Rights Reserved.

from pathlib import Path

import pytest

from cpsa_assistant.model_io import config
from cpsa_assistant.model_io.experiments import Experiment
from cpsa_assistant.model_io.specs import DatabaseSpec


@pytest.fixture
def database_config(tmp_path, monkeypatch):
    config_file = tmp_path / "databases.toml"
    monkeypatch.setattr(config, "DATABASE_CONFIG", config_file)
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    return config_file


def test_experiments_use_configured_paths(database_config):
    database_config.write_text(
        '[databases]\n'
        'seeds = "data/protocol_seeds.db"\n'
        'payload_augs = "/data/protocol_augmentations.db"\n'
        'interleavings = "~/protocol_interleavings.db"\n'
    )
    expected = {
        "seeds": database_config.parent / "data/protocol_seeds.db",
        "payload_augs": Path("/data/protocol_augmentations.db"),
        "interleavings": Path.home() / "protocol_interleavings.db",
    }
    for name, path in expected.items():
        experiment = Experiment(model="example", prompt_spec="BASIC", database_spec=name)
        assert experiment.database_path == path


@pytest.mark.parametrize(
    "contents",
    ['[databases]\n', '[databases]\nseeds = ""\n', '[databases]\nseeds = 123\n'],
)
def test_invalid_selected_path_names_config_to_edit(database_config, contents):
    database_config.write_text(contents)
    with pytest.raises(ValueError, match="databases.seeds") as error:
        config.get_database_path(DatabaseSpec.SEEDS)
    assert str(database_config) in str(error.value)


def test_missing_configuration_names_file(database_config):
    with pytest.raises(FileNotFoundError, match="Database configuration not found"):
        config.get_database_path(DatabaseSpec.SEEDS)
