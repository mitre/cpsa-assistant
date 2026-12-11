# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest

import cpsa_assistant.augment_data.interleavings.mappings as mm
from cpsa_assistant.common.extract_from_scm import extract_block


def _get_state(protocol_states, name):
    return next(p for p in protocol_states if p.file_name == name)


def test_rolename_from_real_protocol_blocks(protocol_states):
    ns_state = _get_state(protocol_states, "ns")
    bl_state = _get_state(protocol_states, "blanchet")

    ns_roles = extract_block(ns_state.defprotocol, "defrole")
    bl_roles = extract_block(bl_state.defprotocol, "defrole")

    assert mm.rolename(ns_roles[0]) == "init"
    assert mm.rolename(ns_roles[1]) == "resp"
    assert mm.rolename(bl_roles[0]) == "init"
    assert mm.rolename(bl_roles[1]) == "resp"


def test_rolename_raises_for_non_defrole(monkeypatch):
    monkeypatch.setattr(mm, "cpsa_to_lst", lambda s: ["defprotocol", "ns"])

    with pytest.raises(ValueError, match="rolename requires a defrole as input"):
        mm.rolename("(defprotocol ns basic ...)")


def test_map_prot_names_from_protocol_states(protocol_states):
    ns_state = _get_state(protocol_states, "ns")
    bl_state = _get_state(protocol_states, "blanchet")

    out = mm.map_prot_names(ns_state.defprotocol, bl_state.defprotocol)

    assert out == {
        "ns": "ns_blanchet",
        "blanchet": "ns_blanchet",
    }


def test_make_strd_map_from_real_goal(protocol_states):
    ns_state = _get_state(protocol_states, "ns")
    goal_lst = mm.cpsa_to_lst(ns_state.goals[0].defgoal)

    out = mm.make_strd_map({}, goal_lst)

    assert out["z0"] == '"init"'
    assert out["z1"] == '"resp"'


def test_apply_ht_map_to_goal_with_simple_structure():
    htmap = {
        '"init"': {
            "1": ('"new_init"', "1"),
            "2": ('"new_init"', "2"),
            "3": ('"new_init"', "3"),
        },
        '"resp"': {
            "1": ('"new_resp"', "1"),
            "2": ('"new_resp"', "2"),
            "3": ('"new_resp"', "3"),
        },
    }

    strd_map = {
        "z0": '"init"',
        "z1": '"resp"',
    }

    data = [
        "and",
        ["p", '"init"', "z0", "3"],
        ["p", '"init"', '"n1"', "z0", "n1"],
        ["uniq-at", "n1", "z0", "0"],
        ["prec", "z0", "0", "z1", "1"],
    ]

    out = mm.apply_ht_map_to_goal(data, htmap, strd_map)

    assert out[1] == ["p", '"new_init"', "z0", "3"]
    assert out[2] == ["p", '"new_init"', '"n1"', "z0", "n1"]
    assert out[3] == ["uniq-at", "n1", "z0", "0"]
    assert out[4] == ["prec", "z0", "0", "z1", "1"]


def test_change_vars_goal_from_real_goal(protocol_states):
    ns_state = _get_state(protocol_states, "ns")
    goal = ns_state.goals[0].defgoal

    new_goal = mm.change_vars_goal(goal, {"b": "b2", "n1": "n1x"})

    assert '"b2"' in new_goal
    assert '"n1x"' in new_goal
    assert "Authentication goal" in new_goal
    assert "agreement on name b" in new_goal


