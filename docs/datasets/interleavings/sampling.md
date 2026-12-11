<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Interleaving sampling

Interleavings use **36 groups**, one for each unordered pair of nine source
categories: `ns`, `paywave`, `blanchet`, `xh`, `hd`, `signal`, `pkinit`,
`skinit_var`, and `ns_hash`. Choosing two different categories gives
`9 × 8 / 2 = 36` pairs. Related seed variants share a category, while the
Needham–Schroeder hash variant has its own category to represent its distinct
CPSA features.

Many interleavings of the same sources are closely related. Evaluation samples
**6 protocol–goal examples per populated pair**, using seed **26**, so pairs
with many generated variants do not dominate. With all 36 groups represented,
this gives the study's **216-query evaluation set**.

The pair is stored in `augmented_from`, derived from the merged CPSA protocol
name. For example, `ns_hash_blanchet` gives `[ns_hash, blanchet]`.
`[blanchet, ns_hash]` belongs to the same group: pair order is ignored.
Pairs outside the nine distinct categories are excluded by the sampler.

Only goals with a stored suggestion whose score and reward are both 1 are
eligible. The current sampler requires at least six eligible examples in each
populated group at the default sample size; it raises an error for smaller
groups. Keep `interleavings` in the database path so evaluation selects pair
sampling. Validate generated data before sampling.

The evaluator calls `load_interleaving_training(database_path,
sample_number=6, seed=26)`. To change the supported categories, update the
sampler in [get_from_database.py](../../../src/cpsa_assistant/database/get_from_database.py)
and [interleaving_provenance.py](../../../src/cpsa_assistant/common/interleaving_provenance.py).

## Change the selection

The evaluation commands use the defaults in
[model_io/adapter.py](../../../src/cpsa_assistant/model_io/adapter.py). Change the helper's
`sample_number` or `seed` defaults to change selection for the evaluators; these
settings currently have no CLI or `.env` options. Changing `Experiment.seed`
alone does not change the bucket sampler's seed.

For a custom Python workflow:

```python
from cpsa_assistant.model_io.adapter import load_interleaving_training
from cpsa_assistant.model_io.config import get_database_path
from cpsa_assistant.model_io.specs import DatabaseSpec

examples = load_interleaving_training(
    get_database_path(DatabaseSpec.INTERLEAVINGS), sample_number=2, seed=42
)
```

Reproducing a selection requires the same seed, database, and input ordering.
Repetitions rerun model evaluation rather than requesting a new sample.
Reported dataset and evaluation sizes describe the study; your counts depend
on the eligible examples in your database.

## Training and evaluation

The study uses the remaining generated examples for training. The repository's
`load_train_examples` helper excludes the selected evaluation examples from the
eligible formatted examples. Use matching sampling settings for both sets.
This is an example-level split: related variants from the same group can appear
in training and evaluation.

For single-shot evaluation, `load_test_examples` also accepts a final cap `n`.
`Experiment.__post_init__` currently sets it to 0, retaining the bucket sample.
Direct calls with `n=0` or `n=2` retain the selection; other values randomly
select that many examples. Agentic evaluation uses the bucket helpers directly.

See [Construction details](construction.md) and [Generate](README.md).
