# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest
from cpsa_assistant.common.state import ShapeState, ProtocolScoringState, ModifyProtocol, SuggestionState
from cpsa_assistant.rewards.missing_variables.state import ModSignals, MissingVariableSignals
from cpsa_assistant.rewards.missing_variables.rewards import compute_across_mods_rewards, mod_signals, mv_rewards, compute_mod_rewards, mv_rewards_signals, suggestion_from_cpsa_diff, mv_rewards_from_cpsa_diff


@pytest.mark.parametrize("with_signals", [False, True])
def test_mv_rewards_missing_suggestion(ns_protocol_state, with_signals):
    signals = MissingVariableSignals() if with_signals else None

    assert mv_rewards(ns_protocol_state, None, signals) == -0.05


@pytest.fixture
def ns_protocol_state():
    protocol = "(defprotocol ns basic\n  (defrole init\n    (vars (a b name) (n1 n2 text))\n    (trace\n     (send (enc n1 a (pubk b)))\n     (recv (enc n1 n2 (pubk a)))\n     (send (enc n2 (pubk b)))))\n  (defrole resp\n    (vars (b a name) (n2 n1 text))\n    (trace\n     (recv (enc n1 a (pubk b)))\n     (send (enc n1 n2 (pubk a)))\n     (recv (enc n2 (pubk b)))))\n  (comment \"Needham-Schroeder\"))"

    shape_dict = {
        "message_flow": [
            "resp (message 1) --> init (message 1) \t:message authenticated; encrypted message",
            "init (message 2) --> resp (message 2)  \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc n2 (pubk b-0))) but resp receives (recv (enc n2 (pubk b)))"
        ],
        "diff_vars": [
            {
                "role": "init",
                "values": {
                    "b": "b-0"
                }
            }
        ],
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (p \"init\" \"c\" z-0 b) (n1 n1) (n2 n2) (a a) (b b) (z 0)"
    }
    shape = ShapeState.from_dict(shape_dict)

    # Provide a minimal ProtocolScoringState for testing
    return ProtocolScoringState(defprotocol=protocol, defgoal="", shapes=[shape])

@pytest.fixture
def ns_protocol_state2():
    protocol = """(defprotocol ns basic
  (defrole init
    (vars (m n text) (a b akey))
    (trace (send (enc m a b)) (recv (enc m n a)) (send (enc n b))))
  (defrole resp
    (vars (m n text) (a b akey))
    (trace (recv (enc m a b)) (send (enc m n a)) (recv (enc n b)))))"""

    shape_dict = {
        "message_flow": [
            "resp (message 1) --> init (message 1) \t:message authenticated; encrypted message",
            "init (message 2) --> resp (message 2)  \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc n b-0)) but resp receives (recv (enc n b))"
        ],
        "diff_vars": [
            {
                "role": "init",
                "values": {
                    "b": "b-0"
                }
            }
        ],
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (n n) (m m) (a a) (b b) (z 0)"
    }
    shape = ShapeState.from_dict(shape_dict)

    # Provide a minimal ProtocolScoringState for testing
    return ProtocolScoringState(defprotocol=protocol, defgoal="", shapes=[shape])

def blanchet_protocol_state():
    protocol = """(defprotocol blanchet basic
    (defrole init
        (vars (a b name) (s skey) (d data))
        (trace (send (enc (enc s (privk a)) (pubk b))) (recv (enc d s))))
    (defrole resp
        (vars (a b name) (s skey) (d data))
        (trace (recv (enc (enc s (privk a)) (pubk b))) (send (enc d 
    s)))))"""

    shape_dict = {
        "message_flow": ['init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc (enc s (privk a)) (pubk b-0))) but resp receives (recv (enc (enc s (privk a)) (pubk b)))'],
        "diff_vars": [
            {
                "role": "init",
                "values": {
                    "b": "b-0"
                }
            }
        ],
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (p \"init\" \"c\" z-0 b) (n1 n1) (n2 n2) (a a) (b b) (z 0)"
    }
    shape = ShapeState.from_dict(shape_dict)

    # Provide a minimal ProtocolScoringState for testing
    return ProtocolScoringState(defprotocol=protocol, defgoal="", shapes=[shape])

def test_mod_signals_new_index(ns_protocol_state):
    mvs = MissingVariableSignals()
    mod = ModifyProtocol(role="init", message_locn=1, modified_message="hello")
    index = 0

    mvs = mod_signals(mod, mvs, ns_protocol_state, index)

    # Check that a new ModSignals was created
    assert len(mvs.mods) == 1
    ms = mvs.mods[0]

    assert ms.role_syntax is True
    assert ms.role_in_protocol is True
    assert ms.message_locn_syntax is True
    assert ms.message_locn_in_protocol is True
    assert ms.modified_message_syntax is True
    assert ms.valid_cpsa_mesg is False
    assert ms.mesg_only_contains_diff_vars == 0.0
    assert ms.correct_diff_vars_introduced is False
    assert ms.best_variable_placement is False

def test_mod_signals_existing_index(ns_protocol_state):
    mvs = MissingVariableSignals()
    # Prepopulate with a placeholder ModSignals
    placeholder = ModSignals()
    placeholder.modified_message_syntax = False  # Set to False 
    mvs.mods.append(placeholder)

    mod = ModifyProtocol(role="resp", message_locn=2, modified_message=None)
    index = 0

    mvs = mod_signals(mod, mvs, ns_protocol_state, index)
    ms = mvs.mods[0]

    # Ensure no new ModSignals appended, updated in place
    assert len(mvs.mods) == 1
    assert ms.role_syntax is True
    assert ms.role_in_protocol is True
    assert ms.message_locn_syntax is True
    assert ms.message_locn_in_protocol is True
    # modified_message is None, syntax should be False
    assert ms.modified_message_syntax is False
    assert ms.valid_cpsa_mesg is False
    assert ms.mesg_only_contains_diff_vars == 0.0
    assert ms.correct_diff_vars_introduced is False
    assert ms.best_variable_placement is False


def test_mod_signals_multiple_indices(ns_protocol_state):
    mvs = MissingVariableSignals()
    #placeholder that parses through JSON and syntax correctly
    placeholder1 = ModSignals()
    mvs.mods.append(placeholder1)
    # Prepopulate with a placeholder ModSignals
    placeholder2 = ModSignals()
    placeholder2.modified_message_syntax = False  # Set to False 
    mvs.mods.append(placeholder2)

    assert len(mvs.mods) == 2

    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="hello")
    mod2 = ModifyProtocol(role="resp", message_locn=2, modified_message=None)

    mvs = mod_signals(mod1, mvs, ns_protocol_state, index=0)
    mvs = mod_signals(mod2, mvs, ns_protocol_state, index=1)

    assert len(mvs.mods) == 2

    ms1 = mvs.mods[0]
    ms2 = mvs.mods[1]

    assert ms1.role_syntax is True
    assert ms1.role_in_protocol is True
    assert ms1.message_locn_syntax is True
    assert ms1.message_locn_in_protocol is True
    assert ms1.modified_message_syntax is True
    assert ms1.valid_cpsa_mesg is False
    assert ms1.mesg_only_contains_diff_vars == 0.0
    assert ms1.correct_diff_vars_introduced is False
    assert ms1.best_variable_placement is False

    assert ms2.role_syntax is True
    assert ms2.role_in_protocol is True
    assert ms2.message_locn_syntax is True
    assert ms2.message_locn_in_protocol is True
    assert ms2.modified_message_syntax is False
    assert ms2.valid_cpsa_mesg is False
    assert ms2.mesg_only_contains_diff_vars == 0.0
    assert ms2.correct_diff_vars_introduced is False
    assert ms2.best_variable_placement is False

def test_mv_rewards_1(ns_protocol_state):

    mvs = MissingVariableSignals()
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="hello")
    mod2 = ModifyProtocol(role="resp", message_locn=2, modified_message=None)

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = mv_rewards(ns_protocol_state, ss, mvs)

    assert len(mvs.mods) == 2

    ms1 = mvs.mods[0]
    ms2 = mvs.mods[1]

    assert ms1.role_syntax is True
    assert ms1.role_in_protocol is True
    assert ms1.message_locn_syntax is True
    assert ms1.message_locn_in_protocol is True
    assert ms1.modified_message_syntax is True
    assert ms1.valid_cpsa_mesg is False
    assert ms1.mesg_only_contains_diff_vars == 0.0
    assert ms1.correct_diff_vars_introduced is False
    assert ms1.best_variable_placement is False

    assert ms2.role_syntax is True
    assert ms2.role_in_protocol is True
    assert ms2.message_locn_syntax is True
    assert ms2.message_locn_in_protocol is True
    assert ms2.modified_message_syntax is False
    assert ms2.valid_cpsa_mesg is False
    assert ms2.mesg_only_contains_diff_vars == 0.0
    assert ms2.correct_diff_vars_introduced is False
    assert ms2.best_variable_placement is False

    assert mvs.json_parse is True
    assert mvs.json_is_list is True
    assert mvs.json_is_list_of_dicts is True
    assert mvs.mesg_pair_in_cpsa is False
    assert mvs.mesg_pair_in_analysis is False
    assert mvs.most_desirable_mesg == 0.0

    assert result == 0.225

