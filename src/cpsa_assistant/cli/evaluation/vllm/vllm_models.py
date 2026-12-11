# © 2026 The MITRE Corporation. All Rights Reserved.

import logging
import os
import typer
from typing import Annotated
from openai import OpenAI
from dotenv import load_dotenv
from cpsa_assistant.workspace import get_project_root
from datetime import datetime

from cpsa_assistant.model_io.specs import *
from cpsa_assistant.model_io.experiments import Experiment
import mlflow
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

load_dotenv(get_project_root() / ".env")

logger = logging.getLogger(__name__)


app = typer.Typer()


from cpsa_assistant.model_io.parsers import summarize_response
from cpsa_assistant.model_io.adapter import load_test_examples
from cpsa_assistant.score.generate_cpsa_with_suggestion_and_score import (
    generate_cpsa_with_suggestion_and_score,
)

def setup_local_client(local_endpoint: str, local_key: str):
    client = OpenAI(
        api_key=local_key,
        base_url=local_endpoint,
    )

    return client

def reward_with_experiment(experiment: Experiment, question: str, response: str):
    reward_spec = experiment.reward_spec
    cfg = REWARD_FIELDS[reward_spec]

    kwargs = cfg["args"](question, response)
    out = cfg["function"](**kwargs)

    result, ps, ss = out
    if ps is not None and ss is not None:
        ps.defgoal = extract_goal(question)
    return result, ps, ss

def main(experiment_info: Experiment, *, mlflow_port: int, n_runs: int, verbose: bool = False):
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger.setLevel(logging.DEBUG if verbose else logging.WARNING)
    chat_completions_model = experiment_info.model
    date_time_string = datetime.now().strftime("%m-%d-%Y-%H-%M-%S")
    experiment_name = f"AICPSA-GRPO-Eval"
    client =MlflowClient(tracking_uri=f"http://localhost:{mlflow_port}")
    mlflow.set_tracking_uri(f"http://localhost:{mlflow_port}")

    try:
        # Try to create the experiment; this will fail if it already exists
        experiment_id = client.create_experiment(name=experiment_name)
    except MlflowException:
        # If the experiment already exists, set it as the active one
        experiment = mlflow.set_experiment(experiment_name)
        experiment_id = experiment.experiment_id

    run_name = f"AICPSA-GRPO-Eval-{date_time_string}"

    openai_api_base = os.getenv("LOCAL_OPENAI_ENDPOINT", "http://localhost:8000/v1")
    openai_api_key = os.getenv("LOCAL_OPENAI_KEY", "EMPTY")
    client = setup_local_client(openai_api_base, openai_api_key)


    limit_examples = 10000
    total_rewards = []
    total_tokens = []
    total_scores = []

    formated_examples = load_test_examples(
        experiment_info.prompt_path,
        experiment_info.input_spec,
        experiment_info.database_path,
        experiment_info.n,
        experiment_info.seed,
    )


    if not formated_examples:
        raise typer.BadParameter(f"No evaluation examples found in {experiment_info.database_path}.")

    expected_count = min(limit_examples, n_runs * len(formated_examples))
    reward_failures = 0
    scoring_failures = 0
    print("\nvLLM model evaluation")
    print(f"Endpoint: {openai_api_base}")
    print(f"Model: {chat_completions_model}")
    print(f"Database: {experiment_info.database_path}")
    print(f"Prompt: {experiment_info.prompt_path}")
    print(f"Repetitions: {n_runs}")
    print(f"Examples per repetition: {len(formated_examples)}")
    print(f"Planned evaluations: {expected_count} (maximum {limit_examples})")
    print(f"MLflow: http://localhost:{mlflow_port}")

    indexed_rewards = []
    for _ in range(len(formated_examples)):
        indexed_rewards.append([])

    with mlflow.start_run(experiment_id=experiment_id, run_name=run_name):
        mlflow.log_param("chat_completions_model", experiment_info.model)
        mlflow.log_param("skip_j_examples", experiment_info.n)
        mlflow.log_param("database_path", experiment_info.database_path)

        for j in range(n_runs):
            for index, value in enumerate(formated_examples):
                e = value
                if limit_examples > 0:
                    limit_examples -= 1
                    print(
                        f"\nEvaluation {len(total_scores) + 1}/{expected_count} "
                        f"(repetition {j + 1}/{n_runs}, "
                        f"example {index + 1}/{len(formated_examples)})"
                    )
                    chat_response = client.chat.completions.create(
                    model = chat_completions_model,
                    messages = e["prompt"],
                    temperature = 1.0,
                    max_tokens=6200,
                    extra_body={"min_tokens": 2000}
                    )
                    logger.debug("PROMPT: %s", e["prompt"])
                    usage = chat_response.usage
                    total_tokens.append(usage.total_tokens)

                    response = chat_response.choices[0].message.content
                    logger.debug("RESPONSE: %s", chat_response)
                    try:
                        summarize_response(response)

                        question = e["prompt"][1]["content"]


                        result, ps, ss = reward_with_experiment(experiment_info, question, response)
                    except Exception as e:
                        print(f"Error processing response: {e}")
                        reward_failures += 1
                        result = -0.05
                        ps = ss = None
                    total_rewards.append(result)
                    indexed_rewards[index].append(result)
                    mlflow.log_metric(f"protocol_{index}", result, step=j)
                    try:
                        logger.debug("PS: %s", ps)
                        logger.debug("SS: %s", ss)
                        score = generate_cpsa_with_suggestion_and_score(ps, ss)
                    except Exception as err:
                        print(f"Error scoring response: {err}")
                        scoring_failures += 1
                        score = -1
                    total_scores.append(score)
                    print(f"Reward: {result} | Score: {score} | Tokens: {usage.total_tokens}")

        print(f"\nResults ({len(total_scores)} evaluations)")
        logger.debug("Rewards: %s", total_rewards)
        avg_reward = sum(total_rewards) / len(total_rewards)
        print("Average reward:", avg_reward)
        logger.debug("Scores: %s", total_scores)
        avg_score = sum(total_scores) / len(total_scores)
        print("Average score:", avg_score)
        num_ones = sum(score == 1 for score in total_scores)
        print(f"Score of 1: {num_ones}/{len(total_scores)}")
        print(f"Percentage scoring 1: {num_ones / len(total_scores) * 100:.2f}%")
        print(f"Response-processing errors: {reward_failures}")
        print(f"Scoring exceptions: {scoring_failures}")
        print(f"Total tokens: {sum(total_tokens)}")
        print(f"Average tokens per evaluation: {sum(total_tokens) / len(total_tokens):.1f}")
        mlflow.log_param("Average_reward", sum(total_rewards)/len(total_rewards))
        mlflow.log_param("Indexed_rewards", indexed_rewards)

    return avg_reward, avg_score, sum(total_tokens)


