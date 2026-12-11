# © 2026 The MITRE Corporation. All Rights Reserved.

import typer
from typing import Annotated
import logging
import os
import asyncio
import json
from dotenv import load_dotenv
from cpsa_assistant.workspace import get_project_root
from agents import Agent, Runner, RunHooks, MaxTurnsExceeded, function_tool, set_default_openai_client, set_default_openai_api, set_tracing_disabled
from openai import AsyncAzureOpenAI
import subprocess
import tempfile
from pathlib import Path

from cpsa_assistant.rewards.missing_variables.rewards import mv_rewards_from_llm, mv_rewards_from_cpsa_diff
from cpsa_assistant.rewards.missing_variables.cpsa_diff import suggestion_from_cpsa_diff
from cpsa_assistant.model_io.parsers import summarize_response
from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_and_parse_analysis
from cpsa_assistant.model_io.specs import RewardSpec, PromptSpec
from cpsa_assistant.model_io.adapter import load_augmentations_training, extract_examples_from_db, load_interleaving_training
from cpsa_assistant.model_io.experiments import Experiment
from cpsa_assistant.model_io.config import get_agentic_agent_prompt_path
from cpsa_assistant.common.state import ProtocolScoringState
from cpsa_assistant.score.check_suggestion import check_goals
from cpsa_assistant.score.generate_cpsa_with_suggestion_and_score import (
    generate_cpsa_with_suggestion_and_score,
)
from typing import TypedDict, NotRequired

load_dotenv(get_project_root() / ".env")

logger = logging.getLogger(__name__)
app = typer.Typer()

def required_setting(name: str) -> str:
    """Read a nonempty environment setting without displaying its value."""
    value = os.getenv(name)
    if not value or not value.strip():
        raise typer.BadParameter(f"Set {name} in .env or your environment.")
    return value.strip()


def configure_client():
    """Configure the agent's Azure client when evaluation starts, not on import."""
    client = AsyncAzureOpenAI(
        azure_endpoint=required_setting("AZURE_OPENAI_ENDPOINT"),
        api_version=required_setting("AZURE_OPENAI_API_VERSION"),
        api_key=required_setting("AZURE_OPENAI_KEY"),
    )
    set_tracing_disabled(True)
    set_default_openai_client(client)
    set_default_openai_api("chat_completions")


class AnalyzeProtocolResult(TypedDict):
    success: bool
    analysis: NotRequired[str]
    error: NotRequired[str]
    returncode: NotRequired[int]

def run_cpsa(protocol_text: str, goal_text: str) -> AnalyzeProtocolResult:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        input_file = tmpdir / "protocol.scm"
        output_file = tmpdir / "analysis.txt"
        logger.debug("Running CPSA with output: %s", output_file)

        input_file.write_text(protocol_text + goal_text)

        try:
            subprocess.run(
                [
                    "cpsa4",
                    "-o",
                    str(output_file),
                    str(input_file),
                ],
                check=True,
            )
        except subprocess.CalledProcessError as e:
            return {
                "success": False,
                "returncode": e.returncode,
                "error": (
                    (e.stderr or "").strip()
                    or (e.stdout or "").strip()
                    or f"CPSA failed with return code {e.returncode}"
                ),
            }
        return {"success": True, "analysis": output_file.read_text() }

@function_tool
def analyze_protocol(protocol_text: str, goal_text: str) -> str:
    """
    Run CPSA on a protocol specification and return the analysis.
    """
    return run_cpsa(protocol_text, goal_text)

DATABASE_LABELS = {
    "seeds": "Seeds",
    "payload_augs": "Payload Augs",
    "interleavings": "Interleavings",
}