def test_mv_rewards_2(ns_protocol_state):

    mvs = MissingVariableSignals()
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")
    mod2 = ModifyProtocol(role="resp", message_locn=1, modified_message=None)

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = mv_rewards(ns_protocol_state, ss, mvs)

    assert len(mvs.mods) == 2

    ms1 = mvs.mods[0]
    ms2 = mvs.mods[1]

    assert ms1.role_syntax is True
    assert ms1.role_in_protocol is True
    assert ms1.message_locn_syntax is True
    assert ms1.message_locn_in_protocol is True
    assert ms1.modified_message_syntax is True
    assert ms1.valid_cpsa_mesg is True
    assert ms1.mesg_only_contains_diff_vars == 1.0
    assert ms1.correct_diff_vars_introduced is True
    assert ms1.best_variable_placement is True

    assert ms2.role_syntax is True
    assert ms2.role_in_protocol is True
    assert ms2.message_locn_syntax is True
    assert ms2.message_locn_in_protocol is True
    assert ms2.modified_message_syntax is False
    assert ms2.valid_cpsa_mesg is False
    assert ms2.mesg_only_contains_diff_vars == 0.0
    assert ms2.correct_diff_vars_introduced is False
    assert ms2.best_variable_placement is False

    assert mvs.json_parse is True
    assert mvs.json_is_list is True
    assert mvs.json_is_list_of_dicts is True

    assert mvs.mesg_pair_in_cpsa is True
    assert mvs.mesg_pair_in_analysis is True
    assert mvs.most_desirable_mesg == 1.0

    assert result == 0.75

