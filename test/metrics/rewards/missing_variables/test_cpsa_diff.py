# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest

from cpsa_assistant.common.list_functions import cpsa_to_lst
from cpsa_assistant.common.state import ModifyProtocol, ProtocolScoringState, SuggestionState
from cpsa_assistant.rewards.missing_variables.cpsa_diff import (
    all_modifications_replace_messages,
    is_additive_message_edit,
)
from cpsa_assistant.rewards.missing_variables.rewards import mv_rewards_from_cpsa_diff


ORIGINAL = """(defprotocol demo basic
  (defrole init
    (vars (a b name) (n text))
    (trace (send (enc n (pubk b)))))
  (defrole resp
    (vars (a b name) (n text))
    (trace (recv (enc n (pubk b))))))"""


def test_additive_message_edit_preserves_terms_and_encryption_key():
    original = cpsa_to_lst("(enc (cat n a) (pubk b))")
    added = cpsa_to_lst("(enc (cat n a b) (pubk b))")
    changed_key = cpsa_to_lst("(enc (cat n a b) (pubk a))")
    replaced_term = cpsa_to_lst("(enc (cat m a b) (pubk b))")

    assert is_additive_message_edit(original, added)
    assert not is_additive_message_edit(original, changed_key)
    assert not is_additive_message_edit(original, replaced_term)


@pytest.mark.parametrize("original, modified, expected", [
    ("(enc n (pubk b))", "(enc (cat n a) (pubk b))", True),
    ("(enc n (pubk b))", "(enc (cat a n) (pubk b))", True),
    ("(enc n b (pubk a))", "(enc (cat n (cat b a)) (pubk a))", True),
    ("(enc (cat n a) (pubk b))", "(enc n a b (pubk b))", True),
    ("(hash n)", "(hash (cat n a))", True),
    ("(enc (hash n) (pubk b))", "(enc (cat (hash (cat n a)) a) (pubk b))", True),
    ("(enc n (pubk b))", "(enc (cat m a) (pubk b))", False),
    ("(enc n a (pubk b))", "(enc (cat a n b) (pubk b))", False),
    ("(enc n (pubk b))", "(enc (cat n a) (pubk a))", False),
    ("(enc n (pubk b))", "(enc (enc n a) (pubk b))", False),
    ("(enc n (pubk b))", "(hash (cat (enc n (pubk b)) a))", False),
    ("(enc (enc n (pubk a)) (pubk b))",
     "(enc (cat (enc n a (pubk b)) a) (pubk b))", False),
])
def test_cat_additions_preserve_original_terms_order_and_keys(original, modified, expected):
    assert is_additive_message_edit(cpsa_to_lst(original), cpsa_to_lst(modified)) is expected


def test_cat_additions_are_not_whole_message_replacements():
    protocol = ProtocolScoringState(defprotocol=ORIGINAL)
    suggestion = SuggestionState(protocol_modifications=[
        ModifyProtocol(role, 0, "(enc (cat n a) (pubk b))")
        for role in ("init", "resp")
    ])

    assert not all_modifications_replace_messages(protocol, suggestion)


def test_wholesale_replacement_requires_every_modification_to_replace_a_message():
    protocol = ProtocolScoringState(defprotocol=ORIGINAL)
    replacements = SuggestionState(protocol_modifications=[
        ModifyProtocol("init", 0, "(enc m (pubk b))"),
        ModifyProtocol("resp", 0, "(enc m (pubk b))"),
    ])
    mixed = SuggestionState(protocol_modifications=[
        ModifyProtocol("init", 0, "(enc m (pubk b))"),
        ModifyProtocol("resp", 0, "(enc n a (pubk b))"),
    ])

    assert all_modifications_replace_messages(protocol, replacements)
    assert not all_modifications_replace_messages(protocol, mixed)
    assert not all_modifications_replace_messages(protocol, SuggestionState())


def test_cpsa_diff_reward_is_zero_for_excess_edits():
    changed_messages = ORIGINAL.replace("(enc n (pubk b))", "(enc n a (pubk b))")

    assert mv_rewards_from_cpsa_diff(ORIGINAL, changed_messages, {}, 1)[0] == 0.0


def test_cpsa_diff_allows_changed_declarations():
    candidate = ORIGINAL.replace("(n text)", "(n m text)").replace(
        "(enc n (pubk b))", "(enc n a (pubk b))"
    )

    reward, protocol, suggestion = mv_rewards_from_cpsa_diff(ORIGINAL, candidate, {})

    assert protocol is not None
    assert suggestion is not None
    assert len(suggestion.protocol_modifications) == 2
    assert reward > 0.0