class EvaluationProgress(RunHooks):
    """Report agent turns and candidate scores without changing tool feedback."""

    def __init__(self, original_shape, original_goal, *, verbose=False, candidate_reward=None):
        self.original = ProtocolScoringState(shapes=[original_shape])
        self.original_goal = original_goal
        self.iteration = 0
        self.checks = {}
        self.scores = {}
        self.rewards = {}
        self.candidate_reward = candidate_reward
        self.reward_cache = {}
        self.cache = {}
        self.verbose = verbose
        self.total_tokens = 0

    async def on_llm_start(self, context, agent, system_prompt, input_items):
        self.iteration += 1
        print(f"  Agent iteration {self.iteration}: requesting model response", flush=True)

    async def on_llm_end(self, context, agent, response):
        self.total_tokens += getattr(getattr(response, "usage", None), "total_tokens", 0)
        calls = [item for item in response.output if item.type == "function_call"]
        if calls:
            names = ", ".join(item.name for item in calls)
            print(f"  Agent iteration {self.iteration}: requested tool calls: {names}", flush=True)
        else:
            print(f"  Agent iteration {self.iteration}: returned a final response (no tool calls)", flush=True)
        if self.verbose:
            # Display assistant messages, excluding reasoning items from the response.
            for item in response.output:
                if item.type != "message":
                    continue
                for part in item.content:
                    text = getattr(part, "text", None) or getattr(part, "refusal", None)
                    if text:
                        print(f"  Iteration {self.iteration}, assistant output:\n{text}", flush=True)

    async def on_tool_start(self, context, agent, tool):
        if tool.name == "analyze_protocol":
            number = len(self.checks) + 1
            self.checks[context.tool_call_id] = (number, self.iteration)
            print(f"  Iteration {self.iteration}, CPSA check {number}: running", flush=True)
            if self.verbose:
                print(f"  CPSA check {number}, tool arguments:\n{context.tool_arguments}", flush=True)

    async def on_tool_end(self, context, agent, tool, result):
        if tool.name != "analyze_protocol":
            return
        number, iteration = self.checks[context.tool_call_id]
        label = f"  Iteration {iteration}, CPSA check {number}"
        if self.verbose:
            output_text = json.dumps(result, indent=2) if isinstance(result, dict) else str(result)
            print(f"{label}, tool output returned to the agent:\n{output_text}", flush=True)
        try:
            output = json.loads(result) if isinstance(result, str) else result
            if not isinstance(output, dict) or "success" not in output:
                raise ValueError("CPSA tool returned an unexpected result")
            if not output["success"]:
                print(f"{label}: execution failed; candidate score: -1", flush=True)
                self.scores[number] = -1
                await self.record_reward(number, context, label)
                return
            arguments = json.loads(context.tool_arguments)
            protocol = arguments["protocol_text"]
            if protocol not in self.cache:
                # Score against the original goal, independent of the goal sent to the tool.
                analysis = await asyncio.to_thread(
                    run_and_parse_analysis, protocol, self.original_goal,
                )
                self.cache[protocol] = check_goals(self.original, analysis)
            score = self.cache[protocol]
            self.scores[number] = score
            previous = [key for key in self.scores if key < number]
            comparison = ""
            if previous:
                delta = score - self.scores[max(previous)]
                comparison = f" (change from previous check: {delta:+g})"
            print(f"{label}: candidate score: {score}{comparison}", flush=True)
            await self.record_reward(number, context, label)
            if arguments.get("goal_text") != self.original_goal:
                print("    Candidate score uses the original goal, which differs from the tool's goal.", flush=True)
        except Exception as error:
            print(f"{label}: candidate score unavailable: {error}", flush=True)

    async def record_reward(self, number, context, label):
        if self.candidate_reward is None:
            return
        try:
            protocol = json.loads(context.tool_arguments)["protocol_text"]
            if protocol not in self.reward_cache:
                self.reward_cache[protocol] = await asyncio.to_thread(self.candidate_reward, protocol)
            reward = self.reward_cache[protocol]
        except Exception as error:
            # Match the existing final-response reward error handling.
            print(f"{label}: error processing candidate reward: {error}", flush=True)
            reward = -0.05
        self.rewards[number] = reward
        print(f"{label}: candidate reward: {reward}", flush=True)

    def last_result(self):
        checked = self.scores.keys() & self.rewards.keys()
        if not checked:
            return None
        number = max(checked)
        return self.rewards[number], self.scores[number]

    def print_history(self):
        if self.scores:
            history = " -> ".join(f"check {key}: {self.scores[key]}" for key in sorted(self.scores))
            print(f"  Candidate score history: {history}", flush=True)

