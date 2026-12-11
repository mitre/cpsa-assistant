# © 2026 The MITRE Corporation. All Rights Reserved.

import logging

from cpsa_assistant.common.list_functions import cpsa_to_lst

logger = logging.getLogger(__name__)


def check_goals(orig_cpsa, new_cpsa):
    """Return the minimum modified-shape score against the single original shape."""

    if len(orig_cpsa.shapes) != 1:
        logger.warning("Expected exactly one original CPSA shape; got %s.", len(orig_cpsa.shapes))
        return -1

    if not new_cpsa.shapes:
        return -1  # No resulting shapes means the repair was unsuccessful.

    return min(score_goal(orig_cpsa.shapes[0], shape) for shape in new_cpsa.shapes)

def score_goal(orig_shape, new_shape):
    """Compare unsatisfied goal conditions, ignoring variable bindings."""

    orig_goal = orig_shape.goal_not_satisfied
    new_goal = new_shape.goal_not_satisfied

    if orig_goal != None:
        orig_goal_lst = cpsa_to_lst(f'({orig_goal})')

        orig_goal_lst = [x for x in orig_goal_lst if not (isinstance(x, list) and len(x) == 2)]

    if new_goal != None:
        new_goal_lst = cpsa_to_lst(f'({new_goal})')

        new_goal_lst = [x for x in new_goal_lst if not (isinstance(x, list) and len(x) == 2)]

    if orig_goal == None and new_goal != None:
        return -1  # Worse agreement: new goal not satisfied where original was satisfied
    elif orig_goal == None and new_goal == None:
        return 0  # No change: both goals satisfied
    elif orig_goal != None and new_goal == None:
        return 1  # Improvement: new goal satisfied where original was not satisfied
    elif orig_goal_lst == new_goal_lst:
        return 0  # No change
    else: # determine if different
        orig_set = set(make_hashable(x) for x in orig_goal_lst)
        new_set = set(make_hashable(x) for x in new_goal_lst)

        if new_set == orig_set:
            return 0  # No change

        elif new_set.issubset(orig_set):
            return 1  # Improvement: fewer unsatisfied goals

        elif orig_set.issubset(new_set):
            return -1  # Worse: more unsatisfied goals

        else:
            return -1

def make_hashable(x):
    if isinstance(x, list):
        return tuple(make_hashable(item) for item in x)
    if isinstance(x, dict):
        return tuple(sorted((k, make_hashable(v)) for k, v in x.items()))
    return x