def test_mv_rewards_3(ns_protocol_state):

    mvs = MissingVariableSignals()
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")
    mod2 = ModifyProtocol(role="resp", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = mv_rewards(ns_protocol_state, ss, mvs)

    assert len(mvs.mods) == 2

    ms1 = mvs.mods[0]
    ms2 = mvs.mods[1]

    assert ms1.role_syntax is True
    assert ms1.role_in_protocol is True
    assert ms1.message_locn_syntax is True
    assert ms1.message_locn_in_protocol is True
    assert ms1.modified_message_syntax is True
    assert ms1.valid_cpsa_mesg is True
    assert ms1.mesg_only_contains_diff_vars == 1.0
    assert ms1.correct_diff_vars_introduced is True
    assert ms1.best_variable_placement is True

    assert ms2.role_syntax is True
    assert ms2.role_in_protocol is True
    assert ms2.message_locn_syntax is True
    assert ms2.message_locn_in_protocol is True
    assert ms2.modified_message_syntax is True
    assert ms2.valid_cpsa_mesg is True
    assert ms2.mesg_only_contains_diff_vars == 1.0
    assert ms2.correct_diff_vars_introduced is True
    assert ms2.best_variable_placement is True

    assert mvs.json_parse is True
    assert mvs.json_is_list is True
    assert mvs.json_is_list_of_dicts is True
    
    assert mvs.mesg_pair_in_cpsa is True
    assert mvs.mesg_pair_in_analysis is True
    assert mvs.most_desirable_mesg == 1.0

    assert result == 1.0

def test_mv_rewards_4(ns_protocol_state):

    mvs = MissingVariableSignals()
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")
    mod2 = ModifyProtocol(role="resp2", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = mv_rewards(ns_protocol_state, ss, mvs)

    assert len(mvs.mods) == 2

    ms1 = mvs.mods[0]
    ms2 = mvs.mods[1]

    assert ms1.role_syntax is True
    assert ms1.role_in_protocol is True
    assert ms1.message_locn_syntax is True
    assert ms1.message_locn_in_protocol is True
    assert ms1.modified_message_syntax is True
    assert ms1.valid_cpsa_mesg is True
    assert ms1.mesg_only_contains_diff_vars == 1.0
    assert ms1.correct_diff_vars_introduced is True
    assert ms1.best_variable_placement is True

    assert ms2.role_syntax is True
    assert ms2.role_in_protocol is False
    assert ms2.message_locn_syntax is True
    assert ms2.message_locn_in_protocol is False
    assert ms2.modified_message_syntax is True
    assert ms2.valid_cpsa_mesg is True
    assert ms2.mesg_only_contains_diff_vars == 0.0
    assert ms2.correct_diff_vars_introduced is False
    assert ms2.best_variable_placement is False

    assert mvs.json_parse is True
    assert mvs.json_is_list is True
    assert mvs.json_is_list_of_dicts is True
    
    assert mvs.mesg_pair_in_cpsa is False
    assert mvs.mesg_pair_in_analysis is False
    assert mvs.most_desirable_mesg == 0.0

    assert result == 0.45

def test_compute_mod_rewards_1(ns_protocol_state):
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")
    mod2 = ModifyProtocol(role="resp2", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    mvs = mv_rewards_signals(ns_protocol_state, ss)

    mod_rewards = []
    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    assert mod_rewards == [14.0, 4.0]

    combo_rewards = compute_across_mods_rewards(mvs)

    assert combo_rewards == 0.0

def test_compute_mod_rewards_2(ns_protocol_state):
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")
    mod2 = ModifyProtocol(role="resp", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    mvs = mv_rewards_signals(ns_protocol_state, ss)

    mod_rewards = []
    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    assert mod_rewards == [14.0, 14.0]

    combo_rewards = compute_across_mods_rewards(mvs)

    assert combo_rewards == 6.0

def test_compute_mod_rewards_3(ns_protocol_state):
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="(enc n1 n2 b (pubk a))")
    mod2 = ModifyProtocol(role="resp", message_locn=1, modified_message="(enc n1 n2 (pubk a))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    mvs = mv_rewards_signals(ns_protocol_state, ss)

    mod_rewards = []
    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    assert mod_rewards == [14.0, 8.0]

    combo_rewards = compute_across_mods_rewards(mvs)

    assert combo_rewards == 6.0

@pytest.fixture
def paywave_2_2_2_protocol_state():
    protocol = """(defprotocol paywave basic
  (defrole reader
    (vars (r c name) (opts nr text) (sel nc mesg))
    (trace (send (cat r opts)) (recv (cat r c sel)) (send (cat r c nr))
      (recv (cat r c nr nc)) (send (enc nr nc opts (privk r)))
      (recv (enc nr nc r sel (privk c))))
    (uniq-orig opts nr))
  (defrole card
    (vars (r c name) (opts nr mesg) (sel nc text))
    (trace (recv (cat r opts)) (send (cat r c sel)) (recv (cat r c nr))
      (send (cat r c nr nc)) (recv (enc nr nc opts (privk r)))
      (send (enc nr nc r sel (privk c))))
    (uniq-orig sel nc)))"""

    shape_dict = {
        "goal_not_satisfied": "(p \"reader\" \"c\" z-0 c) (p \"reader\" \"sel\" z-0 sel) (prec z (idx 1) z-0 (idx 1)) (opts opts) (nr nr) (sel sel-0) (nc nc) (r r) (c c) (z 0)",
        "must_exist_roles": [
        "card",
        "reader"
        ],
        "message_flow": [
        "reader (message 0) --> card (message 0) \t:message authenticated; not encrypted message",
        "reader (message 2) --> card (message 2) \t:message not in agreement, not authenticated; not encrypted message. reader sends (send (cat r c-0 nr)) but card receives (recv (cat r c nr))",
        "card (message 3) --> reader (message 3) \t:message not in agreement, not authenticated; not encrypted message. card sends (send (cat r c nr nc)) but reader receives (recv (cat r c-0 nr nc))",
        "reader (message 4) --> card (message 4) \t:message authenticated; encrypted message"
        ],
        "diff_vars": [
            {
                "role": "reader",
                "values": {
                "sel": "sel",
                "c": "c-0"
                }
            }
        ]
    }
    shape = ShapeState.from_dict(shape_dict)

    # Provide a minimal ProtocolScoringState for testing
    return ProtocolScoringState(defprotocol=protocol, defgoal="", shapes=[shape])

def test_compute_mod_rewards_4(paywave_2_2_2_protocol_state):
    
    mod1 = ModifyProtocol(role="reader", message_locn=4, modified_message="(enc nr nc c opts (privk r))")
    mod2 = ModifyProtocol(role="card", message_locn=4, modified_message="(enc nr nc c opts (privk r))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    mvs = mv_rewards_signals(paywave_2_2_2_protocol_state, ss)

    mod_rewards = []
    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    assert mod_rewards == [14.0, 14.0]

    combo_rewards = compute_across_mods_rewards(mvs)

    assert combo_rewards == 6.0

    result = mv_rewards(paywave_2_2_2_protocol_state, ss, mvs)

    assert result == 1.0

@pytest.fixture
def blanchet_4_protocol_state():
    protocol = """(defprotocol blanchet basic (defrole init (vars (a b name) (s skey) (d payload data)) (trace (send (enc (cat payload (enc s (privk a))) (pubk b))) (recv (enc d s)))) (defrole resp (vars (a b name) (s skey) (d payload data)) (trace (recv (enc (cat payload (enc s (privk a))) (pubk b))) (send (enc d s)))))"""

    shape_dict = {
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (d d) (s s) (a a) (b b) (z 0)",
        "must_exist_roles": [
        "resp",
        "init"
        ],
        "message_flow": [
        "init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc payload-0 (enc s (privk a)) (pubk b-0))) but resp receives (recv (enc payload (enc s (privk a)) (pubk b)))"
        ],
        "diff_vars": [
        {
            "role": "init",
            "values": {
            "payload": "payload-0",
            "b": "b-0"
            }
        }
        ]
    }
    shape = ShapeState.from_dict(shape_dict)

    # Provide a minimal ProtocolScoringState for testing
    return ProtocolScoringState(defprotocol=protocol, defgoal="", shapes=[shape])

@pytest.fixture
def blanchet_4_protocol_state_2_shapes():
    protocol = """(defprotocol blanchet basic (defrole init (vars (a b name) (s skey) (d payload data)) (trace (send (enc (cat payload (enc s (privk a))) (pubk b))) (recv (enc d s)))) (defrole resp (vars (a b name) (s skey) (d payload data)) (trace (recv (enc (cat payload (enc s (privk a))) (pubk b))) (send (enc d s)))))"""

    shape_dict = {
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (d d) (s s) (a a) (b b) (z 0)",
        "must_exist_roles": [
        "resp",
        "init"
        ],
        "message_flow": [
        "init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc payload-0 (enc s (privk a)) (pubk b-0))) but resp receives (recv (enc payload (enc s (privk a)) (pubk b)))"
        ],
        "diff_vars": [
        {
            "role": "init",
            "values": {
            "payload": "payload-0",
            "b": "b-0"
            }
        }
        ]
    }
    shape = ShapeState.from_dict(shape_dict)

    # Provide a minimal ProtocolScoringState for testing
    return ProtocolScoringState(defprotocol=protocol, defgoal="", shapes=[shape, shape])

def test_compute_mod_rewards_5(blanchet_4_protocol_state):
    
    mod1 = ModifyProtocol(role="init", message_locn=0, modified_message="(enc (cat payload (enc s b (privk a))) (pubk b))")
    mod2 = ModifyProtocol(role="resp", message_locn=0, modified_message="(enc (cat payload (enc s b (privk a))) (pubk b))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    mvs = mv_rewards_signals(blanchet_4_protocol_state, ss)

    mod_rewards = []
    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    assert mod_rewards == [14.0, 14.0]

    combo_rewards = compute_across_mods_rewards(mvs)

    assert combo_rewards == 6.0

    result = mv_rewards(blanchet_4_protocol_state, ss, mvs)

    assert result == 1.0

@pytest.fixture
def mesg_protocol_state():
    protocol = """(defprotocol pkinit basic
  (defrole client
    (vars (c t as name) (n2 n1 text) (tc tk data) (tgt mesg) (k ak skey))
    (trace (send (cat (enc tc n2 (privk c)) c t n1))
      (recv
        (cat (enc (enc k n2 (privk as)) (pubk c)) c tgt
          (enc ak n1 tk t k))))
    (uniq-orig n1 n2))
  (defrole auth
    (vars (c t as name) (n2 n1 text) (tc tk tgt data) (k ak skey))
    (trace (recv (cat (enc tc n2 (privk c)) c t n1))
      (send
        (cat (enc (enc k n2 (privk as)) (pubk c)) c (enc ak c tk (ltk as t))
          (enc ak n1 tk t k))))
    (uniq-orig k ak)
    (non-orig (ltk as t))))"""

    shape_dict = {
    "goal_not_satisfied": "(p \"auth\" \"t\" z-0 t) (p \"auth\" \"c\" z-0 c) (p \"auth\" \"n1\" z-0 n1) (p \"auth\" \"ak\" z-0 ak) (p \"auth\" \"tk\" z-0 tk) (p \"auth\" \"tc\" z-0 tc) (uniq-at ak z-0 (idx 1)) (tc tc) (tk tk) (tgt tgt) (k k) (ak ak) (n2 n2) (n1 n1) (c c) (as as) (t t) (z 0)",
    "must_exist_roles": [
      "client",
      "auth"
    ],
    "message_flow": [
      "client (message 0) --> auth (message 0) \t:message not in agreement, not authenticated; encrypted message. client sends (send (cat (enc tc n2 (privk c)) c t n1)) but auth receives (recv (cat (enc tc-0 n2 (privk c-0)) c-0 t-0 n1-0))",
      "auth (message 1) --> client (message 1) \t:message not in agreement, not authenticated; encrypted message. auth sends (send\n        (cat (enc (enc k n2 (privk as)) (pubk c-0)) c-0\n          (enc ak-0 c-0 tk-0 (ltk as t-0))\n          (enc ak-0 n1-0 tk-0 t-0 k))) but client receives (recv\n        (cat (enc (enc k n2 (privk as)) (pubk c)) c tgt\n          (enc ak n1 tk t k)))"
    ],
    "diff_vars": [
      {
        "role": "auth",
        "values": {
          "tc": "tc-0",
          "tk": "tk-0",
          "ak": "ak-0",
          "n1": "n1-0",
          "c": "c-0",
          "t": "t-0"
        }
      }
    ]
    }
    shape = ShapeState.from_dict(shape_dict)

    # Provide a minimal ProtocolScoringState for testing
    return ProtocolScoringState(defprotocol=protocol, defgoal="", shapes=[shape])

def test_compute_mod_rewards_6_mesg(mesg_protocol_state):
    
    mod1 = ModifyProtocol(role="auth", message_locn=1, modified_message="(cat (enc (enc tc k n2 (privk as)) (pubk c)) c (enc ak c tk (ltk as t)) (enc ak n1 tk t k))")
    mod2 = ModifyProtocol(role="client", message_locn=1, modified_message="(cat (enc (enc tc k n2 (privk as)) (pubk c)) c tgt (enc ak n1 tk t k))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    mvs = mv_rewards_signals(mesg_protocol_state, ss)

    mod_rewards = []
    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    assert mod_rewards == [14.0, 14.0]

    combo_rewards = compute_across_mods_rewards(mvs)

    assert combo_rewards == 6.0

    result = mv_rewards(mesg_protocol_state, ss, mvs)

    assert result == 1.0

def test_mv_rewards_6_mesg(mesg_protocol_state):

    mvs = MissingVariableSignals()
    
    mod1 = ModifyProtocol(role="auth", message_locn=1, modified_message="(cat (enc (enc tc k n2 (privk as)) (pubk c)) c (enc ak c tk (ltk as t)) (enc ak n1 tk t k))")
    mod2 = ModifyProtocol(role="client", message_locn=1, modified_message="(cat (enc (enc tc k n2 (privk as)) (pubk c)) c tgt (enc ak n1 tk t k))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = mv_rewards(mesg_protocol_state, ss, mvs)

    assert len(mvs.mods) == 2

    ms1 = mvs.mods[0]
    ms2 = mvs.mods[1]

    assert ms1.role_syntax is True
    assert ms1.role_in_protocol is True
    assert ms1.message_locn_syntax is True
    assert ms1.message_locn_in_protocol is True
    assert ms1.modified_message_syntax is True
    assert ms1.valid_cpsa_mesg is True
    assert ms1.mesg_only_contains_diff_vars == 1.0
    assert ms1.correct_diff_vars_introduced is True
    assert ms1.best_variable_placement is True

    assert ms2.role_syntax is True
    assert ms2.role_in_protocol is True
    assert ms2.message_locn_syntax is True
    assert ms2.message_locn_in_protocol is True
    assert ms2.modified_message_syntax is True
    assert ms2.valid_cpsa_mesg is True
    assert ms2.mesg_only_contains_diff_vars == 1.0
    assert ms2.correct_diff_vars_introduced is True
    assert ms2.best_variable_placement is True

    assert mvs.json_parse is True
    assert mvs.json_is_list is True
    assert mvs.json_is_list_of_dicts is True
    
    assert mvs.mesg_pair_in_cpsa is True
    assert mvs.mesg_pair_in_analysis is True
    assert mvs.most_desirable_mesg == 1.0

    assert result == 1.0

def test_mv_rewards_7_mesg(mesg_protocol_state):

    mvs = MissingVariableSignals()
    
    mod1 = ModifyProtocol(role="auth", message_locn=1, modified_message="(cat (enc (enc tc tk k n2 n1 (privk as)) (pubk c)) c (enc ak c tk (ltk as t)) (enc ak n1 tk t k))")
    mod2 = ModifyProtocol(role="client", message_locn=1, modified_message="(cat (enc (enc tc tk k n2 n1 (privk as)) (pubk c)) c tgt (enc ak n1 tk t k))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = mv_rewards(mesg_protocol_state, ss, mvs)

    assert len(mvs.mods) == 2

    ms1 = mvs.mods[0]
    ms2 = mvs.mods[1]

    assert ms1.role_syntax is True
    assert ms1.role_in_protocol is True
    assert ms1.message_locn_syntax is True
    assert ms1.message_locn_in_protocol is True
    assert ms1.modified_message_syntax is True
    assert ms1.valid_cpsa_mesg is True
    assert ms1.mesg_only_contains_diff_vars == 1.0
    assert ms1.correct_diff_vars_introduced is True
    assert ms1.best_variable_placement is True

    assert ms2.role_syntax is True
    assert ms2.role_in_protocol is True
    assert ms2.message_locn_syntax is True
    assert ms2.message_locn_in_protocol is True
    assert ms2.modified_message_syntax is True
    assert ms2.valid_cpsa_mesg is True
    assert ms2.mesg_only_contains_diff_vars == 1.0
    assert ms2.correct_diff_vars_introduced is True
    assert ms2.best_variable_placement is True

    assert mvs.json_parse is True
    assert mvs.json_is_list is True
    assert mvs.json_is_list_of_dicts is True
    
    assert mvs.mesg_pair_in_cpsa is True
    assert mvs.mesg_pair_in_analysis is True
    assert mvs.most_desirable_mesg == 1.0

    assert result == 1.0

def test_compute_mod_rewards_7(blanchet_4_protocol_state):
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="(enc (cat payload (enc s b (privk a))) (pubk b))")
    mod2 = ModifyProtocol(role="resp", message_locn=1, modified_message="(enc (cat payload (enc s b (privk a))) (pubk b))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    mvs = mv_rewards_signals(blanchet_4_protocol_state, ss)

    mod_rewards = []
    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    assert mod_rewards == [6.0, 6.0]

    combo_rewards = compute_across_mods_rewards(mvs)

    assert combo_rewards == 2.0

    result = mv_rewards(blanchet_4_protocol_state, ss, mvs)

    assert result == 0.4

def test_compute_mod_rewards_multiple_shapes(blanchet_4_protocol_state_2_shapes):
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="(enc (cat payload (enc s b (privk a))) (pubk b))")
    mod2 = ModifyProtocol(role="resp", message_locn=1, modified_message="(enc (cat payload (enc s b (privk a))) (pubk b))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    mvs = mv_rewards_signals(blanchet_4_protocol_state_2_shapes, ss)

    mod_rewards = []
    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    assert mod_rewards == [5.0, 5.0]

    combo_rewards = compute_across_mods_rewards(mvs)

    assert combo_rewards == 0.0

    result = mv_rewards(blanchet_4_protocol_state_2_shapes, ss, mvs)

    assert result == 0.25


def test_suggestion_from_cpsa_diff_builds_expected_modifications(ns_protocol_state):
    original_protocol = ns_protocol_state.defprotocol
    new_protocol = "(defprotocol ns basic\n  (defrole init\n    (vars (a b name) (n1 n2 text))\n    (trace\n     (send (enc n1 a (pubk b)))\n     (recv (enc n1 n2 (pubk a)))\n     (send (enc n2 (pubk b-0)))))\n  (defrole resp\n    (vars (b a name) (n2 n1 text))\n    (trace\n     (recv (enc n1 a (pubk b)))\n     (send (enc n1 n2 (pubk a)))\n     (recv (enc n2 (pubk b)))))\n  (comment \"Needham-Schroeder\"))"

    ss = suggestion_from_cpsa_diff(original_protocol, new_protocol)

    assert len(ss.protocol_modifications) == 1
    assert ss.protocol_modifications[0] == ModifyProtocol(
        role="init",
        message_locn=2,
        modified_message="(enc n2 (pubk b-0))",
    )


def test_mv_rewards_from_cpsa_diff_matches_mv_rewards(ns_protocol_state):
    original_protocol = ns_protocol_state.defprotocol
    shape = ns_protocol_state.shapes[0]
    new_protocol = "(defprotocol ns basic\n  (defrole init\n    (vars (a b name) (n1 n2 text))\n    (trace\n     (send (enc n1 a (pubk b)))\n     (recv (enc n1 n2 (pubk a)))\n     (send (enc n2 (pubk b-0)))))\n  (defrole resp\n    (vars (b a name) (n2 n1 text))\n    (trace\n     (recv (enc n1 a (pubk b)))\n     (send (enc n1 n2 (pubk a)))\n     (recv (enc n2 (pubk b)))))\n  (comment \"Needham-Schroeder\"))"

    ss = SuggestionState(
        protocol_modifications=[
            ModifyProtocol(
                role="init",
                message_locn=2,
                modified_message="(enc n2 (pubk b-0))",
            )
        ]
    )
    expected = mv_rewards(ns_protocol_state, ss, expected_mods=2)

    result, _, _ = mv_rewards_from_cpsa_diff(original_protocol, new_protocol, shape, expected_mods=2)

    assert result == expected

def test_mv_rewards_from_cpsa_diff_matches_mv_rewards2(ns_protocol_state):
    original_protocol = ns_protocol_state.defprotocol
    shape = ns_protocol_state.shapes[0]
    new_protocol = """(defprotocol ns-fixed basic
  (defrole init
    (vars (a b name) (n1 n2 text))
    (trace
      (send (enc n1 a (pubk b)))
      (recv (enc n1 n2 b (pubk a)))
      (send (enc n2 (pubk b)))))
  (defrole resp
    (vars (b a name) (n2 n1 text))
    (trace
      (recv (enc n1 a (pubk b)))
      (send (enc n1 n2 b (pubk a)))
      (recv (enc n2 (pubk b)))))
  (comment "Needham-Schroeder public-key protocol fixed by binding responder identity in message 2"))"""

    ss = SuggestionState(
        protocol_modifications=[
            ModifyProtocol(
                role="init",
                message_locn=1,
                modified_message="(enc n1 n2 b (pubk a))",
            ),
            ModifyProtocol(
                role="resp",
                message_locn=1,
                modified_message="(enc n1 n2 b (pubk a))",
            )
        ]
    )
    expected = mv_rewards(ns_protocol_state, ss, expected_mods=2)

    result, _, _ = mv_rewards_from_cpsa_diff(original_protocol, new_protocol, shape, expected_mods=2)

    assert result == expected

'''def test_mv_rewards_1(blanchet_protocol_state):

    mvs = MissingVariableSignals()
    
    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message="hello")
    mod2 = ModifyProtocol(role="resp", message_locn=2, modified_message=None)

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = mv_rewards(ns_protocol_state, ss, mvs)

    assert len(mvs.mods) == 2

    ms1 = mvs.mods[0]
    ms2 = mvs.mods[1]

    assert ms1.role_syntax is True
    assert ms1.role_in_protocol is True
    assert ms1.message_locn_syntax is True
    assert ms1.message_locn_in_protocol is True
    assert ms1.modified_message_syntax is True
    assert ms1.valid_cpsa_mesg is False
    assert ms1.mesg_only_contains_diff_vars == 0.0
    assert ms1.correct_diff_vars_introduced is False
    assert ms1.best_variable_placement is False

    assert ms2.role_syntax is True
    assert ms2.role_in_protocol is True
    assert ms2.message_locn_syntax is True
    assert ms2.message_locn_in_protocol is True
    assert ms2.modified_message_syntax is False
    assert ms2.valid_cpsa_mesg is False
    assert ms2.mesg_only_contains_diff_vars == 0.0
    assert ms2.correct_diff_vars_introduced is False
    assert ms2.best_variable_placement is False

    assert mvs.json_parse is True
    assert mvs.json_is_list is True
    assert mvs.json_is_list_of_dicts is True
    assert mvs.mesg_pair_in_cpsa is False
    assert mvs.mesg_pair_in_analysis is False
    assert mvs.most_desirable_mesg == 0.0

    assert result == 0.225'''
