# © 2026 The MITRE Corporation. All Rights Reserved.

from importlib import import_module
from unittest.mock import Mock

import pytest

from cpsa_assistant.common.state import GoalState, ProtocolScoringState, ShapeState, SuggestionState
from cpsa_assistant.model_io import config
from cpsa_assistant.model_io.experiments import Experiment
from cpsa_assistant.model_io.specs import PromptSpec, RewardSpec


@pytest.fixture
def agentic_script(monkeypatch):
    monkeypatch.setenv("MDEV_OPENAI_KEY", "offline-test-key")
    return import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")


@pytest.fixture
def example():
    return {
        "input_protocol": "PROTOCOL", "goal": "GOAL",
        "input_message_flow": ["FLOW"], "input_diff_vars": "DIFF",
        "input_goal_not_satisfied": "UNSAT", "input_shape": ShapeState(),
    }


@pytest.mark.parametrize("prompt", [PromptSpec.BASIC, PromptSpec.EFP, PromptSpec.ESG])
def test_supported_prompt_formats(agentic_script, example, prompt):
    experiment = Experiment(model="offline-model", prompt_spec=prompt, database_spec="seeds")
    expected = "[[ ## protocol ## ]]PROTOCOL[[ ## goal ## ]]GOAL"
    if prompt is PromptSpec.ESG:
        expected += (
            "[[ ## message_flow ## ]]['FLOW']"
            "[[ ## diff_vars ## ]]DIFF[[ ## goal_not_satisfied ## ]]UNSAT"
        )

    assert agentic_script.prompt_info(experiment, example) == expected


@pytest.mark.parametrize("prompt", [PromptSpec.BASIC, PromptSpec.EFP, PromptSpec.ESG])
def test_supported_rewards_keep_original_goal(agentic_script, example, prompt, monkeypatch):
    experiment = Experiment(model="offline-model", prompt_spec=prompt, database_spec="seeds")
    state = ProtocolScoringState()
    suggestion = SuggestionState()
    protocol_reward = Mock(return_value=(0.75, state, suggestion))
    suggestion_reward = Mock(return_value=(0.75, state, suggestion))
    analyze = Mock(return_value=GoalState(shapes=[example["input_shape"]]))
    monkeypatch.setattr(agentic_script, "mv_rewards_from_cpsa_diff", protocol_reward)
    monkeypatch.setattr(agentic_script, "mv_rewards_from_llm", suggestion_reward)
    monkeypatch.setattr(agentic_script, "run_and_parse_analysis", analyze)

    result = agentic_script.reward_with_experiment(experiment, example, "[]")

    assert result == (0.75, state, suggestion)
    assert state.defgoal == "GOAL"
    if experiment.reward_spec is RewardSpec.PROTOCOL:
        protocol_reward.assert_called_once_with("PROTOCOL", "[]", example["input_shape"])
        suggestion_reward.assert_not_called()
        analyze.assert_called_once_with("PROTOCOL", "GOAL")
    else:
        suggestion_reward.assert_called_once_with("[]", "PROTOCOL", example["input_shape"])
        protocol_reward.assert_not_called()
        analyze.assert_not_called()


def test_failed_reward_returns_missing_state(agentic_script, example, monkeypatch):
    experiment = Experiment(model="offline-model", prompt_spec="ESG", database_spec="seeds")
    monkeypatch.setattr(agentic_script, "mv_rewards_from_llm", Mock(return_value=(-0.05, None, None)))

    assert agentic_script.reward_with_experiment(experiment, example, "[]") == (-0.05, None, None)


@pytest.mark.parametrize("prompt", [PromptSpec.BASIC, PromptSpec.EFP, PromptSpec.ESG])
def test_checked_candidate_uses_existing_reward_path(agentic_script, example, monkeypatch, prompt):
    from cpsa_assistant.common.state import ModifyProtocol
    import json

    experiment = Experiment(model="offline-model", prompt_spec=prompt, database_spec="seeds")
    reward = Mock(return_value=(0.75, None, None))
    modifications = [ModifyProtocol("init", 0, "(enc n a (pubk b))")]
    diff = Mock(return_value=SuggestionState(protocol_modifications=modifications))
    monkeypatch.setattr(agentic_script, "reward_with_experiment", reward)
    monkeypatch.setattr(agentic_script, "suggestion_from_cpsa_diff", diff)

    assert agentic_script.reward_for_candidate(experiment, example, "candidate") == 0.75

    passed_experiment, passed_example, response = reward.call_args.args
    assert passed_experiment is experiment
    assert passed_example is example
    if prompt is PromptSpec.ESG:
        diff.assert_called_once_with("PROTOCOL", "candidate")
        assert json.loads(response) == [modifications[0].to_dict()]
    else:
        diff.assert_not_called()
        assert response == "[[ ## modify_protocol ## ]]\ncandidate\n[[ ## completed ## ]]"


@pytest.fixture
def configured_agentic_prompts(tmp_path, monkeypatch):
    config_file = tmp_path / "prompts.toml"
    config_file.write_text(
        '[agentic_prompts]\n'
        'AGENT = "custom/agent.txt"\n'
        'BASIC = "custom/basic.txt"\n'
        'EFP = "custom/EFP.txt"\n'
        'ESG = "custom/ESG.txt"\n'
    )
    folder = tmp_path / "custom"
    folder.mkdir()
    (folder / "agent.txt").write_text("COMMON INSTRUCTIONS\n")
    for name in ("basic", "EFP", "ESG"):
        (folder / f"{name}.txt").write_text(f"{name} INSTRUCTIONS")
    monkeypatch.setattr(config, "PROMPT_CONFIG", config_file)
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    return folder


@pytest.mark.parametrize("prompt, filename", [
    (PromptSpec.BASIC, "basic"), (PromptSpec.EFP, "EFP"), (PromptSpec.ESG, "ESG"),
])
def test_loads_configured_agent_and_specific_instructions(
    agentic_script, configured_agentic_prompts, prompt, filename,
):
    experiment = Experiment(model="offline-model", prompt_spec=prompt, database_spec="seeds")
    state = ProtocolScoringState(defprotocol="PROTOCOL", defgoal="GOAL", shapes=[ShapeState()])

    result = agentic_script.extract_prompt_components([state], experiment)

    assert len(result) == 1
    assert result[0]["prompt"] == f"COMMON INSTRUCTIONS\n{filename} INSTRUCTIONS"
    assert result[0]["input_protocol"] == "PROTOCOL"
    assert result[0]["goal"] == "GOAL"


@pytest.mark.parametrize("filename", ["agent.txt", "basic.txt"])
def test_missing_instruction_file_raises_immediately(
    agentic_script, configured_agentic_prompts, filename,
):
    missing = configured_agentic_prompts / filename
    missing.unlink()
    experiment = Experiment(model="offline-model", prompt_spec="BASIC", database_spec="seeds")

    with pytest.raises(FileNotFoundError) as error:
        agentic_script.extract_prompt_components([], experiment)

    assert error.value.filename == str(missing)
