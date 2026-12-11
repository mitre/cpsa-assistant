# © 2026 The MITRE Corporation. All Rights Reserved.

from itertools import combinations
from cpsa_assistant.common.state import MergedPair, RenamedProtocol, MergedProtList
from math import comb

import cpsa_assistant.augment_data.interleavings.merge_protocols as mm

def test_protocols(protocol_states):
    prots, prot_pairs = mm.protocols(protocol_states)

    expected_prots = sorted([
        protocol_states[0].defprotocol,
        protocol_states[1].defprotocol,
        protocol_states[2].defprotocol,
        protocol_states[3].defprotocol,
        protocol_states[4].defprotocol,
    ])

    expected_pairs = list(combinations(expected_prots, 2))

    # protocols should be unique + sorted
    assert prots == expected_prots

    # pair generation should match itertools.combinations
    assert prot_pairs == expected_pairs

    # sanity checks
    assert len(prots) == 5
    assert len(prot_pairs) == 10

def test_merge_all_protocols(protocol_states):
    merged = mm.merge_all_protocols(protocol_states)

    # output type
    assert isinstance(merged, list)
    assert all(isinstance(x, MergedPair) for x in merged)

    # every returned item should be a non-empty merge
    assert all(m.merged.prots != [] for m in merged)

    # every pair should come from the example protocols
    expected_prots = sorted(set(p.defprotocol for p in protocol_states))
    expected_pairs = set(combinations(expected_prots, 2))

    assert all(pair in expected_pairs for pair in (m.pair for m in merged))

def test_merge_all_protocols_filters_empty(monkeypatch, protocol_states):
    import cpsa_assistant.augment_data.interleavings.merge_protocols as mm

    monkeypatch.setattr(mm, "protocols", lambda uaps: (
        ["p1", "p2", "p3"],
        [("p1", "p2"), ("p1", "p3"), ("p2", "p3")]
    ))

    monkeypatch.setattr(mm, "merge_protocols", lambda p1, p2: type("X", (), {
        "prots": ["x"] if (p1, p2) != ("p1", "p3") else [],
        "pv_map1": {},
        "pv_map2": {},
    })())

    merged = mm.merge_all_protocols(protocol_states)

    assert len(merged) == 2
    assert merged[0].pair == ("p1", "p2")
    assert merged[1].pair == ("p2", "p3")

def test_merge_protocols_distinct_names_calls_helpers(protocol_states, monkeypatch):
    name_map = {p.defprotocol: p.file_name for p in protocol_states}

    monkeypatch.setattr(
        mm,
        "cpsa_to_lst",
        lambda s: ["defprotocol", name_map[s]],
    )

    def fake_change_vars_prot(prot, ct):
        name = name_map[prot]
        return f"renamed_{name}_{ct}", ct + 1, {name: f"pv_{ct}"}

    monkeypatch.setattr(mm, "change_vars_prot", fake_change_vars_prot)

    def fake_merge_renamed_protocols(rp1, rp2):
        assert isinstance(rp1, RenamedProtocol)
        assert isinstance(rp2, RenamedProtocol)
        return MergedProtList(
            prots=[rp1.prot, rp2.prot],
            pv_map1=rp1.pv_map,
            pv_map2=rp2.pv_map,
        )

    monkeypatch.setattr(mm, "merge_renamed_protocols", fake_merge_renamed_protocols)

    for prot1, prot2 in combinations([p.defprotocol for p in protocol_states], 2):
        out = mm.merge_protocols(prot1, prot2)

        assert isinstance(out, MergedProtList)
        assert out.prots[0].startswith("renamed_")
        assert out.prots[1].startswith("renamed_")
        assert out.pv_map1
        assert out.pv_map2

def test_merge_protocols_same_name_returns_empty(protocol_states, monkeypatch):
    prot = protocol_states[0].defprotocol

    monkeypatch.setattr(mm, "cpsa_to_lst", lambda s: ["defprotocol", "same_name"])

    def fail(*args, **kwargs):
        raise AssertionError("This helper should not be called for same-name protocols")

    monkeypatch.setattr(mm, "change_vars_prot", fail)
    monkeypatch.setattr(mm, "merge_renamed_protocols", fail)

    out = mm.merge_protocols(prot, prot)

    assert out == MergedProtList([], {}, {})