def test_make_ht_maps_with_mocked_parser_but_real_protocol_inputs(protocol_states, monkeypatch):
    ns_state = _get_state(protocol_states, "ns")
    bl_state = _get_state(protocol_states, "blanchet")

    prot1 = ns_state.defprotocol
    prot2 = bl_state.defprotocol
    merged_prots = ["merged_ns_blanchet"]

    def fake_cpsa_to_lst(s):
        mapping = {
            prot1: ["defprotocol", "ns", "basic"],
            prot2: ["defprotocol", "blanchet", "basic"],
            "ns_init_role": ["defrole", "init"],
            "ns_resp_role": ["defrole", "resp"],
            "bl_init_role": ["defrole", "init"],
            "bl_resp_role": ["defrole", "resp"],
            "merged_role_init": ["defrole", "init"],
            "merged_role_resp": ["defrole", "resp"],
        }
        return mapping[s]

    def fake_extract_block(text, *tags):
        if text == prot1 and tags == ("defrole",):
            return ["ns_init_role", "ns_resp_role"]
        if text == prot2 and tags == ("defrole",):
            return ["bl_init_role", "bl_resp_role"]

        if text == "ns_init_role" and tags == ("send", "recv"):
            return ["a1", "a2"]
        if text == "ns_resp_role" and tags == ("send", "recv"):
            return ["b1", "b2"]

        if text == "bl_init_role" and tags == ("send", "recv"):
            return ["c1", "c2"]
        if text == "bl_resp_role" and tags == ("send", "recv"):
            return ["d1", "d2"]

        if text == "merged_ns_blanchet" and tags == ("defrole",):
            return ["merged_role_init", "merged_role_resp"]

        if text == "merged_role_init" and tags == ("send", "recv"):
            return ["a1", "a2", "b1", "b2"]
        if text == "merged_role_resp" and tags == ("send", "recv"):
            return ["c1", "c2", "d1", "d2"]

        raise AssertionError(f"Unexpected call: {text!r}, {tags!r}")

    monkeypatch.setattr(mm, "cpsa_to_lst", fake_cpsa_to_lst)
    monkeypatch.setattr(mm, "extract_block", fake_extract_block)

    ht1, ht2 = mm.make_ht_maps(prot1, prot2, merged_prots)

    assert len(ht1) == 1
    assert len(ht2) == 1

    # protocol 1 roles map into the first merged role
    assert ht1[0]['"init"'] == {
        "1": ('"init"', "1"),
        "2": ('"init"', "2"),
    }
    assert ht1[0]['"resp"'] == {
        "1": ('"init"', "3"),
        "2": ('"init"', "4"),
    }

    # protocol 2 roles map into the second merged role
    assert ht2[0]['"init"'] == {
        "1": ('"resp"', "1"),
        "2": ('"resp"', "2"),
    }
    assert ht2[0]['"resp"'] == {
        "1": ('"resp"', "3"),
        "2": ('"resp"', "4"),
    }

def test_rolename_paywave_roles(protocol_states):
    pw_state = _get_state(protocol_states, "paywave")

    pw_roles = extract_block(pw_state.defprotocol, "defrole")

    assert mm.rolename(pw_roles[0]) == "reader"
    assert mm.rolename(pw_roles[1]) == "card"


def test_rolename_pkinit_roles(protocol_states):
    pk_state = _get_state(protocol_states, "pkinit")

    pk_roles = extract_block(pk_state.defprotocol, "defrole")

    assert mm.rolename(pk_roles[0]) == "client"
    assert mm.rolename(pk_roles[1]) == "auth"


def test_map_prot_names_paywave_hd(protocol_states):
    pw_state = _get_state(protocol_states, "paywave")
    hd_state = _get_state(protocol_states, "hd")

    out = mm.map_prot_names(
        pw_state.defprotocol,
        hd_state.defprotocol,
    )

    assert out == {
        "paywave": "paywave_hd",
        "hd": "paywave_hd",
    }


def test_map_prot_names_pkinit_ns(protocol_states):
    pk_state = _get_state(protocol_states, "pkinit")
    ns_state = _get_state(protocol_states, "ns")

    out = mm.map_prot_names(
        pk_state.defprotocol,
        ns_state.defprotocol,
    )

    assert out == {
        "pkinit": "pkinit_ns",
        "ns": "pkinit_ns",
    }


def test_make_strd_map_nested_structure():
    data = [
        "and",
        ["p", '"init"', "z0", "3"],
        [
            "nested",
            ["p", '"resp"', "z1", "2"],
        ],
    ]

    out = mm.make_strd_map({}, data)

    assert out == {
        "z0": '"init"',
        "z1": '"resp"',
    }


def test_make_strd_map_ignores_non_lists():
    assert mm.make_strd_map({}, "hello") == {}
    assert mm.make_strd_map({}, 123) == {}
    assert mm.make_strd_map({}, None) == {}


def test_apply_ht_map_to_goal_preserves_scalars():
    htmap = {}
    strd_map = {}

    assert mm.apply_ht_map_to_goal("hello", htmap, strd_map) == "hello"
    assert mm.apply_ht_map_to_goal(42, htmap, strd_map) == 42


def test_apply_ht_map_to_goal_nested_recursion():
    htmap = {
        '"init"': {
            "1": ('"merged_init"', "1"),
            "2": ('"merged_init"', "2"),
        }
    }

    strd_map = {
        "z0": '"init"',
    }

    data = [
        "and",
        [
            "nested",
            ["p", '"init"', "z0", "2"],
        ]
    ]

    out = mm.apply_ht_map_to_goal(data, htmap, strd_map)

    assert out == [
        "and",
        [
            "nested",
            ["p", '"merged_init"', "z0", "2"],
        ]
    ]


def test_apply_ht_map_to_goal_uniq_at_changes_index():
    htmap = {
        '"init"': {
            "1": ('"merged_init"', "3"),
        }
    }

    strd_map = {
        "z0": '"init"',
    }

    data = ["uniq-at", "s", "z0", "0"]

    out = mm.apply_ht_map_to_goal(data, htmap, strd_map)

    # 3 -> minus 1 -> 2
    assert out == ["uniq-at", "s", "z0", "2"]


