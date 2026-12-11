# © 2026 The MITRE Corporation. All Rights Reserved.

from .generate_cpsa_with_suggestion import generate_cpsa_with_suggestion
from .check_suggestion import check_goals
from cpsa_assistant.common.state import ProtocolScoringState, SuggestionState


def generate_cpsa_with_suggestion_and_score(
    orig_analysis:ProtocolScoringState, suggestion:SuggestionState
):

    """Apply the suggestion, run CPSA, and score goal satisfaction changes."""
    if orig_analysis != None and suggestion != None:
        # get original analysis and new analysis
        new_analysis = generate_cpsa_with_suggestion(orig_analysis, suggestion)
    else:
        return -1


    return score(orig_analysis, new_analysis, suggestion)

def score(orig_cpsa, new_cpsa, suggestion):
    """
    Return 1 for improvement, 0 for unchanged goals, or -1 for a worse or
    unsuccessful repair. Improvement may be partial. The suggestion argument
    is retained for existing callers; the comparison uses the two analyses.
    """
    return check_goals(orig_cpsa, new_cpsa)
