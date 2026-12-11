<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Database overview

The paper starts with expert-prepared seed protocols and expands them in two
ways: payload augmentations vary messages within a protocol, while interleavings
combine the role events of two protocols. Each data point contains a flawed
protocol, a security goal, full and condensed CPSA analyses, and an expert repair
suggestion used to validate the data, following Section 4.1 of the paper.

| Database setting | Contents | Size reported in the paper |
| --- | --- | --- |
| `seeds` | Original expert-prepared data points, including related protocol variants and an additional goal for one protocol. | **15 data points across 14 protocols**, representing eight underlying protocol types. |
| `payload_augs` | Automatically generated message augmentations of the seeds, with the original security goals and remapped repair suggestions. | **95 data points across 87 protocols**; eight instances evaluate an additional goal. |
| `interleavings` | Combined protocols formed by interleaving events from two different source categories, with variables renamed and goal and suggestion references updated. | **588,916 data points across 273,232 protocols**, retained from 612,320 candidates. |

For generated examples, the expert repair must receive both reward and score
of 1 to qualify for the dataset. Generation changes the protocol and can change
its analysis and repair; payload augmentation preserves the goal, while
interleaving also updates references affected by variable renaming and event
positions. See the [payload augmentation](augmentations/README.md)
and [interleaving](interleavings/README.md) guides
to generate more data.

All three SQLite databases use the shared [schema.sql](../../src/cpsa_assistant/database/schema.sql):

- `protocols` stores the CPSA protocol text and its `augmented_from` provenance.
- `queries` stores each protocol's security goals, full CPSA analysis, and
  condensed shapes.
- `suggestions` stores repairs for those goals, their type and rationale, and
  their reward and score.

One protocol can have multiple goals, and one goal can have multiple suggestions.
Database paths are set in the root
[database configuration](../../README.md#database-configuration).

## What is a complete data point?

Following Section 4.1 of the paper, a data point is a tuple
**(p, g, a, a_c, s)**:

| Component | Meaning | Stored fields |
| --- | --- | --- |
| `p` | The flawed protocol, including roles and message traces. | `protocols.defprotocol` |
| `g` | A security goal that `p` does not satisfy according to CPSA. | `queries.defgoal` |
| `a` | The complete CPSA analysis of `(p, g)`. | `queries.cpsa_analysis` |
| `a_c` | Condensed analysis extracted automatically from `a`: the unsatisfied goal, roles present, relevant message flow, and variables that differ across roles. | `queries.shapes` |
| `s` | An expert repair suggestion that modifies `p` to satisfy `g` completely or more closely. Each edit specifies a role, a zero-based message index within its trace, and a replacement message. | `suggestions.modify_protocol` |

Each tuple is unique. A protocol can have multiple goals, and each goal can have
multiple valid repair suggestions. The protocol and goal determine the analyses;
different suggestions for the same protocol and goal give separate data points
that share those analyses.

For example, if protocol `p1` has two goals, `g1` with suggestions `s1` and `s2`,
and `g2` with suggestion `s3`, it contributes three data points:
`(p1, g1, a1, a_c1, s1)`, `(p1, g1, a1, a_c1, s2)`, and
`(p1, g2, a2, a_c2, s3)`.

In SQLite, `queries.protocol_id` links each goal and its analyses to a protocol,
and `suggestions.query_id` links each repair to its goal. Additional metadata
includes protocol names and provenance, goal and repair types, repair rationale,
and validation reward and score. The paper reports that every included expert
suggestion achieves both reward and score of **1**.

## What does the evaluation loader use?

The dataset sizes above are the paper's data-point counts. The evaluation loader
selects suggestions with reward and score both equal to **1**, then creates one
input per eligible protocol–goal pair. Multiple validated suggestions for the
same pair therefore produce a single evaluation input.

The model receives the protocol and goal, plus either the full CPSA analysis
(`BASIC` and `EFP`) or selected condensed shape fields (`ESG`). The stored
reference repair, rationale, reward, and score are not included in the model's
input; the reference repair establishes eligibility. As in the paper's initial
study, evaluation inputs require
exactly one original CPSA shape.

Seeds evaluation uses all eligible examples. For generated datasets, see
[augmentation sampling](augmentations/sampling.md)
and [interleaving sampling](interleavings/sampling.md)
for grouping, selection rules, and changing sample sizes and seeds.
