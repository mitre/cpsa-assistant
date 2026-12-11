# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest
from cpsa_assistant.common.state import ProtocolState, GoalState, SuggestionState, ModifyProtocol


ns = """(defprotocol ns basic
        (defrole init
            (vars (a b name) (n1 n2 text))
            (trace
                (send (enc n1 a (pubk b)))
                (recv (enc n1 n2 (pubk a)))
                (send (enc n2 (pubk b)))))
        (defrole resp
            (vars (b a name) (n2 n1 text))
            (trace
                (recv (enc n1 a (pubk b)))
                (send (enc n1 n2 (pubk a)))
                (recv (enc n2 (pubk b)))))
        (comment "Needham-Schroeder"))"""

bl = """(defprotocol blanchet basic
        (defrole init
            (vars (a b name) (s skey) (d data))
            (trace
                (send (enc (enc s (privk a)) (pubk b)))
                (recv (enc d s))))
        (defrole resp
            (vars (a b name) (s skey) (d data))
            (trace
                (recv (enc (enc s (privk a)) (pubk b)))
                (send (enc d s))))
        (comment "Blanchet's protocol using named asymmetric keys"))"""

ns_goal = """(defgoal ns
  (forall ((b name) (n1 text) (z0 strd))
    (implies
     (and (p "init" z0 3)
      (p "init" "n1" z0 n1) (p "init" "b" z0 b)
      (non (privk b)) (uniq n1))
     (exists ((z1 strd))
	     (and (p "resp" z1 2) (p "resp" "b" z1 b)))))
  (comment "Initiator point of view")
  (comment "Authentication goal: agreement on name b"))"""

bl_goal = """(defgoal blanchet
  (forall ((d data) (s skey) (a b name) (z strd))
    (implies
      (and (p "init" z 2) (p "init" "d" z d) (p "init" "s" z s)
        (p "init" "a" z a) (p "init" "b" z b) (non (privk b))
        (uniq-at s z 0))
      (exists ((z-0 strd))
        (and (p "resp" z-0 2) (p "resp" "d" z-0 d) (p "resp" "s" z-0 s)
          (p "resp" "a" z-0 a) (p "resp" "b" z-0 b) (prec z 0 z-0 0)
          (prec z-0 1 z 1))))))"""

pw = """(defprotocol paywave basic
  (defrole reader
    (vars (r c name) (opts nr text) (sel nc mesg))
    (trace (send (cat r opts)) (recv (cat r c sel)) (send (cat r c nr))
      (recv (cat r c nr nc)) (send (enc nr nc (privk r)))
      (recv (enc nr nc (privk c))))
    (uniq-orig nr))
  (defrole card
    (vars (r c name) (opts nr mesg) (sel nc text))
    (trace (recv (cat r opts)) (send (cat r c sel)) (recv (cat r c nr))
      (send (cat r c nr nc)) (recv (enc nr nc (privk r)))
      (send (enc nr nc (privk c))))
    (uniq-orig nc)))"""

pw_goal = """(defgoal paywave
  (forall ((opts nr mesg) (sel nc text) (r c name) (z strd))
    (implies
      (and (p "card" z 6) (p "card" "opts" z opts) (p "card" "nr" z nr)
        (p "card" "sel" z sel) (p "card" "nc" z nc) (p "card" "r" z r)
        (p "card" "c" z c) (non (privk r)) (non (privk c))
        (uniq-at nc z 3))
      (exists ((z-0 strd))
        (and (p "reader" z-0 5)
          (p "reader" "sel" z-0 sel) (p "reader" "nc" z-0 nc)
          (p "reader" "opts" z-0 opts) (p "reader" "nr" z-0 nr)
          (p "reader" "r" z-0 r) (p "reader" "c" z-0 c)
          (prec z 3 z-0 3) (prec z-0 2 z 2)
          (prec z-0 4 z 4))))))"""

hd = """(defprotocol hd basic
  (defrole init
    (vars (n data) (b a name))
    (trace (send (enc (enc n (privk a)) (pubk b)))
	   (recv n))
    (uniq-orig n))
  (defrole resp
    (vars (n data) (b a name))
    (trace (recv (enc (enc n (privk a)) (pubk b)))
	   (send n))))"""

pk = """(defprotocol pkinit basic
  (defrole client
    (vars (c t as name) (n2 n1 text) (tc tk tgt data) (k ak skey))
    (trace (send (cat (enc tc n2 (privk c)) c t n1))
      (recv
        (cat (enc (enc k n2 (privk as)) (pubk c)) c tgt
          (enc ak n1 tk t k))))
    (uniq-orig n1 n2))
  (defrole auth
    (vars (c t as name) (n2 n1 text) (tc tk tgt data) (k ak skey))
    (trace (recv (cat (enc tc n2 (privk c)) c t n1))
      (send
        (cat (enc (enc k n2 (privk as)) (pubk c)) c tgt
          (enc ak n1 tk t k))))
    (uniq-orig k ak)))"""


@pytest.fixture
def protocol_states():
    ns_state = ProtocolState(
        file_name="ns",
        defprotocol=ns,
        goals=[
            GoalState(
                defgoal=ns_goal,
                goal_type="authentication",
                suggestions=[
                    SuggestionState(
                        suggestion_type="missing_vars",
                        protocol_modifications=[
                            ModifyProtocol(role="init", message_locn=1, modified_message="(enc n1 n2 b (pubk a))"),
                            ModifyProtocol(role="resp", message_locn=1, modified_message="(enc n1 n2 b (pubk a))"),
                        ],
                    )
                ],
            )
        ],
    )

    bl_state = ProtocolState(
        file_name="blanchet",
        defprotocol=bl,
        goals=[
            GoalState(
                defgoal=bl_goal,
                goal_type="authentication",
                suggestions=[
                    SuggestionState(
                        suggestion_type="missing_vars",
                        protocol_modifications=[
                            ModifyProtocol(role="init", message_locn=0, modified_message="(enc (enc s b (privk a)) (pubk b))"),
                            ModifyProtocol(role="resp", message_locn=0, modified_message="(enc (enc s b (privk a)) (pubk b))"),
                        ]
                    )
                ],
            )
        ],
    )

    pw_state = ProtocolState(
        file_name="paywave",
        defprotocol=pw,
        goals=[
            GoalState(
                defgoal=pw_goal,
                goal_type="authentication",
                suggestions=[
                    SuggestionState(
                        suggestion_type="missing_vars",
                        rationale="example",
                        protocol_modifications=[
                            ModifyProtocol(role="card", message_locn=5, modified_message="(enc nr nc opts (privk c))"),
                            ModifyProtocol(role="reader", message_locn=5, modified_message="(enc nr nc opts (privk c))"),
                        ]
                    )
                ],
            )
        ],
    )

    hd_state = ProtocolState(
        file_name="hd",
        defprotocol=hd,
        goals=[]
    )

    pk_state = ProtocolState(
        file_name="pkinit",
        defprotocol=pk,
        goals=[]
    )

    return [ns_state, bl_state, pw_state, hd_state, pk_state]