def extract_prompt_components(examples: list[ProtocolScoringState], experiment: Experiment):
    agent_path = get_agentic_agent_prompt_path()
    logger.debug("Agent prompt path: %s", agent_path)
    system_prompt_1 = agent_path.read_text(encoding='utf-8')
    agentic_prompt = experiment.agentic_prompt_path.read_text(encoding='utf-8')
    logger.debug("Input examples: %s", len(examples))
    formated_examples = []
    for example in examples:
        assert len(example.shapes) == 1, "Expected exactly one shape per example"
        shape = example.shapes[0]
        formated_example = {
            "input_protocol": example.defprotocol,
            "input_message_flow": shape.message_flow,
            "cpsa_analysis": example.cpsa_analysis,
            "goal": example.defgoal,
            "input_diff_vars": str(shape.diff_vars),
            "input_goal_not_satisfied": str(shape.goal_not_satisfied),
            "input_shape": shape,
            "prompt": system_prompt_1 + agentic_prompt
        }
        formated_examples.append(formated_example)

    logger.debug("Formatted examples: %s", len(formated_examples))

    return formated_examples

def format_value(x):
    if x is None:
        return "N/A"
    if isinstance(x, float):
        return f"{x:.3f}".rstrip("0").rstrip(".")
    return str(x)

def prompt_info(experiment: Experiment, e):
    if (experiment.prompt_spec is PromptSpec.BASIC or experiment.prompt_spec is PromptSpec.EFP):
          response = "[[ ## protocol ## ]]" + e["input_protocol"] + "[[ ## goal ## ]]" + e["goal"]
    else:
        response = "[[ ## protocol ## ]]" + e["input_protocol"] +  "[[ ## goal ## ]]" + e["goal"] + "[[ ## message_flow ## ]]" + str(e["input_message_flow"])+ "[[ ## diff_vars ## ]]" + e["input_diff_vars"] + "[[ ## goal_not_satisfied ## ]]"+ e["input_goal_not_satisfied"]

    return response

def reward_with_experiment(experiment: Experiment, question: dict, response: str):
    reward_spec = experiment.reward_spec
    if (reward_spec is RewardSpec.PROTOCOL):
        result, ps, ss = mv_rewards_from_cpsa_diff(question["input_protocol"], summarize_response(response), run_and_parse_analysis(question["input_protocol"],question["goal"]).shapes[0])
    else:
        response = "[[ ## modify_protocol ## ]]\n" + response + "\n[[ ## completed ## ]]"
        result, ps, ss = mv_rewards_from_llm(summarize_response(response), question["input_protocol"], question["input_shape"])


    if ps is not None:
        ps.defgoal = question["goal"]
    return result, ps, ss


def reward_for_candidate(experiment, example, protocol):
    """Evaluate a checked protocol through the existing prompt-specific reward path."""
    if experiment.reward_spec is RewardSpec.PROTOCOL:
        response = f"[[ ## modify_protocol ## ]]\n{protocol}\n[[ ## completed ## ]]"
    else:
        suggestion = suggestion_from_cpsa_diff(example["input_protocol"], protocol)
        response = json.dumps([mod.to_dict() for mod in suggestion.protocol_modifications])
    return reward_with_experiment(experiment, example, response)[0]

