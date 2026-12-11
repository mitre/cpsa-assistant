<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Local packaging

The repository builds a `cpsa-assistant` Python distribution with the `cpsa_assistant` import
package and a `cpsa-assistant` command. These steps build files locally; they do
not publish a package or create a release.

## Build

From the repository root:

```bash
uv run python -m tools.packaging.prepare_resources
uv build
```

The first command refreshes the packaged default prompts, prompt configuration,
and `.env.example`. Run it after changing those sources. The database template
uses portable workspace-relative paths rather than machine-specific database
locations. The wheel includes command implementations and SQL schemas. Skills,
skill-generation utilities, datasets, credentials, and tests stay outside the
installed package.

The default installation contains evaluation clients. It does not install the
vLLM serving stack on Linux; the `vllm` command connects to an existing server.
The optional `vllm` dependency extra retains the serving package pins for users
who need them. See the [open-weight models repository](https://gitlab.mitre.org/cpsa/cpsa-ai/cpsa-ow-models)
for hosting and serving setup.

`dist/` contains the wheel and source archive. Distribute these files directly
when ready; no package-index upload is required for installation.

The current wheel is also kept in the repository for installation on other
machines. Rebuild it after code or bundled resource changes before committing
an updated wheel. After pulling the repository, install it into the desired
workspace environment with:

```bash
uv pip install --python .venv/bin/python --reinstall --no-deps /path/to/cpsa_assistant-0.1.0-py3-none-any.whl
```

This replaces the installed package when reusing the same version number. Omit
`--no-deps` on a first installation or when the package dependencies have changed.

## Update an existing installation

From the workspace where you installed the previous wheel, install the new one:

```bash
uv pip install --python .venv/bin/python --reinstall /path/to/new/cpsa_assistant-0.1.0-py3-none-any.whl
uv run cpsa-assistant evaluate --help
```

Replace the path with your new wheel's location. This also works when the
version number has not changed. Your workspace `.env`, configuration, prompts,
and datasets are preserved.

### Update environment settings

Installing a new wheel does not update your existing `.env` or `.env.example`.
Running `cpsa-assistant init` also preserves existing files. To view the new
wheel's environment template, run from the same workspace:

```bash
uv run python -c 'from importlib.resources import files; print(files("cpsa_assistant.resources").joinpath(".env.example").read_text(), end="")'
```

Compare that template with your `.env` and manually add only the settings you
need. Keep your existing credentials and experiment selections; do not replace
them with template placeholders.

For this update, existing `azure`, `agentic`, and `vllm` commands require no new
environment settings. The new `evaluate` command defaults to Azure and uses
the existing Azure credentials, `MODELS`, `PROMPTS`, `DATABASES`, and
`REPETITIONS`. Optionally add `MODEL_PROVIDER=azure` to make the default explicit.

To use another provider, add its settings and select it with `--provider`:

| Provider | Settings to add |
| --- | --- |
| `openai` | `OPENAI_API_KEY` |
| `claude` | `ANTHROPIC_API_KEY`; also `ANTHROPIC_WORKSPACE_ID` for keys not scoped to a workspace. |
| `compatible` | `LOCAL_OPENAI_ENDPOINT`, including `/v1`; `LOCAL_OPENAI_KEY` if required. |

Use `--model` to select that provider's model rather than an existing Azure
deployment in `MODELS`. See [Choose a different provider](../evaluation/README.md)
for complete examples and testing status. Exported environment variables take
precedence over `.env`.

## Install and configure

Install [uv](https://docs.astral.sh/uv/) and create a separate workspace outside
a repository checkout:

```bash
mkdir cpsa-workspace
cd cpsa-workspace
uv venv --python 3.12
uv pip install --python .venv/bin/python /path/to/cpsa_assistant-0.1.0-py3-none-any.whl
uv run cpsa-assistant init
```

Use `uv run` from this directory in every terminal; it finds the workspace's
`.venv` without activation. A wheel-only workspace does not need `uv sync`.

Set `config/databases.toml` to your supplied database files and copy
`.env.example` to `.env` for the model settings. `init` preserves existing files
and does not create or download datasets. Prompts and other relative paths are
resolved from the workspace. Run commands from that directory so both the
configuration and `.venv` are selected consistently.

## Commands

| Command | Workflow |
| --- | --- |
| `uv run cpsa-assistant azure` | Azure single-shot evaluation. |
| `uv run cpsa-assistant agentic` | Azure agentic evaluation. |
| `uv run cpsa-assistant vllm` | Evaluation against a hosted vLLM model. |
| `uv run cpsa-assistant evaluate` | Single-shot evaluation with OpenAI, Claude, Azure, or a compatible endpoint. |
| `uv run cpsa-assistant augmentations` | Generate and validate payload augmentations. |
| `uv run cpsa-assistant interleavings` | Generate interleavings. |
| `uv run cpsa-assistant validate-interleavings` | Run CPSA and metrics on saved interleavings. |
| `uv run cpsa-assistant score` | Populate database scores. |
| `uv run cpsa-assistant reward` | Populate database rewards. |

Append `--help` to any command to see its options. `uv run python -m cpsa_assistant` provides
the same command interface.

Command implementations are in `src/cpsa_assistant/cli/`. Both repository and
wheel users run the same `uv run cpsa-assistant ...` commands. The `tools/` directory contains
only repository utilities for skill generation and package preparation. Skill
export is documented in the [skill guide](../skills/README.md).

CPSA remains an external installation. Follow the
[shared setup](../../README.md#getting-started) and the backend-specific guides
for Azure or vLLM access.
