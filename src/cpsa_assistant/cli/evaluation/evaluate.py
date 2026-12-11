# © 2026 The MITRE Corporation. All Rights Reserved.

"""Evaluate repairs using a selected model provider."""

from typing import Annotated

import typer

from cpsa_assistant.cli.evaluation.azure import single_shot as evaluation
from cpsa_assistant.cli.evaluation.providers import Provider, connect, request_options
from cpsa_assistant.model_io.experiments import Experiment


app = typer.Typer()


@app.command()
def evaluate(
    provider: Annotated[Provider, typer.Option(envvar="MODEL_PROVIDER", help="Model service; Azure is the experimental default.")] = Provider.azure,
    model: Annotated[list[str] | None, typer.Option(help="Model ID or Azure deployment; repeat to compare. Defaults to MODELS.")] = None,
    prompt: Annotated[list[str] | None, typer.Option(help="BASIC, EFP, or ESG; repeat to compare. Defaults to PROMPTS.")] = None,
    database: Annotated[list[str] | None, typer.Option(help="seeds, payload_augs, or interleavings; repeat to compare. Defaults to DATABASES.")] = None,
    max_output_tokens: Annotated[int, typer.Option(min=1, help="Maximum output token budget per request.")] = 6200,
    verbose: Annotated[bool, typer.Option(help="Show prompts, responses, and evaluation details.")] = False,
):
    """Run single-shot evaluation with OpenAI, Claude, Azure, or a compatible server."""
    models = evaluation.list_setting("MODELS", model)
    prompts = evaluation.list_setting("PROMPTS", prompt)
    databases = evaluation.list_setting("DATABASES", database)
    evaluation.get_repetitions()
    # Validate all selections before constructing a client or making requests.
    experiments = [
        (model, prompt, database, Experiment(model=model, prompt_spec=prompt, database_spec=database))
        for database in databases for prompt in prompts for model in models
    ]
    results = {
        model: {metric: {db: {} for db in databases} for metric in ("Reward", "Score")}
        for model in models
    }
    sum_tokens = 0
    with connect(provider) as client:
        for model, prompt, database, experiment in experiments:
            reward, score, tokens = evaluation.main(
                experiment, verbose=verbose, client=client,
                request_options=request_options(provider, max_output_tokens),
                provider_label=provider.value,
            )
            sum_tokens += tokens
            results[model]["Reward"][database][prompt] = evaluation.format_value(reward)
            results[model]["Score"][database][prompt] = evaluation.format_value(score)

    if len(databases) == 1:
        print(evaluation.render_single_database_table(models, prompts, databases[0], results))
    else:
        print(evaluation.render_combined_table(models, prompts, databases, results))
    print(f"Total tokens across all experiments: {sum_tokens}")
