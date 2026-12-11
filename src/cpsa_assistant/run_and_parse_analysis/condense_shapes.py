# © 2026 The MITRE Corporation. All Rights Reserved.

"""Condense realized CPSA skeletons into message and goal summaries."""
from cpsa_assistant.common.extract_from_scm import extract_block
import logging
from .utils import split_trace
from ..common.state import GoalState, ShapeState, DiffVar

from cpsa_assistant.common.extract_from_cpsa import extract_role_from_defstrand, extract_vars_info
from cpsa_assistant.common.list_functions import cpsa_to_lst, lst_to_cpsa

logger = logging.getLogger(__name__)


def condense_shapes(state: GoalState, shape_file: str):
    """Append realized shapes from CPSA output text or a file path to the state."""

    # Extract and reorganize analysis blocks
    analysis_blocks = extract_block(shape_file, 'defskeleton')

    if not isinstance(analysis_blocks, list) or not analysis_blocks:
        raise ValueError("CPSA shape output must contain at least one complete defskeleton block.")

    realized_blocks = [block for block in analysis_blocks if '(realized)' in block]

    if not realized_blocks:
        handle_no_shapes(state)
    else:
        for shape in realized_blocks:

            shape_state = ShapeState()

            # Get the roles that must exist
            shape_state.must_exist_roles = get_must_exist_roles(shape)
            # Get the message flow for the shape
            shape_state.message_flow = get_msg_flow(shape, shape_state.must_exist_roles)
            # Get which parameters are different
            shape_state.diff_vars = get_diff_vars(shape, shape_state.must_exist_roles)
            # Get goals not satisfied
            shape_state.goal_not_satisfied = get_goals_not_satisfied(shape)

            state.shapes.append(shape_state)

        if state.goal_type == "authentication":
            state.goal_satisfied_in_all_shapes = all(
                not shape.goal_not_satisfied for shape in state.shapes
            )
        elif state.goal_type == "confidentiality":
            state.goal_satisfied_in_all_shapes = all(
                not shape.goal_not_satisfied for shape in state.shapes

            )

def handle_no_shapes(state):
    """Set goal satisfaction when valid output has no realized skeletons."""
    if state.goal_type == "authentication":
        state.goal_satisfied_in_all_shapes = False
    elif state.goal_type == "confidentiality":
        state.goal_satisfied_in_all_shapes = True

def get_must_exist_roles(shape):
    """Extracts and stores the must exist roles from the defskeleton."""
    roles = []
    defstrands = extract_block(shape, 'defstrand', 'deflistener')
    roles.extend([extract_role_from_defstrand(role) for role in defstrands if extract_role_from_defstrand(role)])

    return roles

def get_msg_flow(shape, roles):
    """Processes message flow for each query."""
    precedes = extract_block(shape, 'precedes')
    traces = extract_block(shape, 'traces')
    if not precedes == 'E' and not traces == 'E':

        assert len(precedes) == 1 and len(traces) == 1, "Only one set of precedes and traces."

        messages = check_precedes(split_trace(traces[0]), precedes[0], roles)

        return messages
    else:
        return None

