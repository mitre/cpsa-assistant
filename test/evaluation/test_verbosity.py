# © 2026 The MITRE Corporation. All Rights Reserved.

from importlib import import_module
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
from typer.testing import CliRunner


def prepare_evaluation(backend, monkeypatch):
    for key, value in {
        "MODELS": "offline-model", "PROMPTS": "BASIC", "DATABASES": "seeds",
        "REPETITIONS": "1", "MDEV_OPENAI_KEY": "offline-test-key",
    }.items():
        monkeypatch.setenv(key, value)
    folder = "azure" if backend == "agentic" else backend
    module = "single_shot" if backend == "azure" else f"{backend}_models"
    script = import_module(f"cpsa_assistant.cli.evaluation.{folder}.{module}")
    # Restore the logger after each test, including its default NOTSET level.
    monkeypatch.setattr(script.logger, "level", logging.NOTSET)
    experiment = SimpleNamespace(
        model="offline-model", prompt_path=Path("prompt.txt"), input_spec=None,
        database_path=Path("seeds.db"), n=1, seed=26,
    )
    monkeypatch.setattr(script, "Experiment", lambda **kwargs: experiment)
    examples = [{"prompt": [
        {"role": "system", "content": "DETAILED_INSTRUCTIONS"},
        {"role": "user", "content": "DETAILED_PROMPT"},
    ]}]
    usage = SimpleNamespace(total_tokens=10, prompt_tokens=6, completion_tokens=4,
                            input_tokens=6, output_tokens=4)
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="DETAILED_RESPONSE"))],
        final_output="DETAILED_RESPONSE", usage=usage,
        context_wrapper=SimpleNamespace(usage=usage),
    )
    client = MagicMock()
    client.chat.completions.create.return_value = response
    reward = Mock(return_value=(0.75, "DETAILED_PS", "DETAILED_SS"))
    scoring = Mock(return_value=1)
    monkeypatch.setattr(script, "reward_with_experiment", reward)
    monkeypatch.setattr(script, "generate_cpsa_with_suggestion_and_score", scoring)

    if backend == "azure":
        monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://offline.example/")
        monkeypatch.setenv("AZURE_OPENAI_KEY", "offline-key")
        monkeypatch.setenv("AZURE_OPENAI_API_VERSION", "offline-version")
        monkeypatch.setattr(script, "AzureOpenAI", Mock(return_value=client))
        monkeypatch.setattr(script, "load_test_examples", Mock(return_value=examples))
    elif backend == "vllm":
        monkeypatch.setenv("LOCAL_CHAT_COMPLETIONS_MODEL", "offline-model")
        monkeypatch.setattr(script, "setup_local_client", Mock(return_value=client))
        monkeypatch.setattr(script, "load_test_examples", Mock(return_value=examples))
        monkeypatch.setattr(script, "MlflowClient", MagicMock())
        monkeypatch.setattr(script, "mlflow", MagicMock())
        monkeypatch.setattr(script, "summarize_response", lambda text: text)
    else:
        monkeypatch.setenv("CODEX_MODEL", "offline-model")
        monkeypatch.setattr(script, "configure_client", Mock())
        monkeypatch.setattr(script, "extract_examples_from_db", Mock(return_value=examples))
        monkeypatch.setattr(script, "extract_prompt_components", Mock(return_value=examples))
        monkeypatch.setattr(script, "prompt_info", Mock(return_value="DETAILED_PROMPT"))
        monkeypatch.setattr(script, "Agent", Mock())
        monkeypatch.setattr(script, "Runner", SimpleNamespace(run_sync=Mock(return_value=response)))
        monkeypatch.setattr(script, "summarize_response", lambda text: text)

    args = []
    return script, args, reward, scoring


@pytest.mark.parametrize("backend", ["azure", "vllm", "agentic"])
@pytest.mark.parametrize("verbose", [False, True])
def test_verbose_controls_details_but_preserves_results(backend, verbose, monkeypatch, caplog):
    script, args, reward, scoring = prepare_evaluation(backend, monkeypatch)
    caplog.set_level(logging.DEBUG)
    if verbose:
        args.append("--verbose")

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Average reward: 0.75" in result.output
    assert "Average score: 1.0" in result.output
    reward.assert_called_once()
    scoring.assert_called_once_with("DETAILED_PS", "DETAILED_SS")
    details = "\n".join(record.getMessage() for record in caplog.records
                        if record.name == script.logger.name)
    for marker in ("DETAILED_RESPONSE", "DETAILED_PS", "DETAILED_SS"):
        assert (marker in details) is verbose
        assert marker not in result.output


