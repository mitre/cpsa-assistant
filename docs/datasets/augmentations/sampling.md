<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Augmentation sampling

Augmentations use **14 groups**, one for each of the seed protocols.
The exact `augmented_from` value identifies the source seed protocol; generated
variants of the same seed belong to the same group.

Some seeds produce more valid augmentations than others. To limit their
influence while representing every source, evaluation randomly selects up to
**4 protocol–goal examples per group**, using seed **26**. Smaller groups
contribute every eligible example. Three sources in the study had only one
valid augmentation each; these were included in evaluation. The resulting
evaluation set contains **47 examples** from the 95-example dataset.

Only goals with a stored suggestion whose score and reward are both 1 are
eligible. Each goal counts as an example, so one protocol can contribute more
than one example. Keep `augmentations` in the database path: the evaluator
currently uses that substring to select this sampling behavior.

The evaluator calls `load_augmentations_training(database_path,
sample_number=4, seed=26)`. The lower-level augmentation sampler has a different
default count; the adapter's default of 4 controls evaluation.

## Change the selection

The evaluation commands use the defaults in
[model_io/adapter.py](../../../src/cpsa_assistant/model_io/adapter.py). Change the helper's
`sample_number` or `seed` defaults to change selection for the evaluators; these
settings currently have no CLI or `.env` options. Changing `Experiment.seed`
alone does not change the bucket sampler's seed.

For a custom Python workflow:

```python
from cpsa_assistant.model_io.adapter import load_augmentations_training
from cpsa_assistant.model_io.config import get_database_path
from cpsa_assistant.model_io.specs import DatabaseSpec

examples = load_augmentations_training(
    get_database_path(DatabaseSpec.AUGMENTATIONS), sample_number=2, seed=42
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
