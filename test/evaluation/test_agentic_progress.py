# © 2026 The MITRE Corporation. All Rights Reserved.

import asyncio
from importlib import import_module
import json
from types import SimpleNamespace
from unittest.mock import Mock
import pytest

from cpsa_assistant.common.state import GoalState, ShapeState


@pytest.mark.parametrize("verbose", [False, True])
def test_runner_messages_and_tool_results_follow_verbosity(monkeypatch, capsys, verbose):
    script = import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")
    progress = script.EvaluationProgress(ShapeState(), "original-goal", verbose=verbose)
    tool = SimpleNamespace(name="analyze_protocol")
    context = SimpleNamespace(tool_call_id="one", tool_arguments='{"protocol_text":"PROTOCOL_DETAILS"}')
    tool_response = SimpleNamespace(output=[
        SimpleNamespace(type="reasoning", content="REASONING_DETAILS"),
        SimpleNamespace(type="function_call", name="analyze_protocol"),
        SimpleNamespace(type="message", content=[SimpleNamespace(text="ASSISTANT_DETAILS")]),
    ])
    final_response = SimpleNamespace(output=[
        SimpleNamespace(type="message", content=[SimpleNamespace(text="FINAL_DETAILS")]),
    ])

    async def run():
        await progress.on_llm_start(None, None, None, [])
        await progress.on_llm_end(None, None, tool_response)
        await progress.on_tool_start(context, None, tool)
        await progress.on_tool_end(context, None, tool, {"success": False, "error": "TOOL_DETAILS"})
        await progress.on_llm_start(None, None, None, [])
        await progress.on_llm_end(None, None, final_response)

    asyncio.run(run())

    output = capsys.readouterr().out
    assert "requested tool calls: analyze_protocol" in output
    assert "Agent iteration 2: returned a final response (no tool calls)" in output
    for marker in ("ASSISTANT_DETAILS", "FINAL_DETAILS", "PROTOCOL_DETAILS", "TOOL_DETAILS"):
        assert (marker in output) is verbose
    assert "REASONING_DETAILS" not in output


def test_candidate_progress_shows_improvement_and_keeps_original_goal(monkeypatch, capsys):
    script = import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")
    original = ShapeState(goal_not_satisfied='(p "resp" "n" z n)')
    worse = ShapeState(goal_not_satisfied='(p "resp" "n" z n) (p "resp" "m" z m)')
    analyze = Mock(side_effect=[GoalState(shapes=[worse]), GoalState(shapes=[ShapeState()])])
    monkeypatch.setattr(script, "run_and_parse_analysis", analyze)
    progress = script.EvaluationProgress(original, "original-goal")
    tool = SimpleNamespace(name="analyze_protocol")
    result = {"success": True, "analysis": "unchanged tool output"}

    async def run():
        for number in (1, 2):
            context = SimpleNamespace(
                tool_call_id=str(number),
                tool_arguments=json.dumps({"protocol_text": f"candidate-{number}", "goal_text": "tool-goal"}),
            )
            await progress.on_llm_start(None, None, None, [])
            await progress.on_tool_start(context, None, tool)
            await progress.on_tool_end(context, None, tool, result)
        progress.print_history()

    asyncio.run(run())

    output = capsys.readouterr().out
    assert "Agent iteration 1" in output
    assert "Agent iteration 2" in output
    assert "candidate score: -1" in output
    assert "candidate score: 1 (change from previous check: +2)" in output
    assert "Candidate score history: check 1: -1 -> check 2: 1" in output
    assert [call.args for call in analyze.call_args_list] == [
        ("candidate-1", "original-goal"), ("candidate-2", "original-goal"),
    ]
    assert result == {"success": True, "analysis": "unchanged tool output"}