@pytest.mark.parametrize("backend", ["azure", "vllm", "agentic"])
def test_failures_remain_visible_without_verbose(backend, monkeypatch):
    script, args, reward, scoring = prepare_evaluation(backend, monkeypatch)
    reward.side_effect = ValueError("invalid repair")
    scoring.return_value = -1

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Error processing response: invalid repair" in result.output
    assert "DETAILED_RESPONSE" not in result.output
    assert "Average reward: -0.05" in result.output


def test_agentic_agent_uses_experiment_model(monkeypatch):
    script, args, _, _ = prepare_evaluation("agentic", monkeypatch)

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert script.Agent.call_args.kwargs["model"] == "offline-model"


def test_agentic_reports_example_scores_across_repetitions(monkeypatch):
    script, args, _, scoring = prepare_evaluation("agentic", monkeypatch)
    monkeypatch.setenv("REPETITIONS", "2")
    scoring.side_effect = [-1, 1]

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Example 1/1 | Repetition 1/2 | Evaluation 1/2" in result.output
    assert "Example 1/1 | Repetition 2/2 | Evaluation 2/2" in result.output
    assert "Example 1 final scores by repetition: [-1, 1]" in result.output
    assert "Change from previous repetition: +2" in result.output
    assert "Running average score" not in result.output


def test_agentic_summary_uses_only_last_final_score_per_datapoint(monkeypatch):
    script, args, _, scoring = prepare_evaluation("agentic", monkeypatch)
    monkeypatch.setenv("REPETITIONS", "2")
    example = script.extract_prompt_components.return_value[0]
    script.extract_prompt_components.return_value = [example, example.copy()]
    scoring.side_effect = [-1, -1, 1, 0]

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Results (2 datapoints; 4 evaluations)" in result.output
    assert "Average score: 0.5" in result.output
    assert "Score of 1: 1/2" in result.output
    assert "Percentage scoring 1: 50.00%" in result.output
    assert "Running average score" not in result.output


