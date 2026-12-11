# © 2026 The MITRE Corporation. All Rights Reserved.

import typer
from typing import Annotated
import logging
import os
from dotenv import load_dotenv
from cpsa_assistant.workspace import get_project_root
from openai import AzureOpenAI

from cpsa_assistant.model_io.adapter import load_test_examples
from cpsa_assistant.model_io.experiments import Experiment
from cpsa_assistant.model_io.experiments import REWARD_FIELDS
from cpsa_assistant.model_io.parsers import extract_goal
from cpsa_assistant.score.generate_cpsa_with_suggestion_and_score import (
    generate_cpsa_with_suggestion_and_score,
)

load_dotenv(get_project_root() / ".env")

logger = logging.getLogger(__name__)
app = typer.Typer()

DATABASE_LABELS = {
    "seeds": "Seeds",
    "payload_augs": "Payload Augs",
    "interleavings": "Interleavings",
}

def required_setting(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise typer.BadParameter(f"Set {name} in your environment or .env file.")
    return value


def list_setting(name: str, overrides: list[str] | None = None) -> list[str]:
    values = (
        [value.strip() for value in overrides]
        if overrides is not None
        else [value.strip() for value in required_setting(name).split(",")]
    )
    if not all(values):
        raise typer.BadParameter(f"{name} must contain comma-separated values without empty entries.")
    return values


def get_repetitions() -> int:
    try:
        repetitions = int(required_setting("REPETITIONS"))
    except ValueError:
        raise typer.BadParameter("REPETITIONS must be a positive integer.") from None
    if repetitions < 1:
        raise typer.BadParameter("REPETITIONS must be a positive integer.")
    return repetitions


def format_value(x):
    if x is None:
        return ""
    if isinstance(x, float):
        return f"{x:.3f}".rstrip("0").rstrip(".")
    return str(x)


def reward_with_experiment(experiment: Experiment, question: str, response: str):
    reward_spec = experiment.reward_spec
    cfg = REWARD_FIELDS[reward_spec]

    kwargs = cfg["args"](question, response)
    out = cfg["function"](**kwargs)

    result, ps, ss = out
    if ps and ss:
        ps.defgoal = extract_goal(question)
    return result, ps, ss

def main(
    experiment: Experiment, *, verbose: bool = False, client=None,
    request_options: dict | None = None, provider_label: str = "Azure",
) -> tuple[float, float, int]:
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger.setLevel(logging.DEBUG if verbose else logging.WARNING)
    repetitions = get_repetitions()
    if client is None:
        client = AzureOpenAI(
            azure_endpoint=required_setting("AZURE_OPENAI_ENDPOINT"),
            api_key=required_setting("AZURE_OPENAI_KEY"),
            api_version=required_setting("AZURE_OPENAI_API_VERSION"),
        )
    print(f"\n{provider_label} prompt evaluation")
    print(f"Model: {experiment.model}")
    print(f"Database: {experiment.database_path}")
    print(f"Prompt: {experiment.prompt_path}")
    print(f"Repetitions: {repetitions}")

    chat_completions_model = experiment.model

    formated_examples = load_test_examples(
        experiment.prompt_path,
        experiment.input_spec,
        experiment.database_path,
        experiment.n,
        experiment.seed,
    )

    if not formated_examples:
        raise typer.BadParameter(f"No evaluation examples found in {experiment.database_path}.")

    total_rewards = []
    total_scores = []
    total_tokens = []

    limit_examples = 10000
    expected_count = min(limit_examples, repetitions * len(formated_examples))
    reward_failures = 0
    scoring_failures = 0
    print(f"Examples per repetition: {len(formated_examples)}")
    print(f"Planned evaluations: {expected_count} (maximum {limit_examples})")

    for repetition in range(repetitions):
        for index, e in enumerate(formated_examples):
            if limit_examples <= 0:
                break
            limit_examples -= 1
            print(
                f"\nEvaluation {len(total_scores) + 1}/{expected_count} "
                f"(repetition {repetition + 1}/{repetitions}, "
                f"example {index + 1}/{len(formated_examples)})"
            )

            chat_response = client.chat.completions.create(
                model=chat_completions_model,
                messages=e["prompt"],
                **(request_options or {}),
            )
            logger.debug("PROMPT: %s", e["prompt"])


            usage = chat_response.usage
            tokens = usage.total_tokens if usage is not None else 0
            total_tokens.append(tokens)

            response = chat_response.choices[0].message.content
            logger.debug("RESPONSE: %s", chat_response)

            question = e["prompt"][1]["content"]

            try:
                if not response or not response.strip():
                    raise ValueError("Model returned no text repair.")
                result, ps, ss = reward_with_experiment(experiment, question, response)
            except Exception as err:
                print(f"Error processing response: {err}")
                reward_failures += 1
                result = -0.05
                ps = None
                ss = None

            try:
                logger.debug("PS: %s", ps)
                logger.debug("SS: %s", ss)
                score = generate_cpsa_with_suggestion_and_score(ps, ss)
            except Exception as err:
                print(f"Error scoring response: {err}")
                scoring_failures += 1
                score = -1

            total_rewards.append(result)
            total_scores.append(score)

            print(f"Reward: {result} | Score: {score} | Tokens: {tokens}")

    print(f"\nResults ({len(total_scores)} evaluations)")
    avg_reward = sum(total_rewards) / len(total_rewards)
    print("Average reward:", avg_reward)

    logger.debug("Scores: %s", total_scores)
    avg_score = sum(total_scores) / len(total_scores)
    num_ones = sum(score == 1 for score in total_scores)
    print(f"Average score: {avg_score}")
    print(f"Score of 1: {num_ones}/{len(total_scores)}")
    print(f"Percentage scoring 1: {num_ones / len(total_scores) * 100:.2f}%")
    print(f"Response-processing errors: {reward_failures}")
    print(f"Scoring exceptions: {scoring_failures}")

    print(f"Total tokens: {sum(total_tokens)}")
    print(f"Average tokens per evaluation: {sum(total_tokens) / len(total_tokens):.1f}")
    return(avg_reward,avg_score,sum(total_tokens))

def render_combined_table(models, prompts, databases, results):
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

    for model in models:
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


def render_single_database_table(models, prompts, database, results):
    label = DATABASE_LABELS.get(database, database)

    lines = [
        "| Model | Metric | " + " | ".join([label] + [""] * (len(prompts) - 1)) + " |",
        "| :------ | :------: | " + " | ".join([":--:"] * len(prompts)) + " |",
        "|  |  | " + " | ".join(prompts) + " |",
    ]

    for model in models:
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
    model: Annotated[list[str] | None, typer.Option(
        "--model", help="Azure deployment name. Repeat for multiple models; defaults to MODELS in .env."
    )] = None,
    prompt: Annotated[list[str] | None, typer.Option(
        "--prompt", help="BASIC, EFP, or ESG. Repeat for multiple prompts; defaults to PROMPTS in .env."
    )] = None,
    database: Annotated[list[str] | None, typer.Option(
        "--database", help="seeds, payload_augs, or interleavings. Repeat for multiple databases; defaults to DATABASES in .env."
    )] = None,
    verbose: Annotated[bool, typer.Option(help="Show prompts, responses, and internal evaluation details.")] = False,
):
    models = list_setting("MODELS", model)
    prompts = list_setting("PROMPTS", prompt)
    databases = list_setting("DATABASES", database)
    get_repetitions()
    for name in ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_KEY", "AZURE_OPENAI_API_VERSION"):
        required_setting(name)

    results = {
        model: {
            "Reward": {db: {prompt: "" for prompt in prompts} for db in databases},
            "Score": {db: {prompt: "" for prompt in prompts} for db in databases},
        }
        for model in models
    }

    sum_tokens = 0
    for database in databases:
        for prompt in prompts:
            for model in models:
                reward,score, tokens = main(Experiment(model=model,prompt_spec=prompt,database_spec=database), verbose=verbose)
                sum_tokens += tokens
                results[model]["Reward"][database][prompt] = format_value(reward)
                results[model]["Score"][database][prompt] = format_value(score)

    if len(databases) == 1:
        print("\n\n")
        print(render_single_database_table(models, prompts, databases[0], results))
    else:
        print("\n\n")
        print(render_combined_table(models, prompts, databases, results))
    print(f"Total tokens across all experiments: {sum_tokens}")


if __name__ == "__main__":
    app()