def test_apply_ht_map_to_goal_prec_changes_indices():
    htmap = {
        '"init"': {
            "1": ('"merged_init"', "4"),
        },
        '"resp"': {
            "2": ('"merged_resp"', "5"),
        },
    }

    strd_map = {
        "z0": '"init"',
        "z1": '"resp"',
    }

    data = ["prec", "z0", "0", "z1", "1"]

    out = mm.apply_ht_map_to_goal(data, htmap, strd_map)

    # 4 -> 3, 5 -> 4
    assert out == ["prec", "z0", "3", "z1", "4"]


def test_change_vars_goal_no_replacements(protocol_states):
    ns_state = _get_state(protocol_states, "ns")

    goal = ns_state.goals[0].defgoal

    out = mm.change_vars_goal(goal, {})

    assert out.startswith("(defgoal")
    assert "Authentication goal" in out


def test_change_vars_goal_multiple_replacements(protocol_states):
    pw_state = _get_state(protocol_states, "paywave")

    goal = pw_state.goals[0].defgoal

    out = mm.change_vars_goal(
        goal,
        {
            "r": "reader_new",
            "c": "card_new",
            "nr": "nonce_r",
            "nc": "nonce_c",
        },
    )

    assert '"reader_new"' in out
    assert '"card_new"' in out
    assert '"nonce_r"' in out
    assert '"nonce_c"' in out


def test_make_ht_maps_returns_same_number_as_merged_protocols(protocol_states, monkeypatch):
    ns_state = _get_state(protocol_states, "ns")
    bl_state = _get_state(protocol_states, "blanchet")

    prot1 = ns_state.defprotocol
    prot2 = bl_state.defprotocol

    merged_prots = [
        "merged_1",
        "merged_2",
        "merged_3",
    ]

    def fake_cpsa_to_lst(s):
        if isinstance(s, list):
            return s

        mapping = {
            prot1: ["defprotocol", "ns", "basic"],
            prot2: ["defprotocol", "blanchet", "basic"],
            "ns_init_role": ["defrole", "init"],
            "ns_resp_role": ["defrole", "resp"],
            "bl_init_role": ["defrole", "init"],
            "bl_resp_role": ["defrole", "resp"],
            "merged_role_init": ["defrole", "init"],
            "merged_role_resp": ["defrole", "resp"],
        }

        return mapping[s]

    def fake_extract_block(text, *tags):
        if text == prot1 and tags == ("defrole",):
            return ["ns_init_role", "ns_resp_role"]

        if text == prot2 and tags == ("defrole",):
            return ["bl_init_role", "bl_resp_role"]

        if text in ["merged_1", "merged_2", "merged_3"] and tags == ("defrole",):
            return ["merged_role_init", "merged_role_resp"]

        if tags == ("send", "recv"):
            return ["m1", "m2"]

        raise AssertionError(f"Unexpected call: {text!r}, {tags!r}")

    monkeypatch.setattr(mm, "cpsa_to_lst", fake_cpsa_to_lst)
    monkeypatch.setattr(mm, "extract_block", fake_extract_block)

    ht1, ht2 = mm.make_ht_maps(prot1, prot2, merged_prots)

    assert len(ht1) == 3
    assert len(ht2) == 3


def test_make_ht_maps_raises_on_empty_mapping(protocol_states, monkeypatch):
    ns_state = _get_state(protocol_states, "ns")
    bl_state = _get_state(protocol_states, "blanchet")

    prot1 = ns_state.defprotocol
    prot2 = bl_state.defprotocol

    def fake_cpsa_to_lst(s):
        if isinstance(s, list):
            return s

        mapping = {
            prot1: ["defprotocol", "ns", "basic"],
            prot2: ["defprotocol", "blanchet", "basic"],
            "ns_init_role": ["defrole", "init"],
            "bl_init_role": ["defrole", "init"],
            "merged_role": ["defrole", "merged"],
        }

        return mapping[s]

    def fake_extract_block(text, *tags):
        if text == prot1 and tags == ("defrole",):
            return ["ns_init_role"]

        if text == prot2 and tags == ("defrole",):
            return ["bl_init_role"]

        if text == "merged" and tags == ("defrole",):
            return ["merged_role", "merged_role"]

        # no matching messages
        if tags == ("send", "recv"):
            if text == "ns_init_role":
                return ["a"]

            if text == "bl_init_role":
                return ["b"]

            return ["c"]

        raise AssertionError(f"Unexpected call: {text!r}, {tags!r}")

    monkeypatch.setattr(mm, "cpsa_to_lst", fake_cpsa_to_lst)
    monkeypatch.setattr(mm, "extract_block", fake_extract_block)

    with pytest.raises(Exception, match="Emtpy ht_map"):
        mm.make_ht_maps(prot1, prot2, ["merged"])