def test_agentic_turn_limit_keeps_last_candidate_and_continues(monkeypatch):
    script, args, reward, scoring = prepare_evaluation("agentic", monkeypatch)
    example = script.extract_prompt_components.return_value[0]
    script.extract_prompt_components.return_value = [example, example.copy()]
    response = script.Runner.run_sync.return_value
    error = script.MaxTurnsExceeded("Max turns (3) exceeded")
    error.run_data = SimpleNamespace(context_wrapper=SimpleNamespace(usage=SimpleNamespace(total_tokens=23)))
    calls = 0

    def run(*args, hooks, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            hooks.scores.update({1: 1, 2: -1})
            hooks.rewards.update({1: 1.0, 2: 0.25})
            raise error
        return response

    script.Runner.run_sync.side_effect = run

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Keeping the last checked candidate's reward and score" in result.output
    assert "Final reward: 0.25 | Final score: -1" in result.output
    assert "Example 2/2 | Repetition 1/1 | Evaluation 2/2" in result.output
    assert "Runs reaching the turn limit: 1" in result.output
    assert "Results (2 datapoints; 2 evaluations)" in result.output
    assert "Average score: 0.0" in result.output
    assert "Average reward: 0.5" in result.output
    assert "Total tokens: 33" in result.output
    reward.assert_called_once()
    scoring.assert_called_once()


def test_agentic_turn_limit_without_checked_reward_does_not_invent_result(monkeypatch):
    script, args, reward, scoring = prepare_evaluation("agentic", monkeypatch)

    def reach_limit(*args, hooks, **kwargs):
        hooks.scores[1] = 1
        raise script.MaxTurnsExceeded("Max turns (3) exceeded")

    script.Runner.run_sync.side_effect = reach_limit

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Average score: N/A (no final scores)" in result.output
    assert "Average reward: N/A (no recorded rewards)" in result.output
    assert "No checked candidate reward and score available" in result.output
    assert "Final score:" not in result.output
    reward.assert_not_called()
    scoring.assert_not_called()


@pytest.mark.parametrize("limited_first", [False, True])
def test_agentic_latest_run_uses_retained_turn_limit_result(monkeypatch, limited_first):
    script, args, _, scoring = prepare_evaluation("agentic", monkeypatch)
    monkeypatch.setenv("REPETITIONS", "2")
    response = script.Runner.run_sync.return_value
    calls = 0

    def run(*args, hooks, **kwargs):
        nonlocal calls
        calls += 1
        if (calls == 1) == limited_first:
            hooks.scores[1] = 0
            hooks.rewards[1] = 0.25
            raise script.MaxTurnsExceeded("Max turns (3) exceeded")
        return response

    script.Runner.run_sync.side_effect = run

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Runs reaching the turn limit: 1" in result.output
    expected_average = "1.0" if limited_first else "0.0"
    assert f"Average score: {expected_average}" in result.output
    assert "Datapoints without results in their latest run: 0" in result.output
    scoring.assert_called_once()


@pytest.mark.parametrize("name", [
    "MODELS", "PROMPTS", "DATABASES", "REPETITIONS", "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_KEY", "AZURE_OPENAI_API_VERSION",
])
@pytest.mark.parametrize("value", [None, " "])
def test_azure_missing_settings_stop_before_requests(monkeypatch, name, value):
    script, args, reward, _ = prepare_evaluation("azure", monkeypatch)
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code != 0
    assert name in result.output
    assert "offline-key" not in result.output
    script.AzureOpenAI.assert_not_called()
    reward.assert_not_called()


@pytest.mark.parametrize("value", ["0", "-1", "abc", "1.5"])
def test_azure_invalid_repetitions_stop_before_requests(monkeypatch, value):
    script, args, _, _ = prepare_evaluation("azure", monkeypatch)
    monkeypatch.setenv("REPETITIONS", value)

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code != 0
    assert "REPETITIONS must be a positive integer" in result.output
    script.AzureOpenAI.assert_not_called()


def test_azure_reports_scoring_exception_and_keeps_failure_score(monkeypatch):
    script, args, _, scoring = prepare_evaluation("azure", monkeypatch)
    scoring.side_effect = ValueError("invalid analysis")

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Error scoring response: invalid analysis" in result.output
    assert "Scoring exceptions: 1" in result.output
    assert "Average score: -1.0" in result.output


def test_azure_uses_configured_version_and_reports_progress(monkeypatch):
    script, args, _, _ = prepare_evaluation("azure", monkeypatch)
    monkeypatch.setenv("MODELS", " offline-model ")

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    script.AzureOpenAI.assert_called_once_with(
        azure_endpoint="https://offline.example/", api_key="offline-key",
        api_version="offline-version",
    )
    assert "Evaluation 1/1 (repetition 1/1, example 1/1)" in result.output
    assert "Reward: 0.75 | Score: 1 | Tokens: 10" in result.output
    assert "offline-key" not in result.output


@pytest.mark.parametrize("option, setting, field, override", [
    ("--model", "MODELS", "model", "cli-deployment"),
    ("--prompt", "PROMPTS", "prompt_spec", "EFP"),
    ("--database", "DATABASES", "database_spec", "interleavings"),
])
@pytest.mark.parametrize("unset", [False, True])
def test_azure_cli_overrides_individual_environment_setting(
    monkeypatch, option, setting, field, override, unset,
):
    script, _, _, _ = prepare_evaluation("azure", monkeypatch)
    if unset:
        monkeypatch.delenv(setting)
    monkeypatch.setattr(script, "Experiment", lambda **kwargs: SimpleNamespace(**kwargs))
    main = Mock(return_value=(0.75, 1, 10))
    monkeypatch.setattr(script, "main", main)

    result = CliRunner().invoke(script.app, [option, override])

    assert result.exit_code == 0, result.output
    main.assert_called_once()
    experiment = main.call_args.args[0]
    expected = {"model": "offline-model", "prompt_spec": "BASIC", "database_spec": "seeds"}
    expected[field] = override
    assert vars(experiment) == expected


def test_azure_repeated_cli_options_evaluate_all_combinations(monkeypatch):
    script, _, _, _ = prepare_evaluation("azure", monkeypatch)
    for name in ("MODELS", "PROMPTS", "DATABASES"):
        monkeypatch.delenv(name)
    monkeypatch.setattr(script, "Experiment", lambda **kwargs: SimpleNamespace(**kwargs))
    main = Mock(return_value=(0.75, 1, 10))
    monkeypatch.setattr(script, "main", main)

    result = CliRunner().invoke(script.app, [
        "--model", "model-a", "--model", "model-b",
        "--prompt", "BASIC", "--prompt", "EFP",
        "--database", "seeds", "--database", "interleavings",
    ])

    assert result.exit_code == 0, result.output
    actual = {
        (call.args[0].model, call.args[0].prompt_spec, call.args[0].database_spec)
        for call in main.call_args_list
    }
    assert actual == {
        (model, prompt, database)
        for model in ("model-a", "model-b")
        for prompt in ("BASIC", "EFP")
        for database in ("seeds", "interleavings")
    }
    assert main.call_count == 8


@pytest.mark.parametrize("cli", [False, True])
def test_vllm_selections_use_cli_or_environment(monkeypatch, cli):
    script, _, _, _ = prepare_evaluation("vllm", monkeypatch)
    monkeypatch.setenv("LOCAL_CHAT_COMPLETIONS_MODEL", "env-model")
    monkeypatch.setenv("PROMPTS", "EFP")
    monkeypatch.setenv("DATABASES", "interleavings")
    monkeypatch.setenv("REPETITIONS", "2")
    monkeypatch.setattr(script, "Experiment", lambda **kwargs: SimpleNamespace(**kwargs))
    main = Mock(return_value=(0.75, 1, 10))
    monkeypatch.setattr(script, "main", main)
    args = ["--prompt", "ESG", "--database", "seeds", "--n-runs", "3"] if cli else []

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    main.assert_called_once()
    experiment = main.call_args.args[0]
    assert vars(experiment) == (
        {"model": "env-model", "prompt_spec": "ESG", "database_spec": "seeds"} if cli
        else {"model": "env-model", "prompt_spec": "EFP", "database_spec": "interleavings"}
    )
    assert main.call_args.kwargs["n_runs"] == (3 if cli else 2)


def test_vllm_repeated_options_evaluate_all_combinations(monkeypatch):
    script, _, _, _ = prepare_evaluation("vllm", monkeypatch)
    monkeypatch.setattr(script, "Experiment", lambda **kwargs: SimpleNamespace(**kwargs))
    main = Mock(return_value=(0.75, 1, 10))
    monkeypatch.setattr(script, "main", main)

    result = CliRunner().invoke(script.app, [
        "--prompt", "BASIC", "--prompt", "EFP",
        "--database", "seeds", "--database", "interleavings",
    ])

    assert result.exit_code == 0, result.output
    assert main.call_count == 4
    assert {
        (call.args[0].model, call.args[0].prompt_spec, call.args[0].database_spec)
        for call in main.call_args_list
    } == {
        (model, prompt, database)
        for model in ("offline-model",) for prompt in ("BASIC", "EFP")
        for database in ("seeds", "interleavings")
    }


@pytest.mark.parametrize("value", ["0", "-1", "invalid"])
def test_vllm_invalid_repetitions_stop_before_requests(monkeypatch, value):
    script, _, _, _ = prepare_evaluation("vllm", monkeypatch)
    monkeypatch.setenv("LOCAL_CHAT_COMPLETIONS_MODEL", "offline-model")
    monkeypatch.setenv("REPETITIONS", value)

    result = CliRunner().invoke(script.app, [])

    assert result.exit_code != 0
    assert "positive integer" in result.output
    script.setup_local_client.assert_not_called()
    script.MlflowClient.assert_not_called()


def test_vllm_scoring_errors_are_visible_and_request_settings_unchanged(monkeypatch):
    script, args, _, scoring = prepare_evaluation("vllm", monkeypatch)
    scoring.side_effect = ValueError("invalid analysis")

    result = CliRunner().invoke(script.app, args)

    assert result.exit_code == 0, result.output
    assert "Error scoring response: invalid analysis" in result.output
    assert "Scoring exceptions: 1" in result.output
    assert "Average score: -1.0" in result.output
    request = script.setup_local_client.return_value.chat.completions.create.call_args.kwargs
    assert request["temperature"] == 1.0
    assert request["max_tokens"] == 6200
    assert request["extra_body"] == {"min_tokens": 2000}


@pytest.mark.parametrize("option", ["--model", "--chat-completions-model"])
def test_vllm_rejects_model_cli_overrides(monkeypatch, option):
    script, _, _, _ = prepare_evaluation("vllm", monkeypatch)

    result = CliRunner().invoke(script.app, [option, "other-model"])

    assert result.exit_code != 0
    script.setup_local_client.assert_not_called()


@pytest.mark.parametrize("value", [None, "", " ", "one,two"])
def test_vllm_requires_single_hosted_model(monkeypatch, value):
    script, _, _, _ = prepare_evaluation("vllm", monkeypatch)
    if value is None:
        monkeypatch.delenv("LOCAL_CHAT_COMPLETIONS_MODEL")
    else:
        monkeypatch.setenv("LOCAL_CHAT_COMPLETIONS_MODEL", value)

    result = CliRunner().invoke(script.app, [])

    assert result.exit_code != 0
    assert "LOCAL_CHAT_COMPLETIONS_MODEL" in result.output
    script.setup_local_client.assert_not_called()
