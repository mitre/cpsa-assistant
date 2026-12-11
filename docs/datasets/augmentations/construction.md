<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Augmentation construction

Payload augmentations expand the Seeds dataset by varying message contents
while preserving the security goal and intended repair strategy. The reported
dataset contains 95 protocol–goal examples across 87 protocols.

## Construct a candidate

The generator adds a payload variable of CPSA type `data` to each role and
identifies corresponding sender and receiver messages. It constructs variants by:

1. Concatenating the payload with a message, for example
   `(enc n (pubk b))` becomes `(cat payload (enc n (pubk b)))`.
2. Inserting the payload inside encrypted plaintext, for example
   `(enc n (pubk b))` becomes `(enc (cat payload n) (pubk b))`.
3. Combining the available changes across message pairs.

The sender and receiver receive corresponding changes. Nested encryptions can
provide additional insertion locations. Nonempty combinations of these choices
produce candidate protocols; different seed structures therefore produce
different numbers of candidates.

## Keep the repair consistent

If an augmentation affects a message in the expert suggestion, the generator
merges the payload augmentation with the suggested repair. The resulting message
contains both the payload and the expert's intended change. Suggestions for
unaffected messages retain their original repair content. Each candidate is
checked against the seed's original security goals.

CPSA produces a fresh analysis and condensed shapes for the augmented protocol.
The remapped suggestion is evaluated with score and reward, and only results
with both values equal to 1 are saved by the generation command. Consequently,
the released examples have validated repairs rather than merely syntactic
message changes.

## Generation settings

The study describes generating up to 10 valid augmentations per seed, stopping
when the available combinations are exhausted. The current CLI instead limits
**candidates processed** with `--aug-goal` (default 9); it does not guarantee that
many passing results. Change this option to explore more candidates. The payload
name is configurable with `--payload`.

See [Generate](README.md) for commands and [Sampling](sampling.md) for the
14 source groups used in evaluation. The implementation is in
[augment.py](../../../src/cpsa_assistant/augment_data/augmentations/augment.py) and
[augment_and_compare.py](../../../src/cpsa_assistant/augment_data/augmentations/augment_and_compare.py).
