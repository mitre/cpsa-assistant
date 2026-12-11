<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# vLLM model evaluation

Evaluate protocol-repair prompts using vLLM models and the released CPSA datasets.
Our open-weight model experiments usually focus on training. For model hosting
and serving instructions, see the
[CPSA open-weight models repository](https://gitlab.mitre.org/cpsa/cpsa-ai/cpsa-ow-models).
This guide covers evaluation against an already hosted model.

## Shared setup

Follow the root README for [dependencies and CPSA](../../../README.md#getting-started),
[database paths](../../../README.md#database-configuration), and
[prompt paths](../../../README.md#prompt-configuration). Run commands below from
your configured workspace.

Commands use `uv` for both installation methods. Run them from the repository
root after cloning, or from your workspace after installing the wheel. `uv run`
selects that directory's `.venv`; manual activation is not required. In each new
terminal, change to the same repository or workspace directory.

## Set up vLLM access

Obtain the server's OpenAI-compatible endpoint, served model name, and API key
(if required). Configure these in your workspace `.env` as shown below.

The evaluator also requires an MLflow tracking server on the client machine.
Start it in another terminal:

```bash
uv run mlflow server --host 127.0.0.1 --port 5003
```

## Configure `.env`

Update your workspace `.env` with these settings. See the root README for
creating that file. Exported environment variables take precedence over `.env`.

```dotenv
LOCAL_CHAT_COMPLETIONS_MODEL=YOUR-MODEL-ID-OR-PATH
LOCAL_OPENAI_ENDPOINT=http://localhost:8000/v1
LOCAL_OPENAI_KEY=EMPTY
PROMPTS=BASIC
DATABASES=seeds
REPETITIONS=1
```

| Setting | Meaning |
| --- | --- |
| `LOCAL_CHAT_COMPLETIONS_MODEL` | Model name exposed by the hosting server. |
| `LOCAL_OPENAI_ENDPOINT` | OpenAI-compatible server URL, including `/v1`; defaults to `http://localhost:8000/v1`. |
| `LOCAL_OPENAI_KEY` | Server API key, if required; defaults to `EMPTY`. |
| `PROMPTS` | Comma-separated prompt names: `BASIC`, `EFP`, `ESG`. |
| `DATABASES` | Comma-separated dataset names: `seeds`, `payload_augs`, `interleavings`. |
| `REPETITIONS` | Positive number of passes over the loaded examples. |

Set `LOCAL_CHAT_COMPLETIONS_MODEL` to match the name exposed by the server and
replace `LOCAL_OPENAI_ENDPOINT` with its URL if hosted elsewhere. A model path
refers to the server's filesystem. Provide prompt and database selections in
`.env` or through the CLI. Without a selection, the prompt defaults to `BASIC`, the
database to `seeds`, and repetitions to `1`.
Whitespace around list entries is ignored; avoid empty entries and trailing commas.

## Run evaluation

Use the selections from `.env`:

```bash
uv run cpsa-assistant vllm
```

Or override individual selections:

```bash
uv run cpsa-assistant vllm \
  --prompt BASIC --database seeds
```

| CLI option | Overrides |
| --- | --- |
| `--prompt` | `PROMPTS` |
| `--database` | `DATABASES` |

Omitted options use the environment or `.env`. The model is always read from
`LOCAL_CHAT_COMPLETIONS_MODEL`; changing it requires hosting that model first.
`--n-runs` overrides `REPETITIONS`; `--mlflow-port` selects the local MLflow port
(default `5003`).

Repeat options to compare multiple selections:

```bash
uv run cpsa-assistant vllm \
  --prompt BASIC --prompt EFP --database seeds
```

You can also supply comma-separated selections in `.env`, such as
`PROMPTS=BASIC,EFP,ESG` and `DATABASES=seeds,payload_augs,interleavings`.
Every selected prompt/database combination is evaluated against the hosted model.
Run with `--help` to list the options and supported prompt and database names.

## Results and logging

The command prints run settings, numbered progress, per-example rewards and scores,
error messages, token usage, experiment summaries, and a final comparison table.
Add `--verbose` to include full prompts, responses, and internal protocol and
suggestion objects. Save the output with:

```bash
uv run cpsa-assistant vllm --verbose > vllm_evaluation.log 2>&1
```

Runs are also logged to MLflow. Requests use temperature `1.0`, up to `6200`
output tokens, and a vLLM-specific minimum of `2000` tokens; configure the
server context window accordingly.
