# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest

from cpsa_assistant.common.interleaving_provenance import get_augmented_from
from cpsa_assistant.common.state import ProtocolScoringState
from cpsa_assistant.database.get_from_database import (
    get_augmented_from as database_get_augmented_from,
    sample_protocol_scoring_states,
)


@pytest.mark.parametrize("name, expected", [
    ("ns_blanchet", "[ns, blanchet]"),
    ("blanchet_ns", "[blanchet, ns]"),
    ("ns_hash_skinit_var", "[ns_hash, skinit_var]"),
    ("skinit_var_ns_hash", "[skinit_var, ns_hash]"),
    ("ns_ns_hash", "[ns, ns_hash]"),
    ("ns_hash_ns", "[ns_hash, ns]"),
    ("unknown_ns", None),
    ("ns_ns", None),
    ("ns_blanchet_extra", None),
])
def test_bucket_uses_complete_allowed_category_names(name, expected):
    assert get_augmented_from(f"(defprotocol {name} basic)") == expected


def test_original_database_helper_uses_shared_rule():
    assert database_get_augmented_from is get_augmented_from


def test_provenance_format_matches_existing_unordered_buckets():
    data = [ProtocolScoringState(
        defprotocol=f"(defprotocol {name} basic)",
        augmented_from=get_augmented_from(f"(defprotocol {name} basic)"),
    ) for name in ("ns_hash_skinit_var", "skinit_var_ns_hash")]

    sampled = sample_protocol_scoring_states(data, sample_number=1)

    assert len(sampled) == 1
    assert sampled[0] in data