def test_change_vars_prot_respects_initial_suffix(protocol_states):
    ns_state = next(p for p in protocol_states if p.file_name == "ns")

    #Note - while this index starts at 10, both the init and resp have similar vars, so there are some duplicates that will be overwritted but still indexed
    new_prot, suffix_out, pv_map = mm.change_vars_prot(ns_state.defprotocol, 10)

    assert pv_map == {
        "a": "a_15",
        "b": "b_14",
        "n1": "n1_17",
        "n2": "n2_16",
    }
    assert suffix_out == 18

    assert "a_15" in new_prot
    assert "b_14" in new_prot
    assert "n1_17" in new_prot
    assert "n2_16" in new_prot

def test_merge_renamed_protocols_uses_example_protocols(protocol_states, monkeypatch):
    ns_prot = protocol_states[0].defprotocol
    bl_prot = protocol_states[1].defprotocol

    rn1 = RenamedProtocol(prot=ns_prot, pv_map={"a": "a_0", "b": "b_1"})
    rn2 = RenamedProtocol(prot=bl_prot, pv_map={"s": "s_0", "d": "d_1"})

    role_specs = {
        "ns_init_role": {
            "name": "init",
            "vars": ["vars", ["a", "b", "name"], ["n1", "n2", "text"]],
            "trace": ["send-1", "recv-1", "send-2"],
            "tail": [["uniq-orig", "n1"]],
        },
        "ns_resp_role": {
            "name": "resp",
            "vars": ["vars", ["b", "a", "name"], ["n2", "n1", "text"]],
            "trace": ["recv-1", "send-1", "recv-2"],
            "tail": [["uniq-orig", "n2"]],
        },
        "bl_init_role": {
            "name": "init",
            "vars": ["vars", ["a", "b", "name"], ["s", "skey"], ["d", "data"]],
            "trace": ["send-a", "recv-a"],
            "tail": [["comment", "init"]],
        },
        "bl_resp_role": {
            "name": "resp",
            "vars": ["vars", ["a", "b", "name"], ["s", "skey"], ["d", "data"]],
            "trace": ["recv-a", "send-a"],
            "tail": [["comment", "resp"]],
        },
    }

    def fake_cpsa_to_lst(x):
        if x == ns_prot:
            return ["defprotocol", "ns", "basic"]
        if x == bl_prot:
            return ["defprotocol", "blanchet", "basic"]
        if x in role_specs:
            spec = role_specs[x]
            return ["defrole", spec["name"], spec["vars"], ["trace"], *spec["tail"]]
        raise AssertionError(f"Unexpected cpsa_to_lst input: {x!r}")

    def fake_extract_block(text, *tags):
        if text == ns_prot and tags == ("defrole",):
            return ["ns_init_role", "ns_resp_role"]
        if text == bl_prot and tags == ("defrole",):
            return ["bl_init_role", "bl_resp_role"]

        if text in role_specs and tags == ("send", "recv"):
            return role_specs[text]["trace"]

        raise AssertionError(f"Unexpected extract_block input: {text!r}, {tags!r}")

    def fake_all_interleavings(a, b):
        # one deterministic interleaving per pair
        return [list(a) + list(b)]

    def fake_lst_to_cpsa(x):
        # stable and easy to inspect in assertions
        return repr(x)

    monkeypatch.setattr(mm, "cpsa_to_lst", fake_cpsa_to_lst)
    monkeypatch.setattr(mm, "extract_block", fake_extract_block)
    monkeypatch.setattr(mm, "all_interleavings", fake_all_interleavings)
    monkeypatch.setattr(mm, "lst_to_cpsa", fake_lst_to_cpsa)

    out = mm.merge_renamed_protocols(rn1, rn2)


    assert isinstance(out, MergedProtList)
    assert out.pv_map1 == rn1.pv_map
    assert out.pv_map2 == rn2.pv_map

    # With 2 roles in each protocol and one interleaving per pair,
    # the function should build 2 merged protocols.
    assert len(out.prots) == 2

    # The merged protocol name should be ns_blanchet
    assert all("ns_blanchet" in p for p in out.prots)

    # The role names built from the valid pairings should appear
    assert "init_init" in out.prots[0]
    assert "resp_resp" in out.prots[0]
    assert "init_resp" in out.prots[1]
    assert "resp_init" in out.prots[1]

