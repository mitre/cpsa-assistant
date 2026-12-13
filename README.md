---
output-file: index.html
---

<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# AI-Assisted Protocols with CPSA

[Read the documentation](https://mitre.github.io/cpsa-assistant/)

Evaluate protocol repairs with Azure models or vLLM, let an agent use feedback
from the Cryptographic Protocol Shapes Analyzer (CPSA) to revise a repair, and
generate augmented protocol datasets. Shared
metrics measure how a protocol was modified (reward) and whether the suggestion
improved goal satisfaction (score).

**Authors:** Lauren Brandt, Andres Molina-Markham, Paul D. Rowe, and Antonia
Januszewicz — The MITRE Corporation.

## Related repositories

These three repositories accompany *Large Language Models to Improve Cryptographic Protocols*:

| Repository | Contents |
| --- | --- |
| [cpsa-assistant](https://github.com/mitre/cpsa-assistant) | Protocol repair prompts, evaluation, dataset generation, reward, and score. |
| [cpsa-ow-models](https://github.com/mitre/cpsa-ow-models) | GRPO and supervised fine-tuning of open-weight models, with model serving instructions. |
| [cpsa-assistant-data](https://github.com/mitre/cpsa-assistant-data) | SQLite datasets: Seeds, payload augmentations, and interleaving augmentations. |

## Notice

This was produced for the U.S. Government under Basic Contract No.
W56KGU-18-D-0004, and is subject to the Rights in Noncommercial Computer
Software and Noncommercial Computer Software Documentation Clause 252.227-7014
(FEB 2012).

Unless required by applicable law or agreed to in writing, software distributed
under the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.

©2026 The MITRE Corporation. All Rights Reserved. Approved for Public release. Distribution unlimited. Case 26-2464.

Licensed under [Apache 2.0](LICENSE). See [NOTICE](NOTICE) for the government-contract
and MITRE notices.

This project contains content developed by The MITRE Corporation. If this code is used in a deployment or embedded within another
project, it is requested that you send an email to opensource@mitre.org in order
to let us know where this software is being used.

**AI-assisted development:** The researchers developed this software through
iterative implementation, review, and testing. Generative AI tools provided
additional assistance with coding, refactoring, packaging, and documentation.
The researchers directed the development and packaging process and remain
responsible for the software.

## Documentation

Browse the [online documentation](https://mitre.github.io/cpsa-assistant/) for
setup instructions, dataset guides, and experiment commands.

Download the [complete documentation as a PDF](output/pdf/cpsa-assistant-documentation.pdf)
to read or share it without starting the website.

To use the repair prompts with another model, take the
[portable prompt skill](docs/skills/README.md) to your preferred system and
provide your protocol, goal, and CPSA analysis. You do not need to run the
evaluation pipeline to use the skill. To evaluate a model on the released
datasets first, follow the [Azure](docs/evaluation/azure/README.md) or
[vLLM](docs/evaluation/vllm/README.md) guide. To use another service, see
[Choose a different provider](docs/evaluation/README.md) for OpenAI or Claude
API keys and other compatible endpoints.
Azure is the default, matching the experiments. Other providers and models
have not been tested end to end.

| Area | Guides |
| --- | --- |
| Evaluation | [Azure and agentic](docs/evaluation/azure/README.md) · [vLLM](docs/evaluation/vllm/README.md) · [Choose a different provider](docs/evaluation/README.md) |
| Datasets | [Overview](docs/datasets/README.md) · [Augmentations](docs/datasets/augmentations/README.md) · [Interleavings](docs/datasets/interleavings/README.md) |
| Metrics | [Score, reward, and commands](docs/metrics/README.md) |
| Prompt skills | [Export and use the skill](docs/skills/README.md) |
| Additional paper details | [AI techniques](docs/ai_techniques/README.md) · [Experimental results](docs/experimental_results/README.md) |
| Tests | [Run the test suite](docs/tests/README.md) |

### Preview or rebuild locally

From a repository checkout, install [Quarto](https://quarto.org/docs/get-started/) and start the searchable
README site:

```bash
quarto preview --profile docs --port 8001
```

To build without starting a server, run `quarto render --profile docs`.
Generated pages go into `_site/` and are excluded from Git. Add guides to the
render list and sidebar in `_quarto.yml`; existing READMEs remain the source.

To regenerate the PDF from the same pages, install Quarto and a TeX distribution
with XeLaTeX, then run:

```bash
uv run python -m tools.docs.build_pdf
```

## Getting started

Tested on **macOS and Linux**. To evaluate an open-weight model, first set up
and start its vLLM server using the
[cpsa-ow-models instructions](https://github.com/mitre/cpsa-ow-models). Then configure
the server endpoint in `.env` and follow the [vLLM evaluation guide](docs/evaluation/vllm/README.md).

Use Python 3.12 and install [uv](https://docs.astral.sh/uv/). All commands below
use `uv`, whether you install a wheel or clone the repository. Choose either
installation path, then complete the shared configuration.

Scoring requires `cpsa4` and `cpsa4shapes` on your `PATH`.
Follow the [CPSA4 installation instructions](https://github.com/mitre/cpsa#readme)
if needed. `cpsa4graph` is optional for graph generation.

### Option 1: Install a package without cloning

Download the current [cpsa_assistant-0.1.0-py3-none-any.whl](dist/cpsa_assistant-0.1.0-py3-none-any.whl).
Create a separate workspace outside a repository checkout, then install the
wheel into its environment:

```bash
mkdir cpsa-workspace
cd cpsa-workspace
uv venv --python 3.12
uv pip install --python .venv/bin/python /path/to/cpsa_assistant-0.1.0-py3-none-any.whl
uv run cpsa-assistant init
```

This creates `config/`, `prompts/`, and `.env.example`, preserving existing files.
Provide the datasets separately and set their paths as described below. Run
commands from this workspace: `uv run` finds its `.venv` without activation.
In each new terminal, change to this workspace before running commands,
including evaluation and MLflow commands. Do not run `uv sync` for this wheel-only
workspace; dependencies were installed with the wheel.

After configuration:

```bash
uv run cpsa-assistant azure --prompt BASIC --database seeds
uv run cpsa-assistant --help
```

### Option 2: Use a repository checkout

Clone the repository and install its dependencies:

```bash
git clone https://github.com/mitre/cpsa-assistant.git
cd cpsa-assistant
uv sync --python 3.12
```

The checkout already contains `config/`, `prompts/`, and `.env.example`, so
`cpsa-assistant init` is not needed. Use the repository root as your workspace.
This installs the source in editable mode; you do not need to build a wheel.
For development and tests, also run `uv sync --group dev`.

`uv run` selects the repository's environment, so manual activation is not
required for this installation path.

After configuration, use the same command interface through `uv run`:

```bash
uv run cpsa-assistant azure --prompt BASIC --database seeds
```

The workflow guides use `uv run cpsa-assistant ...` for both installation paths.
No manual environment activation is required. Evaluation,
dataset generation, and metric commands are implemented in `src/cpsa_assistant/cli/`.
The `tools/` directory contains
repository utilities for skill generation and package preparation.

Dependencies are defined in `pyproject.toml`; `requirements.txt` installs the
same project from a checkout. The repository and Python distribution are named
`cpsa-assistant`; Python code imports the library as `cpsa_assistant`.
See [local packaging](docs/packaging/README.md) for building and checking a wheel
without publishing it.

## Database configuration

Get the SQLite databases from
[cpsa-assistant-data](https://github.com/mitre/cpsa-assistant-data): Seeds,
payload augmentations, and interleaving augmentations. Both derived datasets
augment the seed protocols. Follow the data repository's README for database
locations; the wheel does not include databases.

To generate additional data yourself, use the
[payload augmentation](docs/datasets/augmentations/README.md) and
[interleaving](docs/datasets/interleavings/README.md) guides.

Set the locations of the databases you want to use in
[config/databases.toml](config/databases.toml):

```toml
[databases]
seeds = "path/to/protocol_seeds.db"
payload_augs = "path/to/protocol_augmentations.db"
interleavings = "path/to/protocol_interleavings.db"
```

Replace the `path/to/` placeholders with your actual database locations.
Only selected databases need to exist. Keep `augmentations` and `interleavings`
in their respective filenames because the example loader uses these names to
choose sampling behavior. Dataset names in experiment settings select these
entries; they are not file paths. Configuration does not create or download data.
For generating additional data, follow the dataset generation guides above.

## Prompt configuration

Set prompt locations in [config/prompts.toml](config/prompts.toml):

```toml
[prompts]
BASIC = "prompts/basic.txt"
EFP = "prompts/EFP.txt"
ESG = "prompts/ESG.txt"

[agentic_prompts]
AGENT = "prompts/agentic/agentic_prompt.txt"
BASIC = "prompts/agentic/basic.txt"
EFP = "prompts/agentic/EFP.txt"
ESG = "prompts/agentic/ESG.txt"
```

Both TOML files accept absolute paths, `~/` paths, and paths relative to the
workspace root. To customize an existing prompt, change its file or configured
path. The agentic evaluator uses both the common `AGENT` instructions and the
selected prompt's instructions.

## Experiment settings

If you do not already have a workspace `.env`, copy the template:

```bash
cp .env.example .env
```

Use the Azure or vLLM guide for the required values and CLI options, or
[choose a different provider](docs/evaluation/README.md). File paths
belong in the TOML files; credentials and experiment defaults belong in `.env`
or exported environment variables. Exported values take precedence over `.env`.
Keep real API keys out of version control.
