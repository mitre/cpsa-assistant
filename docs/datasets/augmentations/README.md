<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Augmentations generation

Generate additional protocol variants from the released seeds by adding payloads
to protocol messages. No Azure or vLLM credentials are needed.

## Setup

Complete the [shared project setup](../../../README.md#getting-started) and
[database configuration](../../../README.md#database-configuration). Generation uses
the configured `seeds` database unless `--db-in` is supplied, and selects seed
suggestions with reward and score both equal to `1`.

Payload generation requires `cpsa4` and `cpsa4shapes` on `PATH`. If needed, follow
the [CPSA4 installation instructions](https://github.com/mitre/cpsa#readme).
Run commands from your configured workspace.

Commands use `uv` for both installation methods. Run them from the repository
root after cloning, or from your workspace after installing the wheel. `uv run`
selects that directory's `.venv`; manual activation is not required. In each new
terminal, change to the same repository or workspace directory.

## Generate and validate

```bash
uv run cpsa-assistant augmentations \
  --db-out data/protocol_augmentations.db
```

This generates candidates, runs CPSA, and saves passing augmentations with their
updated goals, suggestions, full analysis, condensed shapes, reward, and score.
Only results with reward and score both equal to `1` are saved.

| Option | Meaning |
| --- | --- |
| `--db-out PATH` | Required output database path. |
| `--db-in PATH` | Override the configured seeds database. |
| `--aug-goal NUMBER` | Candidates to process per seed protocol; default `9`. The number of passing results may be lower. |
| `--payload NAME` | Payload variable to insert; default `payload`. |

The output database and parent directories are created automatically. Input and
output must be different files. Existing output data is preserved; rerun an
interrupted command to resume pending results without repeating completed work.

Within this evaluation scope, a suggested repair that causes CPSA to fail or
omit the expected analysis is considered unsuccessful and is not accepted.

## Use the generated data

Set `payload_augs` in `config/databases.toml` to the generated database. Keep
`augmentations` in its filename for the current evaluation loader.

Add `--help` for all command options or `--verbose` for diagnostic logging.
For combining seed protocols instead of adding payloads, see
[interleaving generation and validation](../interleavings/README.md).

See [Construction details](construction.md) for how candidates are made and
[Sampling](sampling.md) for selecting evaluation examples.
