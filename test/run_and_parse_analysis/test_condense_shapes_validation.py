# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest

from cpsa_assistant.common.state import GoalState
from cpsa_assistant.run_and_parse_analysis.condense_shapes import condense_shapes


@pytest.mark.parametrize("goal_type", ["authentication", "confidentiality"])
@pytest.mark.parametrize("output", [
    "",
    " \n\t",
    '(comment "No skeleton output")',
    '(defskeleton demo (vars (n text))',
])
def test_missing_skeleton_output_is_rejected(tmp_path, goal_type, output):
    shape_file = tmp_path / "shapes.txt"
    shape_file.write_text(output)
    state = GoalState(goal_type=goal_type)

    with pytest.raises(ValueError, match="complete defskeleton block"):
        condense_shapes(state, str(shape_file))

    assert state.goal_satisfied_in_all_shapes is False
    assert state.shapes == []


@pytest.mark.parametrize("goal_type, satisfied", [
    ("authentication", False),
    ("confidentiality", True),
])
def test_valid_output_without_realized_shapes_keeps_goal_semantics(goal_type, satisfied):
    state = GoalState(goal_type=goal_type)
    output = """(defskeleton demo
      (vars (n text))
      (deflistener n)
      (unrealized (0 0)))"""

    condense_shapes(state, output)

    assert state.goal_satisfied_in_all_shapes is satisfied
    assert state.shapes == []
