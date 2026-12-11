# © 2026 The MITRE Corporation. All Rights Reserved.

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import httpx
import pytest
from openai import AzureOpenAI, OpenAI
from typer.testing import CliRunner

from cpsa_assistant.cli.evaluation import providers
from cpsa_assistant.cli.evaluation import evaluate as command
from cpsa_assistant.cli.main import app


@pytest.fixture
def settings(monkeypatch):
    for key, value in {
        "OPENAI_API_KEY": "openai-test-key",
        "ANTHROPIC_API_KEY": "claude-test-key",
        "ANTHROPIC_WORKSPACE_ID": "test-workspace",
        "AZURE_OPENAI_ENDPOINT": "https://azure.example/",
        "AZURE_OPENAI_KEY": "azure-test-key",
        "AZURE_OPENAI_API_VERSION": "test-version",
        "LOCAL_OPENAI_ENDPOINT": "http://localhost:8000/v1",
        "LOCAL_OPENAI_KEY": "hosted-test-key",
        "MODELS": "test-model",
        "PROMPTS": "BASIC",
        "DATABASES": "seeds",
        "REPETITIONS": "1",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("MODEL_PROVIDER", raising=False)


@pytest.mark.parametrize("provider,host,key", [
    (providers.Provider.openai, "api.openai.com", "openai-test-key"),
    (providers.Provider.claude, "api.anthropic.com", "claude-test-key"),
    (providers.Provider.azure, "azure.example", "azure-test-key"),
    (providers.Provider.compatible, "localhost", "hosted-test-key"),
])
def test_provider_wire_requests(settings, monkeypatch, provider, host, key):
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(200, json={
            "id": "test", "object": "chat.completion", "created": 0,
            "model": "test-model",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "repair"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 6, "completion_tokens": 4, "total_tokens": 10},
        })

    transport = httpx.MockTransport(respond)
    for name, sdk in (("OpenAI", OpenAI), ("AzureOpenAI", AzureOpenAI)):
        monkeypatch.setattr(providers, name, lambda sdk=sdk, **kwargs: sdk(
            **kwargs, http_client=httpx.Client(transport=transport),
        ))
    with providers.connect(provider) as client:
        response = client.chat.completions.create(
            model="test-model", messages=[{"role": "user", "content": "protocol"}],
            **providers.request_options(provider, 1234),
        )
    assert response.choices[0].message.content == "repair"
    assert response.usage.total_tokens == 10
    request, = requests
    assert request.url.host == host
    assert request.url.path.endswith("/chat/completions")
    if provider == providers.Provider.azure:
        assert request.headers["api-key"] == key
        assert request.url.params["api-version"] == "test-version"
        assert "/deployments/test-model/" in request.url.path
    else:
        assert request.headers["authorization"] == f"Bearer {key}"
    if provider == providers.Provider.claude:
        assert request.headers["anthropic-workspace-id"] == "test-workspace"
    body = json.loads(request.content)
    token_field = "max_completion_tokens" if provider in (
        providers.Provider.openai, providers.Provider.azure,
    ) else "max_tokens"
    assert body == {
        "model": "test-model", "messages": [{"role": "user", "content": "protocol"}],
        token_field: 1234,
    }


@pytest.mark.parametrize("provider", list(providers.Provider))
def test_cli_uses_shared_scoring_and_compares_selections(settings, monkeypatch, provider):
    client = MagicMock()
    client.__enter__.return_value = client
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="repair"))],
        usage=SimpleNamespace(total_tokens=10),
    )
    connect = Mock(return_value=client)
    monkeypatch.setattr(command, "connect", connect)
    runner = command.evaluation
    monkeypatch.setattr(runner, "load_test_examples", Mock(return_value=[{
        "prompt": [{"role": "system", "content": "instructions"},
                   {"role": "user", "content": "protocol"}],
    }]))
    reward = Mock(return_value=(0.75, "protocol-state", "suggestion-state"))
    score = Mock(return_value=1)
    monkeypatch.setattr(runner, "reward_with_experiment", reward)
    monkeypatch.setattr(runner, "generate_cpsa_with_suggestion_and_score", score)
    monkeypatch.setenv("REPETITIONS", "2")
    result = CliRunner().invoke(app, [
        "evaluate", "--provider", provider.value,
        "--model", "one", "--model", "two",
        "--prompt", "BASIC", "--prompt", "ESG", "--database", "seeds",
    ])
    assert result.exit_code == 0, result.output
    connect.assert_called_once_with(provider)
    assert reward.call_count == score.call_count == 8
    score.assert_called_with("protocol-state", "suggestion-state")
    assert "Average reward: 0.75" in result.output
    assert "Average score: 1.0" in result.output
    assert "Total tokens across all experiments: 80" in result.output


@pytest.mark.parametrize("provider,key", [
    ("openai", "OPENAI_API_KEY"), ("claude", "ANTHROPIC_API_KEY"),
    ("azure", "AZURE_OPENAI_KEY"), ("compatible", "LOCAL_OPENAI_ENDPOINT"),
])
def test_missing_credentials_fail_before_evaluation(settings, monkeypatch, provider, key):
    monkeypatch.delenv(key)
    run = Mock()
    monkeypatch.setattr(command.evaluation, "main", run)
    result = CliRunner().invoke(app, ["evaluate", "--provider", provider])
    assert result.exit_code != 0
    assert key in result.output
    run.assert_not_called()


@pytest.mark.parametrize("environment,expected", [(None, "azure"), ("claude", "claude")])
def test_provider_default_and_environment(settings, monkeypatch, environment, expected):
    if environment:
        monkeypatch.setenv("MODEL_PROVIDER", environment)
    connect = Mock(return_value=MagicMock())
    monkeypatch.setattr(command, "connect", connect)
    monkeypatch.setattr(command.evaluation, "main", Mock(return_value=(1, 1, 0)))
    result = CliRunner().invoke(app, ["evaluate"])
    assert result.exit_code == 0, result.output
    connect.assert_called_once_with(providers.Provider(expected))


@pytest.mark.parametrize("args", [["--provider", "invalid"], ["--max-output-tokens", "0"]])
def test_invalid_options_do_not_construct_client(settings, monkeypatch, args):
    connect = Mock()
    monkeypatch.setattr(command, "connect", connect)
    result = CliRunner().invoke(app, ["evaluate", *args])
    assert result.exit_code != 0
    connect.assert_not_called()


def test_help_needs_no_credentials(monkeypatch):
    connect = Mock()
    monkeypatch.setattr(command, "connect", connect)
    result = CliRunner().invoke(app, ["evaluate", "--help"])
    assert result.exit_code == 0, result.output
    assert "azure" in result.output
    connect.assert_not_called()
