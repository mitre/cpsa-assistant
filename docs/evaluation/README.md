<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Choose a different provider

Start with the [Azure](azure/README.md) or [vLLM](vllm/README.md) guide to use
the experiment workflows. If you want a different provider, such as direct
OpenAI or Claude API access, use the general evaluation command described here.

You can take the [portable prompt skill](../skills/README.md) to another model
and use it directly with your own protocol, goal, and CPSA analysis. If you want
to evaluate that model on the released datasets first, use the `evaluate`
command below. It requests repairs and computes reward and score locally.

**Testing status:** The experiments used Azure and the specific open-weight
model setups described in the paper. Other providers and models have not been
tested end to end. The additional provider integrations are available for users
to try; API compatibility and repair quality are not established for every model
or provider. Azure is the default provider because it was used in the experiments.

## Shared setup

Complete the root README's [installation and CPSA setup](../../README.md#getting-started),
[database configuration](../../README.md#database-configuration), and
[prompt configuration](../../README.md#prompt-configuration). Run commands from
your configured repository or wheel workspace. Create a workspace `.env` from
`.env.example` if needed; exported environment variables take precedence.

Choose a provider and set its credentials in `.env`:

| `--provider` | Required settings | Model selection |
| --- | --- | --- |
| `openai` | `OPENAI_API_KEY` | An OpenAI API model ID available to your account. |
| `claude` | `ANTHROPIC_API_KEY` | A Claude API model ID available to your account. |
| `azure` | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_KEY`, `AZURE_OPENAI_API_VERSION` | An Azure deployment name. |
| `compatible` | `LOCAL_OPENAI_ENDPOINT`, including `/v1`; `LOCAL_OPENAI_KEY` if required | The model name exposed by the server. |

For `compatible`, the key defaults to `EMPTY`. Hosting and serving instructions
are in the [CPSA open-weight models repository](https://gitlab.mitre.org/cpsa/cpsa-ai/cpsa-ow-models).
The evaluator requires a server supporting OpenAI Chat Completions with text
messages and text responses.

OpenAI uses the [official OpenAI SDK](https://developers.openai.com/api/reference/python).
Claude uses Anthropic's [OpenAI SDK compatibility layer](https://platform.claude.com/docs/en/cli-sdks-libraries/libraries/openai-sdk).
For a Claude personal or service account key that is not scoped to a workspace,
also set `ANTHROPIC_WORKSPACE_ID`. This integration covers single-shot text
evaluation; the compatibility layer does not expose every native Claude feature.

## Run evaluation

For OpenAI, set:

```dotenv
OPENAI_API_KEY=YOUR-OPENAI-API-KEY
PROMPTS=BASIC
DATABASES=seeds
REPETITIONS=1
```

Then select a model you can access:

```bash
uv run cpsa-assistant evaluate --provider openai --model YOUR-OPENAI-MODEL-ID
```

For Claude, set `ANTHROPIC_API_KEY` instead and run:

```bash
uv run cpsa-assistant evaluate --provider claude --model YOUR-CLAUDE-MODEL-ID
```

Use `--provider azure` with your deployment name, or `--provider compatible`
with the model name exposed by your server. These commands use your provider's
API and consume its quota.

`--provider` defaults to `MODEL_PROVIDER` in the environment or `.env`, then
`azure`. `--model`, `--prompt`, and `--database` override `MODELS`, `PROMPTS`,
and `DATABASES`. Repeat those options to compare multiple selections:

```bash
uv run cpsa-assistant evaluate --provider claude --model YOUR-CLAUDE-MODEL-ID \
  --prompt BASIC --prompt ESG --database seeds
```

Every selected model/prompt/database combination is evaluated. `REPETITIONS`
sets the positive number of passes over each example. The output includes
per-example reward, score, token usage, and a comparison table. If a compatible
server omits token usage, it is counted as zero. Add `--verbose` to show full
prompts, responses, and internal evaluation details.

`--max-output-tokens` sets the output budget per request (default `6200`). The
adapter sends the provider's token-limit parameter and leaves temperature at
the provider default. It does not send vLLM's `min_tokens` option. Model-specific
limits still apply. This command does not require an MLflow server.

## Existing workflows

The existing [Azure](azure/README.md) and [vLLM](vllm/README.md) commands remain
available for reproducing those workflows, including vLLM's MLflow logging and
request settings. The `agentic` command remains Azure-only; `evaluate` performs
single-shot evaluation and does not run the agentic feedback loop.