def check_precedes(arr, precedes_str, roles):
    precedes_str = precedes_str.strip()[9:-1].strip()  # Remove outer parentheses and trace
    # Parse the precedes string to extract pairs of coordinates
    precedes_pairs = precedes_str.replace("(", "").replace(")", "").split()

    # Convert the string into a list of tuples representing the pairs
    precedes_pairs = [((int(a), int(b)), (int(c), int(d))) for a, b, c, d in zip(*[iter(precedes_pairs)]*4)]
    # Rearrange so they are in message order
    precedes_pairs = rearrange_precedes(precedes_pairs)

    message_flow = []
    # Check if the values at the specified coordinates are equal
    for ((a, b), (c, d)) in precedes_pairs:
        # extract message contents
        msg_ab = arr[a][b].strip()[5:-1].strip()
        msg_cd = arr[c][d].strip()[5:-1].strip()

        # encryption tag applies to all cases
        enc_tag = (
            "encrypted message"
            if is_encrypted_message(msg_ab)
            else "not encrypted message"
        )

        hash_tag = (
            "; contains hash"
            if contains_hash(msg_ab)
            else ""
        )

        if msg_ab == msg_cd:
            message_flow.append(
                f"{roles[a]} (message {b}) --> {roles[c]} (message {d}) "
                f"\t:message authenticated; {enc_tag}{hash_tag}"
            )

        elif roles[a] == 'deflistener' or roles[c] == 'deflistener':
            message_flow.append(
                f"{roles[a]} (message {b}) --> {roles[c]} (message {d}) "
                f"\t:secret released; {enc_tag}{hash_tag}"
            )

        else:
            message_flow.append(
                f"{roles[a]} (message {b}) --> {roles[c]} (message {d}) "
                f"\t:message not in agreement, not authenticated; {enc_tag}{hash_tag}. "
                f"{roles[a]} sends {arr[a][b]} but {roles[c]} receives {arr[c][d]}"
            )

    return message_flow

def rearrange_precedes(precedes_list):
    n = len(precedes_list)

    # Perform a bubble-sort-like operation to rearrange based on conditions
    for i in range(n):
        for j in range(n - 1):
            # Get the current pair and the next pair
            ((a1, b1), (c1, d1)), ((a2, b2), (c2, d2)) = precedes_list[j], precedes_list[j + 1]

            # Check the conditions
            if a1 == c2 and d2 < b1:
                # Swap the items
                precedes_list[j], precedes_list[j + 1] = precedes_list[j + 1], precedes_list[j]

    return precedes_list

def is_encrypted_message(msg):
    """
    Returns True iff the CPSA message is an encryption.
    """
    msg = msg.strip()
    return "(enc " in msg

def contains_hash(msg):
    """
    Returns True iff the CPSA message contains a hash.
    """
    msg = msg.strip()
    return "(hash " in msg

def get_diff_vars(shape, must_exist_roles):
    """Calculates differences in variables across roles and stores them in 'diff_vars'."""

    role_vars = get_role_vars(shape)

    #get master role
    master_vars = role_vars[0]

    diff_vars = []

    for i, role_var in enumerate(role_vars):
        role_name = role_var['defrole']
        role_vars_info = role_var['vars_info']

        if i != 0:
            diff_role_vars = DiffVar(role_name)
            for var, val in role_vars_info.items():
                if var in master_vars['vars_info'] and val != master_vars['vars_info'][var]:
                    diff_role_vars.values[var] = val

            if not diff_role_vars.values:
                diff_role_vars.values = ["None"]

            diff_vars.append(diff_role_vars)

    return diff_vars

def get_role_vars(shape) :
    """Extracts defrole and (VAR VAR) information from the query's defskeleton."""
    defstrands = extract_block(shape, 'defstrand')

    role_vars = []

    for defstrand in defstrands:
        defrole = extract_role_from_defstrand(defstrand)
        if defrole:
            vars_info = extract_vars_info(defstrand[defstrand.find(defrole) + len(defrole):].strip())
            role_vars.append({'defrole': defrole, 'vars_info': vars_info})
        else:
            logger.warning("Could not extract a role from CPSA strand: %s", defstrand)

    return role_vars

def get_goals_not_satisfied(shape):
    """Extracts goals not satisfied from the defskeleton."""
    satisfied = extract_block(shape, 'satisfies')

    if satisfied != 'E':
        assert len(satisfied) == 1, "Only one satisfies block."

        goals_not_satisfied = extract_block(satisfied[0], 'no')
        if goals_not_satisfied != 'E':

            assert len(goals_not_satisfied) == 1, "Only one no block."

            goal = cpsa_to_lst(goals_not_satisfied[0])[1:] #remove the outer (no )

            goal = lst_to_cpsa(goal)

            return goal
