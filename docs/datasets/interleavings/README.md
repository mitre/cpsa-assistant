<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Interleaving generation and validation

Generate new protocols by interleaving compatible seed protocols and updating
their goals and repair suggestions. No Azure or vLLM credentials are needed.

Generation and validation are separate because both can take a long time.
Save the generated protocols first, then run CPSA validation later or in batches.

## Setup

Complete the [shared project setup](../../../README.md#getting-started) and
[database configuration](../../../README.md#database-configuration). Generation uses
the configured `seeds` database unless `--db-in` is supplied. At least two seed
protocols with eligible suggestions are required; input suggestions must have
reward and score both equal to `1`.

Validation requires `cpsa4` and `cpsa4shapes` on `PATH`. If needed, follow the
[CPSA4 installation instructions](https://github.com/mitre/cpsa#readme).
Run commands from your configured workspace.

Commands use `uv` for both installation methods. Run them from the repository
root after cloning, or from your workspace after installing the wheel. `uv run`
selects that directory's `.venv`; manual activation is not required. In each new
terminal, change to the same repository or workspace directory.

## 1. Generate

```bash
uv run cpsa-assistant interleavings \
  --db-out data/protocol_interleavings.db
```

This combines compatible seed protocols and saves the updated goals and
suggestions. It creates the output database if needed and does not run CPSA.
Input and output must be different files. Existing output data is preserved.

| Option | Meaning |
| --- | --- |
| `--db-out PATH` | Required output database path. |
| `--db-in PATH` | Override the configured seeds database. |
| `--max-pairs NUMBER` | Limit the number of seed pairs; all are processed by default. |
| `--max-interleavings NUMBER` | Limit saved variants per pair; all are processed by default. |

For a smaller run, add `--max-pairs 1 --max-interleavings 10`. Limits reduce saved
output; enumerating a large pair can still take significant time and memory.

Sampling uses nine categories: `ns`, `paywave`, `blanchet`, `xh`, `hd`, `signal`,
`pkinit`, `skinit_var`, and `ns_hash`. The merged CPSA protocol name determines
`augmented_from`: `ns_hash_blanchet`, for example, gives `[ns_hash, blanchet]`.
Pair order is ignored when sampling. Names that do not match two distinct
allowed categories have no bucket key.

## 2. Validate

```bash
uv run cpsa-assistant validate-interleavings \
  --db data/protocol_interleavings.db
```

This updates the same database with full CPSA analysis, condensed shapes, reward,
and score. Results are saved as validation progresses. Rerunning the command
skips completed results and resumes pending work.

| Option | Meaning |
| --- | --- |
| `--db PATH` | Database to validate; defaults to the configured `interleavings` path. |
| `--limit NUMBER` | Number of suggestions to attempt in this batch, for example `100`. |
| `--force` | Recompute completed results. |

Within this evaluation scope, a suggested repair that causes CPSA to fail or
omit the expected analysis is considered unsuccessful.

## Use the generated data

Set `interleavings` in `config/databases.toml` to the generated database. Keep
`interleavings` in its filename for the current evaluation loader. Evaluation
selects suggestions with reward and score both equal to `1`, so validate the
generated interleavings before using them.

Add `--help` to either command for all options or `--verbose` for diagnostic
logging. For payload-based variants, see
[payload augmentation generation](../augmentations/README.md).

See [Construction details](construction.md) for how candidates are made and
[Sampling](sampling.md) for selecting evaluation examples.
