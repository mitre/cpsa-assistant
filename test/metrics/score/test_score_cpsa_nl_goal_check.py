# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest
from cpsa_assistant.common.state import ShapeState, GoalState
from cpsa_assistant.score.check_suggestion import check_goals

# -------------------------------
# Helper: realistic goal strings
# -------------------------------
GOAL_1 = '(p "init" "b" z-0 b)'
GOAL_2 = '(p "resp" "a" z-1 a)'
GOAL_3 = '(p "other" "c" z-2 c)'

BINDINGS_1 = '(a a) (b b)'
BINDINGS_2 = '(c c) (d d)'


@pytest.mark.parametrize("original_goal", [None, GOAL_1])
def test_no_new_shapes_is_unsuccessful(original_goal):
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=original_goal)])
    new = GoalState(shapes=[])

    assert check_goals(orig, new) == -1


@pytest.mark.parametrize("new_goals", [
    [None, None],
    [None, GOAL_1],
    [GOAL_1, GOAL_1],
    [None, None, None],
])
def test_multiple_new_shapes_improve_when_every_shape_improves(new_goals):
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} {GOAL_2}')])
    new = GoalState(shapes=[ShapeState(goal_not_satisfied=goal) for goal in new_goals])

    assert check_goals(orig, new) == 1


@pytest.mark.parametrize("new_goals,expected", [
    ([None, f'{GOAL_1} {GOAL_2}'], 0),
    ([f'{GOAL_1} {GOAL_2}', None], 0),
    ([GOAL_1, f'{GOAL_1} {GOAL_2}'], 0),
    ([None, GOAL_3], -1),
    ([GOAL_3, None], -1),
    ([GOAL_1, f'{GOAL_1} {GOAL_2} {GOAL_3}'], -1),
])
def test_multiple_modified_shapes_use_lowest_score_regardless_of_order(new_goals, expected):
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} {GOAL_2}')])
    new = GoalState(shapes=[ShapeState(goal_not_satisfied=goal) for goal in new_goals])

    assert check_goals(orig, new) == expected


def test_missing_original_shape_is_unsuccessful():
    assert check_goals(GoalState(shapes=[]), GoalState(shapes=[ShapeState()])) == -1


# -------------------------------
# 1. No change (identical goals)
# -------------------------------
def test_no_change_identical():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} {BINDINGS_1}')])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} {BINDINGS_2}')])

    # bindings differ but should be ignored
    assert check_goals(orig, new) == 0


# -------------------------------
# 2. Original None → New not None (worse)
# -------------------------------
def test_orig_none_new_not_none():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=None)])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} {BINDINGS_1}')])

    assert check_goals(orig, new) == -1


# -------------------------------
# 3. Original not None → New None (improvement)
# -------------------------------
def test_orig_not_none_new_none():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} {BINDINGS_1}')])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied=None)])

    assert check_goals(orig, new) == 1


# -------------------------------
# 4. Both goals satisfied: no change
# -------------------------------
def test_both_none():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=None)])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied=None)])

    assert check_goals(orig, new) == 0


# -------------------------------
# 5. Same goal after filtering bindings
# -------------------------------
def test_same_after_filtering():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} (a a)')])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} (b b)')])

    assert check_goals(orig, new) == 0


# -------------------------------
# 6. New has fewer real goals → improvement
# -------------------------------
def test_fewer_goals_improvement():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} {GOAL_2} (a a)')])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} (b b)')])

    assert check_goals(orig, new) == 1


# -------------------------------
# 7. New has more real goals → worse
# -------------------------------
def test_more_goals_worse():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} (a a)')])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} {GOAL_2} (b b)')])

    assert check_goals(orig, new) == -1


# -------------------------------
# 8. Same number of goals, different content → no change
# -------------------------------
def test_same_length_different_goals():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1} (a a)')])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_2} (b b)')])

    assert check_goals(orig, new) == -1


# -------------------------------
# 9. All content is bindings → empty goals → no change
# -------------------------------
def test_only_bindings():
    orig = GoalState(shapes=[ShapeState(goal_not_satisfied='(a a) (b b)')])
    new  = GoalState(shapes=[ShapeState(goal_not_satisfied='(c c) (d d)')])

    assert check_goals(orig, new) == 0


# -------------------------------
# 10. Multiple original shapes return -1
# -------------------------------
def test_multiple_shapes_assertion():
    orig = GoalState(shapes=[
        ShapeState(goal_not_satisfied=f'{GOAL_1}'),
        ShapeState(goal_not_satisfied=f'{GOAL_2}')
    ])
    new = GoalState(shapes=[ShapeState(goal_not_satisfied=f'{GOAL_1}')])

    assert check_goals(orig, new) == -1