def test_identical_candidates_reuse_monitoring_analysis(monkeypatch):
    script = import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")
    original = ShapeState(goal_not_satisfied='(p "resp" "n" z n)')
    analyze = Mock(return_value=GoalState(shapes=[original]))
    monkeypatch.setattr(script, "run_and_parse_analysis", analyze)
    progress = script.EvaluationProgress(original, "original-goal")
    tool = SimpleNamespace(name="analyze_protocol")

    async def run():
        for number in (1, 2):
            context = SimpleNamespace(
                tool_call_id=str(number),
                tool_arguments=json.dumps({"protocol_text": "same-candidate", "goal_text": "original-goal"}),
            )
            await progress.on_tool_start(context, None, tool)
            await progress.on_tool_end(context, None, tool, {"success": True})

    asyncio.run(run())

    analyze.assert_called_once_with("same-candidate", "original-goal")
    assert progress.scores == {1: 0, 2: 0}


def test_failed_cpsa_check_is_visible_without_additional_analysis(monkeypatch, capsys):
    script = import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")
    analyze = Mock()
    monkeypatch.setattr(script, "run_and_parse_analysis", analyze)
    progress = script.EvaluationProgress(ShapeState(), "original-goal")
    context = SimpleNamespace(tool_call_id="failed")
    tool = SimpleNamespace(name="analyze_protocol")

    async def run():
        await progress.on_tool_start(context, None, tool)
        await progress.on_tool_end(context, None, tool, {"success": False, "error": "CPSA failed"})

    asyncio.run(run())

    assert "execution failed; candidate score: -1" in capsys.readouterr().out
    analyze.assert_not_called()


def test_monitoring_failure_does_not_interrupt_tool_result(monkeypatch, capsys):
    script = import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")
    monkeypatch.setattr(script, "run_and_parse_analysis", Mock(side_effect=ValueError("invalid shape output")))
    progress = script.EvaluationProgress(ShapeState(), "original-goal")
    context = SimpleNamespace(tool_call_id="bad-analysis", tool_arguments='{"protocol_text":"candidate"}')
    tool = SimpleNamespace(name="analyze_protocol")

    async def run():
        await progress.on_tool_start(context, None, tool)
        await progress.on_tool_end(context, None, tool, {"success": True})

    asyncio.run(run())

    assert "candidate score unavailable: invalid shape output" in capsys.readouterr().out
    assert progress.scores == {}


def test_last_checked_reward_and_score_are_retained_even_when_worse(monkeypatch):
    script = import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")
    original = ShapeState(goal_not_satisfied='(p "resp" "n" z n)')
    analyze = Mock(side_effect=[GoalState(shapes=[ShapeState()]), GoalState(shapes=[])])
    reward = Mock(side_effect=[1.0, 0.0])
    monkeypatch.setattr(script, "run_and_parse_analysis", analyze)
    progress = script.EvaluationProgress(original, "original-goal", candidate_reward=reward)
    tool = SimpleNamespace(name="analyze_protocol")

    async def run():
        for number in (1, 2):
            context = SimpleNamespace(
                tool_call_id=str(number),
                tool_arguments=json.dumps({"protocol_text": f"candidate-{number}", "goal_text": "original-goal"}),
            )
            await progress.on_tool_start(context, None, tool)
            await progress.on_tool_end(context, None, tool, {"success": True})

    asyncio.run(run())

    assert progress.scores == {1: 1, 2: -1}
    assert progress.rewards == {1: 1.0, 2: 0.0}
    assert progress.last_result() == (0.0, -1)
    assert reward.call_count == 2


def test_failed_cpsa_candidate_keeps_computed_reward_and_negative_score(monkeypatch):
    script = import_module("cpsa_assistant.cli.evaluation.azure.agentic_models")
    analyze = Mock()
    reward = Mock(return_value=0.25)
    monkeypatch.setattr(script, "run_and_parse_analysis", analyze)
    progress = script.EvaluationProgress(ShapeState(), "original-goal", candidate_reward=reward)
    tool = SimpleNamespace(name="analyze_protocol")
    context = SimpleNamespace(tool_call_id="failed", tool_arguments='{"protocol_text":"candidate"}')

    async def run():
        await progress.on_tool_start(context, None, tool)
        await progress.on_tool_end(context, None, tool, {"success": False})

    asyncio.run(run())

    assert progress.last_result() == (0.25, -1)
    analyze.assert_not_called()
    reward.assert_called_once_with("candidate")
