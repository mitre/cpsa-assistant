# © 2026 The MITRE Corporation. All Rights Reserved.

"""Analyze and score one interleaving without opening a database."""

from cpsa_assistant.common.state import GoalState, ProtocolScoringState, SuggestionState
from cpsa_assistant.score.generate_cpsa_with_suggestion_and_score import (
    generate_cpsa_with_suggestion_and_score,
)
from cpsa_assistant.rewards.missing_variables.rewards import mv_rewards
from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_and_parse_analysis


def validate_one(
    merged_prot: str,
    new_goal: str,
    suggestion: SuggestionState,
    *,
    analysis: GoalState | None = None,
    augmented_from: str = "",
):
    """Run CPSA and evaluate one remapped repair, without database access.

    Reuse analysis when supplied; otherwise analyze the merged protocol and goal.
    Return (score, reward, analysis), where analysis is a GoalState containing
    full CPSA text and condensed shapes. Raise RuntimeError if full analysis
    is unavailable.
    """
    if analysis is None:
        analysis = run_and_parse_analysis(merged_prot, new_goal)
    if not analysis.cpsa_analysis.strip():
        raise RuntimeError("CPSA did not produce complete analysis; this suggestion remains pending.")
    state = ProtocolScoringState.from_goal(merged_prot, augmented_from, analysis)
    score = generate_cpsa_with_suggestion_and_score(state, suggestion)
    reward = mv_rewards(state, suggestion)
    return score, reward, analysis
