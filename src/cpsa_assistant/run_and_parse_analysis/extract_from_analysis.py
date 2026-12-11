# © 2026 The MITRE Corporation. All Rights Reserved.

"""Extract query roles, assumptions, and listener information from a goal."""


from cpsa_assistant.common.extract_from_scm import extract_block
from ..common.state import GoalState
from cpsa_assistant.common.list_functions import cpsa_to_lst, lst_to_cpsa

def extract_info_from_analysis(gs: GoalState):
    """Populate query metadata and goal type on the supplied goal state."""
    # Get information from the query
    extract_from_query(gs)
    extract_listener(gs)

def extract_from_query(gs: GoalState):
    """Extract roles and assumptions from the goal hypothesis."""
    defgoal = gs.defgoal
    hypothesis_conclusion = extract_block(defgoal, 'implies')

    assert len(hypothesis_conclusion) == 1, "Expected exactly one implies block in defgoal."
    hypothesis_conclusion = cpsa_to_lst(hypothesis_conclusion[0])

    assert len(hypothesis_conclusion) == 3, "Expected implies block to have exactly three parts."

    hypothesis = hypothesis_conclusion[1]

    extract_query_strand(gs, hypothesis)
    extract_query_assumptions(gs, hypothesis)


def extract_query_strand(gs, hypothesis) -> None:
    """Store the distinct named roles referenced in the hypothesis."""
    roles = []
    for item in hypothesis:
        if isinstance(item, list) and item:
            if item[0] == 'p':
                # Grab the second element (role), strip quotes if needed
                role = item[1].strip('"')
                if role not in roles and role != "":
                    roles.append(role)
    gs.query_roles = roles

def extract_query_assumptions(gs, hypothesis) -> None:
    """Store non-compromise and unique-origination assumptions."""
    assumptions = []
    for item in hypothesis:
        if isinstance(item, list) and item:
            if item[0] == 'non' or item[0] == 'uniq':
                # Preserve the assumption as a CPSA expression.
                assumption = '(' + lst_to_cpsa(item) + ')'
                assumptions.append(assumption)
    gs.query_assumptions = assumptions

def extract_listener(gs):
    """Classify the goal and extract secret variables from listener predicates."""
    defgoal = gs.defgoal
    listener_blocks = extract_block(defgoal, '(p "" ")')

    #set goal type to authentication, changed to confidentiality if there is a listener
    gs.goal_type = "authentication"

    secret_values = []

    # Iterate over each found deflistener block
    if not listener_blocks == 'E' :
        for block in listener_blocks:

            # Remove parentheses and split by whitespace
            parts = block.strip('()').split()
            # Take the last element
            secret_values.append(parts[-1])

        gs.goal_type = "confidentiality"
        gs.listener_vars = secret_values
