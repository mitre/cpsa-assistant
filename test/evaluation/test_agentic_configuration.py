# © 2026 The MITRE Corporation. All Rights Reserved.

from importlib import import_module
import runpy
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner


@pytest.fixture
def agentic_settings(monkeypatch):
    script = import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")
    monkeypatch.delenv("MODELS", raising=False)
    for name, value in {
        "AZURE_OPENAI_ENDPOINT": "https://configured.example/",
        "AZURE_OPENAI_API_VERSION": "configured-version",
        "AZURE_OPENAI_KEY": "offline-key",
        "CODEX_MODEL": "configured-model",
        "PROMPTS": "BASIC", "DATABASES": "seeds", "REPETITIONS": "1",
    }.items():
        monkeypatch.setenv(name, value)
    client = Mock()
    factory = Mock(return_value=client)
    default_client = Mock()
    monkeypatch.setattr(script, "AsyncAzureOpenAI", factory)
    monkeypatch.setattr(script, "set_default_openai_client", default_client)
    monkeypatch.setattr(script, "set_tracing_disabled", Mock())
    monkeypatch.setattr(script, "set_default_openai_api", Mock())
    return script, factory, default_client, client


def test_azure_client_uses_environment(agentic_settings):
    script, factory, default_client, client = agentic_settings

    script.configure_client()

    factory.assert_called_once_with(
        azure_endpoint="https://configured.example/",
        api_version="configured-version", api_key="offline-key",
    )
    default_client.assert_called_once_with(client)
    script.set_tracing_disabled.assert_called_once_with(True)


def test_agent_uses_azure_chat_completions_instead_of_responses(agentic_settings):
    script, _, _, _ = agentic_settings

    script.configure_client()

    script.set_default_openai_api.assert_called_once_with("chat_completions")


@pytest.mark.parametrize("name", [
    "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_VERSION", "AZURE_OPENAI_KEY",
])
@pytest.mark.parametrize("value", [None, " "])
def test_missing_client_settings_fail_clearly(agentic_settings, monkeypatch, name, value):
    script, factory, default_client, _ = agentic_settings
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)

    with pytest.raises(script.typer.BadParameter, match=name) as error:
        script.configure_client()

    assert "offline-key" not in str(error.value)
    factory.assert_not_called()
    default_client.assert_not_called()


@pytest.mark.parametrize("override, expected", [
    (None, "configured-model"), ("override-model", "override-model"),
])
def test_model_selection_uses_environment_or_cli(agentic_settings, monkeypatch, override, expected):
    script, _, _, _ = agentic_settings
    main = Mock(return_value=(0.75, 1))
    monkeypatch.setattr(script, "main", main)
    args = [] if override is None else ["--model", override]

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    main.assert_called_once()
    assert main.call_args.args[0].model == expected


@pytest.mark.parametrize("value", [None, " "])
def test_missing_model_fails_before_evaluation(agentic_settings, monkeypatch, value):
    script, _, _, _ = agentic_settings
    if value is None:
        monkeypatch.delenv("CODEX_MODEL")
    else:
        monkeypatch.setenv("CODEX_MODEL", value)
    main = Mock()
    monkeypatch.setattr(script, "main", main)

    result = CliRunner().invoke(script.app, [])

    assert result.exit_code != 0
    assert "CODEX_MODEL" in result.output
    main.assert_not_called()


def test_import_and_help_do_not_require_credentials(monkeypatch):
    import agents
    import dotenv
    import openai
    from pathlib import Path

    factory = Mock()
    monkeypatch.setattr(openai, "AsyncAzureOpenAI", factory)
    monkeypatch.setattr(agents, "set_default_openai_client", Mock())
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: None)
    for name in ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_VERSION", "AZURE_OPENAI_KEY", "CODEX_MODEL"):
        monkeypatch.delenv(name, raising=False)
    path = Path(__file__).resolve().parents[2] / "src/cpsa_assistant/cli/evaluation/azure/agentic_models.py"

    namespace = runpy.run_path(str(path), run_name="import_check")
    result = CliRunner().invoke(namespace["app"], ["--help"])

    assert result.exit_code == 0, result.output
    assert "--model" in result.output
    factory.assert_not_called()


@pytest.mark.parametrize("configured, override, expected", [
    ("azure-deployment", None, ["azure-deployment"]),
    ("deployment-a, deployment-b", None, ["deployment-a", "deployment-b"]),
    ("azure-deployment", "cli-deployment", ["cli-deployment"]),
])
def test_agent_uses_shared_azure_models(agentic_settings, monkeypatch, configured, override, expected):
    script, _, _, _ = agentic_settings
    monkeypatch.setenv("MODELS", configured)
    monkeypatch.delenv("CODEX_MODEL")
    main = Mock(return_value=(0.75, 1))
    monkeypatch.setattr(script, "main", main)

    result = CliRunner().invoke(script.app, [] if override is None else ["--model", override])

    assert result.exit_code == 0, result.output
    assert [call.args[0].model for call in main.call_args_list] == expected