def main(experiment: Experiment, *, verbose: bool = False) -> tuple[float | None, float | None]:
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger.setLevel(logging.DEBUG if verbose else logging.WARNING)
    configure_client()

    if ("interleavings" in str(experiment.database_path)):
            examples = load_interleaving_training(experiment.database_path)
    elif ("augmentations" in str(experiment.database_path)):
            examples = load_augmentations_training(experiment.database_path)
    else:
            examples = extract_examples_from_db(experiment.database_path)

    formated_examples = extract_prompt_components(examples,experiment)


    if not formated_examples:
        raise typer.BadParameter("No evaluation examples found.")

    total_rewards = []
    total_scores = []
    total_tokens = []
    evaluations = 0
    turn_limit_runs = 0

    limit_examples = 10000
    try:
        repetitions = int(required_setting("REPETITIONS"))
    except ValueError:
        raise typer.BadParameter("REPETITIONS must be a positive integer.") from None
    if repetitions < 1:
        raise typer.BadParameter("REPETITIONS must be a positive integer.")
    scores_by_example = [[] for _ in formated_examples]
    expected_count = min(limit_examples, repetitions * len(formated_examples))
    print("\nAgentic evaluation")
    print(f"Deployment: {experiment.model}")
    print(f"Database: {experiment.database_path}")
    print(f"Prompt: {experiment.prompt_path}")
    print(f"Examples: {len(formated_examples)} | Repetitions: {repetitions}")
    print(f"Planned evaluations: {expected_count}")
    print("Candidate scores compare with the original protocol; repetitions start independently.")
    for repetition in range(repetitions):
        for index, e in enumerate(formated_examples):
            if limit_examples <= 0:
                break
            limit_examples -= 1
            evaluations += 1
            print(
                f"\nExample {index + 1}/{len(formated_examples)} | "
                f"Repetition {repetition + 1}/{repetitions} | "
                f"Evaluation {evaluations}/{expected_count}", flush=True,
            )
            progress = EvaluationProgress(
                e.get("input_shape"), e.get("goal", ""), verbose=verbose,
                candidate_reward=lambda protocol: reward_for_candidate(experiment, e, protocol),
            )
            #prompt path, from formated examples get the input_protocol

            agent = Agent(
                name="Protocol Fixer",
                instructions= e["prompt"],
                tools=[analyze_protocol],
                model=experiment.model,
            )


            try:
                chat_response = Runner.run_sync(
                    agent,
                    prompt_info(experiment, e),
                    hooks=progress,
                    max_turns=3,
                )
            except MaxTurnsExceeded as error:
                turn_limit_runs += 1
                run_data = getattr(error, "run_data", None)
                usage = getattr(getattr(run_data, "context_wrapper", None), "usage", None)
                run_tokens = usage.total_tokens if usage is not None else (
                    progress.total_tokens if progress.iteration else None
                )
                print(f"  Runner turn limit reached: {error}", flush=True)
                last = progress.last_result()
                if last is None:
                    scores_by_example[index].append(None)
                    total_tokens.append(run_tokens)
                    print("  No checked candidate reward and score available; moving to the next example.", flush=True)
                    continue
                result, score = last
                print("  Keeping the last checked candidate's reward and score.", flush=True)
            else:
                logger.debug("RESPONSE: %s", chat_response)
                response = chat_response.final_output
                logger.debug("RESPONSE: %s", summarize_response(response))
                run_tokens = chat_response.context_wrapper.usage.total_tokens

                try:
                    result, ps, ss = reward_with_experiment(experiment, e, response)
                except Exception as err:
                    print(f"Error processing response: {err}")
                    result = -0.05
                    ps = None
                    ss = None

                try:
                    logger.debug("PS: %s", ps)
                    logger.debug("SS: %s", ss)
                    score = generate_cpsa_with_suggestion_and_score(ps, ss)
                except Exception as error:
                    print(f"Error scoring response: {error}")
                    score = -1

            total_tokens.append(run_tokens)
            total_rewards.append(result)
            total_scores.append(score)

            progress.print_history()
            print(f"  Final reward: {result} | Final score: {score} | Tokens: {run_tokens if run_tokens is not None else 'N/A'}")
            previous = scores_by_example[index]
            if previous and previous[-1] is not None:
                print(f"  Change from previous repetition: {score - previous[-1]:+g}")
            previous.append(score)
            print(f"  Example {index + 1} final scores by repetition: {previous}")

    final_scores = [scores[-1] for scores in scores_by_example if scores and scores[-1] is not None]
    missing_datapoints = sum(bool(scores) and scores[-1] is None for scores in scores_by_example)
    print(f"\nResults ({len(final_scores)} datapoints; {evaluations} evaluations)")
    print(f"Runs reaching the turn limit: {turn_limit_runs}")
    print(f"Datapoints without results in their latest run: {missing_datapoints}")
    avg_reward = sum(total_rewards) / len(total_rewards) if total_rewards else None
    print("Average reward:", avg_reward if avg_reward is not None else "N/A (no recorded rewards)")

    logger.debug("Latest final scores by datapoint: %s", final_scores)
    print("Score summary uses the last final score for each datapoint.")
    avg_score = sum(final_scores) / len(final_scores) if final_scores else None
    num_ones = sum(score == 1 for score in final_scores)
    print(f"Average score: {avg_score if avg_score is not None else 'N/A (no final scores)'}")
    print(f"Score of 1: {num_ones}/{len(final_scores)}")
    if final_scores:
        print(f"Percentage scoring 1: {num_ones / len(final_scores) * 100:.2f}%")
    else:
        print("Percentage scoring 1: N/A (no final scores)")

    known_tokens = [tokens for tokens in total_tokens if tokens is not None]
    print(f"Total tokens{' (known)' if len(known_tokens) != evaluations else ''}: {sum(known_tokens)}")
    if len(known_tokens) == evaluations:
        print(f"Average tokens per evaluation: {sum(known_tokens) / evaluations:.1f}")
    else:
        print(f"Average tokens per evaluation: N/A (usage missing for {evaluations - len(known_tokens)} runs)")
    return(avg_reward,avg_score)

