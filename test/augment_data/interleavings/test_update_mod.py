# © 2026 The MITRE Corporation. All Rights Reserved.

import cpsa_assistant.augment_data.interleavings.update_mod as mm
import pytest
from cpsa_assistant.common.state import ModifyProtocol

def test_update_modifications_maps_role_and_message(monkeypatch):
    mods = [
        ModifyProtocol(role="init", message_locn=0, modified_message="(enc a b)")
    ]

    ht_map = {
        '"init"': {
            "1": ('"merged_init"', "1"),
        }
    }

    prot_vmap = {}

    def fake_cpsa_to_lst(s):
        if s == "(enc a b)":
            return ["enc", "a", "b"]
        return s

    def fake_replace_in_nested(data, mapping):
        return [mapping.get(x, x) for x in data]

    def fake_lst_to_cpsa(lst):
        return " ".join(lst)

    monkeypatch.setattr(mm, "cpsa_to_lst", fake_cpsa_to_lst)
    monkeypatch.setattr(mm, "replace_in_nested", fake_replace_in_nested)
    monkeypatch.setattr(mm, "lst_to_cpsa", fake_lst_to_cpsa)

    out = mm.update_modifications(mods, ht_map, prot_vmap)

    assert len(out) == 1
    assert out[0].role == "merged_init"
    assert out[0].message_locn == 0
    assert out[0].modified_message == "(enc a b)"


def test_update_modifications_uses_vmapped_role_name(monkeypatch):
    mods = [
        ModifyProtocol(role="z", message_locn=2, modified_message="(enc a b)")
    ]

    ht_map = {
        '"z_0"': {
            "1": ('"merged_role"', "1"),
            "3": ('"merged_role"', "4"),
        }
    }

    prot_vmap = {
        "z": "z_0",
        "a": "a_0",
    }

    def fake_cpsa_to_lst(s):
        if s == "(enc a b)":
            return ["enc", "a", "b"]
        return s

    def fake_replace_in_nested(data, mapping):
        return [mapping.get(x, x) for x in data]

    def fake_lst_to_cpsa(lst):
        return " ".join(lst)

    monkeypatch.setattr(mm, "cpsa_to_lst", fake_cpsa_to_lst)
    monkeypatch.setattr(mm, "replace_in_nested", fake_replace_in_nested)
    monkeypatch.setattr(mm, "lst_to_cpsa", fake_lst_to_cpsa)

    out = mm.update_modifications(mods, ht_map, prot_vmap)

    assert len(out) == 1
    assert out[0].role == "merged_role"
    assert out[0].message_locn == 3
    assert out[0].modified_message == "(enc a_0 b)"


def test_update_modifications_returns_empty_list_for_no_mods():
    out = mm.update_modifications([], {}, {})
    assert out == []

def test_update_modifications_no_monkeypatch():
    mods = [
        ModifyProtocol(
            role="init",
            message_locn=0,
            modified_message="(enc n1 a (pubk b))",
        )
    ]

    ht_map = {
        '"init"': {
            "1": ('"new_init"', "1"),
        }
    }

    prot_vmap = {
        "n1": "n1_0",
        "b": "b_0",
    }

    out = mm.update_modifications(mods, ht_map, prot_vmap)

    assert len(out) == 1
    new_mod = out[0]

    assert new_mod.role == "new_init"
    assert new_mod.message_locn == 0
    assert "n1_0" in new_mod.modified_message
    assert "b_0" in new_mod.modified_message
    assert new_mod.modified_message.startswith("(")
    assert new_mod.modified_message.endswith(")")

def test_update_modifications_no_monkeypatch_role_mapped():
    mods = [
        ModifyProtocol(
            role="z",
            message_locn=2,
            modified_message="(enc nr nc (privk r))",
        )
    ]

    ht_map = {
        '"z_0"': {
            "3": ('"merged_role"', "4"),
            "1": ('"merged_role"', "1"),
        }
    }

    prot_vmap = {
        "z": "z_0",
        "nr": "nr_0",
        "r": "r_0",
    }

    out = mm.update_modifications(mods, ht_map, prot_vmap)

    assert len(out) == 1
    new_mod = out[0]

    assert new_mod.role == "merged_role"
    assert new_mod.message_locn == 3
    assert "nr_0" in new_mod.modified_message
    assert "r_0" in new_mod.modified_message


@pytest.mark.parametrize("height_map", [
    {},
    {'"init"': {"1": ('"merged"', "1")}},
    {'"init"': {"1": ('"merged"', "1"), "3": ('"merged"', "not-a-number")}},
    {'"init"': {"1": ('"merged"', "1"), "3": ('"merged"', "0")}},
    {'"init"': {"1": ('"merged"', "1"), "3": ()}},
])
def test_invalid_mapping_raises_with_source_role_and_index(height_map):
    original = ModifyProtocol(role="init", message_locn=2, modified_message="(enc a b)")
    with pytest.raises(ValueError, match="role 'init', message index 2"):
        mm.update_modifications([original], height_map, {})
    assert original.message_locn == 2
    assert original.modified_message == "(enc a b)"


@pytest.mark.parametrize("index", [None, -1, "2"])
def test_invalid_source_index_is_rejected(index):
    original = ModifyProtocol(role="init", message_locn=index, modified_message="(enc a b)")
    with pytest.raises(ValueError, match="nonnegative integer"):
        mm.update_modifications([original], {}, {})
