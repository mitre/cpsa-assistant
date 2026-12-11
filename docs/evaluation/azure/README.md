<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Azure evaluation

Evaluate protocol-repair prompts using Azure models and the released CPSA datasets.
For direct OpenAI or Claude API keys, see the
[model evaluation guide](../README.md).
There are two ways to use Azure in this project:

| Command | Workflow |
| --- | --- |
| `uv run cpsa-assistant azure` | Single-shot. Requests a repair, then evaluates its reward and score locally. |
| `uv run cpsa-assistant agentic` | Lets an agent call CPSA, inspect feedback, and revise before returning a repair. Evaluates score and reward at each iteration. |

Both use the same Azure endpoint, API key, API version, and deployment settings.

## Shared setup

Follow the root README for [dependencies and CPSA](../../../README.md#getting-started),
[database paths](../../../README.md#database-configuration), and
[prompt paths](../../../README.md#prompt-configuration). Run commands below from
your configured workspace.

Commands use `uv` for both installation methods. Run them from the repository
root after cloning, or from your workspace after installing the wheel. `uv run`
selects that directory's `.venv`; manual activation is not required. In each new
terminal, change to the same repository or workspace directory.

## Set up Azure access

1. Ask your project administrator for access to an existing Azure OpenAI resource,
   or create one with an Azure subscription and the required permissions.
2. Deploy a chat model in that resource and record its **deployment name**.
3. Obtain the resource endpoint and an API key from the resource's Keys and
   Endpoint settings, or ask the administrator to provide them securely.
4. Make sure your machine can reach the resource, including any required VPN or
   private network access.

See Microsoft's [resource and deployment setup guide](https://learn.microsoft.com/en-us/azure/ai-services/openai/how-to/create-resource)
for provisioning and retrieving endpoint/key information.

Set `AZURE_OPENAI_API_VERSION` to a version supported by your resource.
The agentic workflow also requires a deployment supporting function/tool
calls through Chat Completions.

## Configure `.env`

Update your workspace `.env` with these settings. See the root README for
creating that file. Exported environment variables take precedence over `.env`.
```dotenv
AZURE_OPENAI_ENDPOINT=https://YOUR-RESOURCE.openai.azure.com/
AZURE_OPENAI_KEY=YOUR-AZURE-RESOURCE-KEY
AZURE_OPENAI_API_VERSION=YOUR-SUPPORTED-API-VERSION
MODELS=YOUR-DEPLOYMENT-NAME
PROMPTS=BASIC
DATABASES=seeds
REPETITIONS=1
```

| Setting | Meaning |
| --- | --- |
| `AZURE_OPENAI_ENDPOINT` | Azure resource base endpoint. |
| `AZURE_OPENAI_KEY` | API key for the same resource. |
| `AZURE_OPENAI_API_VERSION` | API version supported by the resource. |
| `MODELS` | Comma-separated Azure deployment names. |
| `PROMPTS` | Comma-separated prompt names: `BASIC`, `EFP`, `ESG`. |
| `DATABASES` | Comma-separated dataset names: `seeds`, `payload_augs`, `interleavings`. |
| `REPETITIONS` | Positive number of passes over the loaded examples. |

Set endpoint, key, API version, and `REPETITIONS` in the environment or `.env`.
The single-shot evaluator supports model, prompt, and database CLI overrides.
The agentic evaluator supports `--model`; its prompt and database selections
come from `.env`.
Whitespace around list entries is ignored; avoid empty entries and trailing commas.

## Run single-shot evaluation

Use the selections from `.env`:
```bash
uv run cpsa-assistant azure
```

Or override individual selections:
```bash
uv run cpsa-assistant azure \
  --model YOUR-DEPLOYMENT-NAME --prompt BASIC --database seeds
```

| CLI option | Overrides |
| --- | --- |
| `--model` | `MODELS` |
| `--prompt` | `PROMPTS` |
| `--database` | `DATABASES` |

Omitted options use the environment or `.env`. Credentials, API version, and `REPETITIONS` remain environment settings.

Repeat options to compare multiple selections:
```bash
uv run cpsa-assistant azure \
  --model YOUR-DEPLOYMENT-NAME --prompt BASIC --prompt EFP --database seeds
```

You can also supply comma-separated selections in `.env`, such as
`PROMPTS=BASIC,EFP,ESG` and `DATABASES=seeds,payload_augs,interleavings`.
Every selected model/prompt/database combination is evaluated.
Run with `--help` to list the options and supported prompt and database names.

## Single-shot evaluation output

The command prints run settings, numbered progress, per-example rewards and scores,
error messages, token usage, experiment summaries, and a final comparison table.
Add `--verbose` to include full prompts, responses, and internal protocol and
suggestion objects. Save the output with:
```bash
uv run cpsa-assistant azure --verbose > azure_evaluation.log 2>&1
```

Requests consume your Azure resource quota and incur usage charges.

## Run agentic evaluation

For the agentic workflow, a **repetition** is a fresh attempt at the same dataset
example, starting from the original protocol with a new conversation.
`REPETITIONS` does not control how many times the agent can call CPSA within an
attempt.

Use the same `.env` settings above. Agent instructions are configured in the
`agentic_prompts` section of `config/prompts.toml`; see the
[root prompt setup](../../../README.md#prompt-configuration).

Run from the repository root:

```bash
uv run cpsa-assistant agentic
```

Use `--model YOUR-DEPLOYMENT-NAME` to override `MODELS`. Multiple deployments in
`MODELS` are evaluated separately. Prompts and datasets use `PROMPTS` and `DATABASES`.
Both commands support `--help` without credentials.

## Model behavior

In our observed runs, GPT-4.1 sometimes returned a final repair without calling
CPSA, while GPT-5.4 more consistently called CPSA, inspected the results, and
revised the protocol. Some older models may follow these agentic tool-use
instructions less consistently. This is an observation from these experiments,
not a general limitation of GPT-4.1.

Tool use is model-directed: the runner permits additional interactions but stops
when the model returns a final answer. Check the iteration and CPSA-call output
to confirm that the selected deployment is using the intended feedback loop.

## Agentic progress and scores

To see the runner's assistant messages, tool arguments, and CPSA results as each
iteration completes, use:

```bash
uv run cpsa-assistant agentic --verbose
```

Without `--verbose`, each iteration still reports whether the model requested
tool calls or returned a final response. Tool results are fed back within the
same runner call. `REPETITIONS` remains a separate count of independent runs.

The output identifies the example, repetition, and each agent iteration (one
model request). CPSA tool calls are numbered within that example's run:

```text
Example 1/6 | Repetition 1/2 | Evaluation 1/12
  Agent iteration 1: requesting model response
  Iteration 1, CPSA check 1: running
  Iteration 1, CPSA check 1: candidate score: -1
  Agent iteration 2: requesting model response
  Iteration 2, CPSA check 2: running
  Iteration 2, CPSA check 2: candidate score: 1 (change from previous check: +2)
  Candidate score history: check 1: -1 -> check 2: 1
  Final reward: 0.75 | Final score: 1 | Tokens: 1200
```

Candidate scores use the existing scoring rules against the original example's
goal, requiring one original shape and taking the minimum over modified shapes. Candidate rewards use the same
prompt-specific reward functions as the final response. Monitoring runs
additional local CPSA analysis. Metrics are printed for inspection and are not sent
to the model.