def _get_state(protocol_states, name):
    return next(p for p in protocol_states if p.file_name == name)


def test_merge_renamed_protocols_ns_and_blanchet(protocol_states):
    ns_state = _get_state(protocol_states, "ns")
    bl_state = _get_state(protocol_states, "blanchet")

    new_ns, ct, pv_map1 = mm.change_vars_prot(ns_state.defprotocol, 0)
    new_bl, _, pv_map2 = mm.change_vars_prot(bl_state.defprotocol, ct)

    out = mm.merge_renamed_protocols(
        RenamedProtocol(new_ns, pv_map1),
        RenamedProtocol(new_bl, pv_map2),
    )

    assert isinstance(out, MergedProtList)
    assert out.pv_map1 == pv_map1
    assert out.pv_map2 == pv_map2

    assert len(out.prots) > 0
    assert all(isinstance(p, str) for p in out.prots)

    merged_name = "ns_blanchet"
    assert all(merged_name in p for p in out.prots)

    # Basic sanity checks on the merged CPSA output
    assert all("(defprotocol" in p for p in out.prots)
    assert all("(defrole" in p for p in out.prots)


def test_merge_renamed_protocols_paywave_and_hd(protocol_states):
    pw_state = _get_state(protocol_states, "paywave")
    hd_state = _get_state(protocol_states, "hd")

    new_pw, ct, pv_map1 = mm.change_vars_prot(pw_state.defprotocol, 0)
    new_hd, _, pv_map2 = mm.change_vars_prot(hd_state.defprotocol, ct)

    out = mm.merge_renamed_protocols(
        RenamedProtocol(new_pw, pv_map1),
        RenamedProtocol(new_hd, pv_map2),
    )

    assert isinstance(out, MergedProtList)
    assert out.pv_map1 == pv_map1
    assert out.pv_map2 == pv_map2

    assert len(out.prots) > 0
    assert all(isinstance(p, str) for p in out.prots)

    merged_name = "paywave_hd"
    assert all(merged_name in p for p in out.prots)

    assert all("(defprotocol" in p for p in out.prots)
    assert all("(defrole" in p for p in out.prots)


def test_all_interleavings_empty_lists():
    assert mm.all_interleavings([], []) == [[]]


def test_all_interleavings_left_empty():
    assert mm.all_interleavings([], [1, 2]) == [[1, 2]]


def test_all_interleavings_right_empty():
    assert mm.all_interleavings([1, 2], []) == [[1, 2]]


def test_all_interleavings_singletons():
    out = mm.all_interleavings(["a"], ["b"])

    assert sorted(out) == sorted([
        ["a", "b"],
        ["b", "a"],
    ])


def test_all_interleavings_two_and_one():
    out = mm.all_interleavings(["a", "b"], ["x"])

    expected = [
        ["a", "b", "x"],
        ["a", "x", "b"],
        ["x", "a", "b"],
    ]

    assert sorted(out) == sorted(expected)


def test_all_interleavings_preserves_internal_order():
    out = mm.all_interleavings(["a", "b"], ["x", "y"])

    # all outputs should preserve relative ordering
    for seq in out:
        assert seq.index("a") < seq.index("b")
        assert seq.index("x") < seq.index("y")


def test_all_interleavings_count():
    list1 = ["a", "b", "c"]
    list2 = ["x", "y"]

    out = mm.all_interleavings(list1, list2)

    # Number of interleavings should be binomial coefficient:
    # C(len1 + len2, len1)
    expected_count = comb(len(list1) + len(list2), len(list1))

    assert len(out) == expected_count


def test_all_interleavings_no_duplicates():
    out = mm.all_interleavings(["a", "b"], ["x", "y"])

    unique = {tuple(x) for x in out}

    assert len(unique) == len(out)