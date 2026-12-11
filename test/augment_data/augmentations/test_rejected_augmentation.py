# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest

from cpsa_assistant.augment_data.augmentations import check_augmentation as check
from cpsa_assistant.common.state import GoalState, ModifyProtocol, ProtocolState, ShapeState, SuggestionState
from cpsa_assistant.database.get_from_database import fetch_protocols_queries_suggestions


@pytest.mark.parametrize("reward,score", [(0.5, 1), (1, -1)])
@pytest.mark.parametrize("save_rejected", [True, False])
def test_rejected_augmentation_is_saved_only_to_optional_bad_database(
    augmentation_databases, monkeypatch, reward, score, save_rejected,
):
    _, accepted_db, rejected_db, _ = augmentation_databases
    suggestion = SuggestionState(
        suggestion_type="Missing_vars", rationale="Include the receiver name.",
        protocol_modifications=[ModifyProtocol(
            role="init", message_locn=0, modified_message="original repair",
        )],
        reward=1, score=1,
    )
    original = GoalState(suggestions=[suggestion])
    analysis = GoalState(
        defgoal="updated goal", goal_type="authentication", shapes=[ShapeState()],
        cpsa_analysis="full CPSA analysis for rejected candidate",
    )
    protocol = ProtocolState(file_name="seed")
    def merge(modifications, augmented):
        modifications[0].modified_message = "updated repair"
    monkeypatch.setattr(check, "suggested_message_with_aug", merge)
    monkeypatch.setattr(check, "mv_rewards", lambda *args: reward)
    monkeypatch.setattr(check, "generate_cpsa_with_suggestion_and_score", lambda *args: score)

    check.compare_and_save_analysis(
        accepted_db, analysis, protocol, "payload", 0, 0,
        rejected_db if save_rejected else None, original, "augmented protocol", "seed_aug_0",
    )

    assert fetch_protocols_queries_suggestions(accepted_db) == []
    rejected = fetch_protocols_queries_suggestions(rejected_db)
    assert len(rejected) == int(save_rejected)
    if save_rejected:
        saved = rejected[0]
        assert saved.file_name == "seed_aug_0"
        assert saved.augmented_from == "seed"
        assert saved.defprotocol == "augmented protocol"
        assert saved.goals[0].defgoal == "updated goal"
        assert saved.goals[0].shapes == analysis.shapes
        assert saved.goals[0].cpsa_analysis == analysis.cpsa_analysis
        saved_suggestion = saved.goals[0].suggestions[0]
        assert saved_suggestion.reward == reward
        assert saved_suggestion.score == score
        assert saved_suggestion.protocol_modifications[0].modified_message == "updated repair"
    assert suggestion.protocol_modifications[0].modified_message == "original repair"
    assert suggestion.reward == suggestion.score == 1


@pytest.mark.parametrize("first_reward", [0, 1])
def test_all_suggestions_processed_even_when_first_is_rejected(
    augmentation_databases, monkeypatch, first_reward,
):
    _, accepted_db, rejected_db, _ = augmentation_databases
    original = GoalState(suggestions=[
        SuggestionState(
            rationale=name,
            protocol_modifications=[ModifyProtocol(
                role="init", message_locn=0, modified_message=f"repair {name}",
            )],
        )
        for name in ("first", "second")
    ])
    analysis = GoalState(defgoal="updated goal", shapes=[ShapeState()])
    evaluated = []
    def reward(state, suggestion):
        evaluated.append(suggestion.rationale)
        return first_reward if suggestion.rationale == "first" else 1
    monkeypatch.setattr(check, "suggested_message_with_aug", lambda *args: None)
    monkeypatch.setattr(check, "mv_rewards", reward)
    monkeypatch.setattr(check, "generate_cpsa_with_suggestion_and_score", lambda *args: 1)

    check.compare_and_save_analysis(
        accepted_db, analysis, ProtocolState(file_name="seed"), "payload", 0, 0,
        rejected_db, original, "augmented protocol", "seed_aug_0",
    )

    assert evaluated == ["first", "second"]
    accepted = fetch_protocols_queries_suggestions(accepted_db)
    assert len(accepted) == 1
    saved = accepted[0].goals[0].suggestions
    expected = {"first", "second"} if first_reward == 1 else {"second"}
    assert {suggestion.rationale for suggestion in saved} == expected
    assert all(suggestion.reward == suggestion.score == 1 for suggestion in saved)
    rejected = fetch_protocols_queries_suggestions(rejected_db)
    if first_reward == 0:
        assert rejected[0].goals[0].suggestions[0].rationale == "first"
        assert rejected[0].goals[0].suggestions[0].reward == 0
    else:
        assert rejected == []
