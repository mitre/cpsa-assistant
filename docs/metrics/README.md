<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Metric overview

Run these commands from your configured workspace to compute metrics for
suggestions with type `Missing_vars` or `missing_vars` in an existing database.

Commands use `uv` for both installation methods. Run them from the repository
root after cloning, or from your workspace after installing the wheel. `uv run`
selects that directory's `.venv`; manual activation is not required. In each new
terminal, change to the same repository or workspace directory.

**Reward** checks how the protocol was modified, with partial credit for the
intended missing-variable repair strategy. See [missing-variable reward](reward.qmd)
for its inputs, signals, and calculation.

**Score** checks whether applying the suggestion improves satisfaction of the
original security goal. See [protocol improvement score](score.md) for the
comparison rules, shape scope, and interpretation of `-1`, `0`, and `1`.

Compute rewards:

```bash
uv run cpsa-assistant reward \
  --db data/protocol_augmentations.db
```

Compute scores (requires CPSA installed on `PATH`):

If CPSA is not installed, follow the installation instructions in the
[CPSA4 GitHub repository](https://github.com/mitre/cpsa#readme). Ensure `cpsa4`
and `cpsa4shapes` are available on `PATH`. `cpsa4graph` is optional for graph
generation and is not needed to compute scores.

```bash
uv run cpsa-assistant score \
  --db data/protocol_augmentations.db
```

`--db` is required. Both commands update the selected database in place. By
default, they compute only missing (`NULL`) values for their respective metric.
Zero and negative results count as completed values. Rerun a command to resume
missing work, or add `--force` to recompute and replace existing values too.

Every processed
query must have exactly one original condensed CPSA shape stored in the database.
Rows with zero or multiple shapes are reported and left unchanged.
Invalid stored JSON is reported with the suggestion ID and field name; that
row's metric is left unchanged while other rows continue processing.

Use `--help` to view command options.