def render_combined_table(model, prompts, databases, results):
    header = ["Model", "Metric"]
    align = [":------", ":------:"]

    for db in databases:
        label = DATABASE_LABELS.get(db, db)
        header.extend([label] + [""] * (len(prompts) - 1))
        align.extend([":--:"] * len(prompts))

    subheader = ["", ""]
    for _ in databases:
        subheader.extend(prompts)

    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(align) + " |",
        "| " + " | ".join(subheader) + " |",
    ]

    reward_row = [model, "Reward"]
    score_row = ["", "Score"]

    for db in databases:
        for prompt in prompts:
            reward_row.append(results[model]["Reward"][db][prompt])

    for db in databases:
        for prompt in prompts:
            score_row.append(results[model]["Score"][db][prompt])

    lines.append("| " + " | ".join(reward_row) + " |")
    lines.append("| " + " | ".join(score_row) + " |")

    return "\n".join(lines)


def render_single_database_table(model, prompts, database, results):
    label = DATABASE_LABELS.get(database, database)

    lines = [
        "| Model | Metric | " + " | ".join([label] + [""] * (len(prompts) - 1)) + " |",
        "| :------ | :------: | " + " | ".join([":--:"] * len(prompts)) + " |",
        "|  |  | " + " | ".join(prompts) + " |",
    ]

    reward_row = [model, "Reward"]
    score_row = ["", "Score"]

    for prompt in prompts:
        reward_row.append(results[model]["Reward"][database][prompt])

    for prompt in prompts:
        score_row.append(results[model]["Score"][database][prompt])

    lines.append("| " + " | ".join(reward_row) + " |")
    lines.append("| " + " | ".join(score_row) + " |")

    return "\n".join(lines)


@app.command()
def evaluate(
    verbose: Annotated[bool, typer.Option(help="Show prompts, responses, and internal evaluation details.")] = False,
    model: Annotated[str | None, typer.Option(help="Azure deployment name. Defaults to MODELS in .env; CODEX_MODEL is a legacy fallback.")] = None,
):
    if model is not None:
        models = [model.strip()]
    else:
        configured = os.getenv("MODELS", "").strip() or os.getenv("CODEX_MODEL", "").strip()
        if not configured:
            raise typer.BadParameter("Set MODELS in .env, provide --model, or use the legacy CODEX_MODEL setting.")
        models = [name.strip() for name in configured.split(",")]
    if not all(models):
        raise typer.BadParameter("Azure deployment names must not be empty.", param_hint="--model / MODELS")
    prompts = os.getenv("PROMPTS").split(",")
    databases = os.getenv("DATABASES").split(",")

    results = {
        name: {
            "Reward": {db: {prompt: "" for prompt in prompts} for db in databases},
            "Score": {db: {prompt: "" for prompt in prompts} for db in databases},
        }
        for name in models
    }

    for database in databases:
        for prompt in prompts:
            for name in models:
                reward, score = main(Experiment(model=name, prompt_spec=prompt, database_spec=database), verbose=verbose)
                results[name]["Reward"][database][prompt] = format_value(reward)
                results[name]["Score"][database][prompt] = format_value(score)

    for name in models:
        if len(databases) == 1:
            print(render_single_database_table(name, prompts, databases[0], results))
        else:
            print(render_combined_table(name, prompts, databases, results))


if __name__ == "__main__":
    app()