def selected_values(overrides: list[str] | None, name: str, default: str = "") -> list[str]:
    values = overrides if overrides is not None else os.getenv(name, default).split(",")
    values = [value.strip() for value in values]
    if not all(values):
        raise typer.BadParameter(f"Set {name} in .env or provide its CLI option; empty entries are not allowed.")
    return values


@app.command()
def evaluate(
    prompt: Annotated[list[str] | None, typer.Option(
        help="BASIC, EFP, or ESG. Repeat for multiple prompts; defaults to PROMPTS in .env, or BASIC.",
    )] = None,
    database: Annotated[list[str] | None, typer.Option(
        help="seeds, payload_augs, or interleavings. Repeat for multiple databases; defaults to DATABASES in .env, or seeds.",
    )] = None,
    n_runs: Annotated[int | None, typer.Option(
        help="Positive number of passes per experiment; defaults to REPETITIONS in .env, or 1.",
    )] = None,
    mlflow_port: Annotated[int, typer.Option(min=1, max=65535, help="Local MLflow tracking server port.")] = 5003,
    verbose: Annotated[bool, typer.Option(help="Show prompts, responses, and internal evaluation details.")] = False,
):
    model_name = os.getenv("LOCAL_CHAT_COMPLETIONS_MODEL", "").strip()
    if not model_name or "," in model_name:
        raise typer.BadParameter("Set LOCAL_CHAT_COMPLETIONS_MODEL to a single hosted model ID or path in .env.")
    prompts = selected_values(prompt, "PROMPTS", "BASIC")
    databases = selected_values(database, "DATABASES", "seeds")
    if n_runs is None:
        try:
            n_runs = int(os.getenv("REPETITIONS", "1"))
        except ValueError:
            raise typer.BadParameter("REPETITIONS must be a positive integer.") from None
    if n_runs < 1:
        raise typer.BadParameter("--n-runs / REPETITIONS must be a positive integer.")
    for name in ("LOCAL_OPENAI_ENDPOINT", "LOCAL_OPENAI_KEY"):
        value = os.getenv(name)
        if value is not None and not value.strip():
            raise typer.BadParameter(f"{name} must not be blank.")

    results = []
    for database_name in databases:
        for prompt_name in prompts:
            experiment = Experiment(model=model_name, prompt_spec=prompt_name, database_spec=database_name)
            reward, score, tokens = main(
                experiment, mlflow_port=mlflow_port, n_runs=n_runs, verbose=verbose,
            )
            results.append((model_name, prompt_name, database_name, reward, score, tokens))

    print("\n| Model | Prompt | Database | Reward | Score | Tokens |")
    print("| --- | --- | --- | --- | --- | --- |")
    for model_name, prompt_name, database_name, reward, score, tokens in results:
        print(f"| {model_name} | {prompt_name} | {database_name} | {reward:.3f} | {score:.3f} | {tokens} |")
    print(f"Total tokens across all experiments: {sum(row[5] for row in results)}")


if __name__ == "__main__":
    app()
