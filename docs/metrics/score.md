<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Protocol improvement score

Score checks **whether a suggestion further satisfies the original security
goal**. It applies the suggested edits, runs CPSA on the modified protocol with
the original goal, and compares the remaining unsatisfied conditions with those
in the original stored shape.

The original analysis must contain one shape; all modified shapes are evaluated.

## Inputs and evaluation

The score uses the original protocol, original goal, original condensed CPSA
shape, and repair suggestion. The comparison reads the original shape's
`goal_not_satisfied` field; it does not require the expert repair as a reference
answer. Only the modified protocol is reanalyzed for the comparison.

1. Apply the suggestion's message edits to the original protocol.
2. Run CPSA using the unchanged original goal.
3. Require exactly one original shape and at least one modified shape.
4. Compare each modified shape with the original, ignoring variable-binding
   entries such as `(b b)` and `(z 0)` and the order of the conditions.
5. Return the minimum score across the modified shapes.

## Values

Let `U_original` be the original unsatisfied-condition set and `U_modified` the
set for one modified shape. Each modified shape receives the following score:

| Score | Meaning |
| --- | --- |
| `1` | `U_modified` is a proper subset of `U_original`: at least one condition was resolved, with no new unsatisfied conditions. |
| `0` | Both sets are equal, including when both goals are already satisfied. |
| `-1` | The modified analysis has additional or different unsatisfied conditions, or the repair produces no modified shapes. |

Full goal satisfaction is an improvement when the original goal was unsatisfied,
because the modified set is empty. A score of `1` can also represent **partial
improvement**; it does not necessarily mean that every goal condition is satisfied.

For example:

```text
Original: {condition_a, condition_b}
Modified: {condition_a}                  ->  1
Modified: {condition_a, condition_b}     ->  0
Modified: {condition_a, condition_c}     -> -1
Modified: {}                           ->  1
```

## Combining multiple shapes

The original analysis must contain exactly one shape. A modified analysis may
contain one or more shapes. Each shape describes a possible execution, so a
regression in any resulting shape must affect the outcome. The final suggestion
score is the **minimum** of the individual shape scores:

```text
Modified shape scores: [1, 1]     ->  1
Modified shape scores: [1, 0]     ->  0
Modified shape scores: [1, -1]    -> -1
```

There is no averaging across shapes. Every resulting shape must improve for the
suggestion to receive `1`. Zero modified shapes return `-1`. An unsupported
original shape count also returns `-1` in the scoring function; the database
CLI reports such rows and leaves their stored values unchanged.

A missing suggestion returns `-1`. CPSA execution failures that yield no shapes
also return `-1`. Parsing or other exceptions are handled by the calling
evaluator; the database CLI reports failed rows and continues, as described in
the command guide.

## Score and reward

[Reward](reward.qmd) checks the repair strategy and grants partial
credit for appropriate modifications. Score evaluates the resulting protocol's
goal satisfaction. A high reward need not imply an improved score, and an
improved score need not imply full reward. Use both when assessing repairs.

See [database metric commands](README.md) for running the scorer and updating
stored values. The comparison is implemented in
[check_suggestion.py](../../src/cpsa_assistant/score/check_suggestion.py).
