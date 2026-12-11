<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Interleaving construction

Interleavings expand the Seeds dataset by combining the events of two protocols.
The study produced 612,320 candidate protocol–goal examples. After validation,
588,916 examples across 273,232 distinct protocols were retained; 23,404 candidates
did not meet the score and reward criteria.

## Combine roles and events

Each seed has two roles. For a pair of protocols, there are two ways to match
their roles. For each match, the generator interleaves the events of each matched
role pair while preserving the event order within each source role.

If the roles have `m` and `n` events, there are `C(m+n, m)` possible event orders.
When each protocol's two roles have the same respective lengths, considering
both role matches gives `2 × C(m+n, m)²` combinations. For example:

| Source role lengths | Interleavings |
| --- | --- |
| 2 and 3 events | `2 × C(5, 2)² = 200` |
| 3 and 6 events | `2 × C(9, 3)² = 14,112` |

These counts explain why generation can be expensive even for short protocols.
The study pairs different source categories rather than minor variants of the
same source; [Sampling](sampling.md) lists the nine categories used to group
eligible evaluation examples.

## Rename and remap

Before merging, role variables are renamed to keep the source protocols'
variables separate. The goals and expert suggestions are then updated to use the
new variable and role names, merged protocol name, and event positions.
This includes trace heights and message locations: an event retains its source
meaning even when inserted events change its position in the merged role.

The security property remains the source goal with these references updated.
Goals and suggestions from the source protocols can yield several examples for
one merged protocol.

## Validate separately

Renaming prevents accidental variable sharing but cannot rule out every
cross-protocol interaction. CPSA validation checks the combined protocol and its
remapped repair. Only examples whose expert suggestion has both score and
reward equal to 1 are eligible for evaluation. The generated protocol must still
exhibit the flaw and the repair must improve the goal under the metric rules.

Generation saves protocol text, goals, and suggestions first. A separate
validation command fills the full analysis, condensed shapes, score, and reward.
The split allows these lengthy stages to run separately and resume saved work.

See [Generate and validate](README.md) for commands. The transformations are in
[merge_protocols.py](../../../src/cpsa_assistant/augment_data/interleavings/merge_protocols.py),
[merge_database.py](../../../src/cpsa_assistant/augment_data/interleavings/merge_database.py),
and [mappings.py](../../../src/cpsa_assistant/augment_data/interleavings/mappings.py).
