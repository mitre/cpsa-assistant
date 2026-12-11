# © 2026 The MITRE Corporation. All Rights Reserved.

from cpsa_assistant.augment_data.interleavings.merge_protocols import (
    change_vars_prot,
    all_interleavings,
    merge_protocols
)
from cpsa_assistant.augment_data.interleavings.mappings import(
   change_vars_goal
)

# command to run test: uv run pytest -s "test/augment_data/interleavings/test_change_vars.py"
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

def test_change_vars():
    new_ns, ns_suffix, map = change_vars_prot(ns, 0)
    assert new_ns == "(defprotocol ns basic (defrole init (vars (a_5 b_4 name) (n1_7 n2_6 text)) (trace (send (enc n1_7 a_5 (pubk b_4))) (recv (enc n1_7 n2_6 (pubk a_5))) (send (enc n2_6 (pubk b_4))))) (defrole resp (vars (b_4 a_5 name) (n2_6 n1_7 text)) (trace (recv (enc n1_7 a_5 (pubk b_4))) (send (enc n1_7 n2_6 (pubk a_5))) (recv (enc n2_6 (pubk b_4))))) (comment \"Needham-Schroeder\"))"

    new_ns_goal = change_vars_goal(ns_goal, map)
    assert new_ns_goal == "(defgoal ns (forall ((b name) (n1 text) (z0 strd)) (implies (and (p \"init\" z0 3) (p \"init\" \"n1_7\" z0 n1) (p \"init\" \"b_4\" z0 b) (non (privk b)) (uniq n1)) (exists ((z1 strd)) (and (p \"resp\" z1 2) (p \"resp\" \"b_4\" z1 b))))) (comment \"Initiator point of view\") (comment \"Authentication goal: agreement on name b\"))"


    new_bl, bl_suffix, map = change_vars_prot(bl, ns_suffix)
    assert new_bl == "(defprotocol blanchet basic (defrole init (vars (a_12 b_13 name) (s_14 skey) (d_15 data)) (trace (send (enc (enc s_14 (privk a_12)) (pubk b_13))) (recv (enc d_15 s_14)))) (defrole resp (vars (a_12 b_13 name) (s_14 skey) (d_15 data)) (trace (recv (enc (enc s_14 (privk a_12)) (pubk b_13))) (send (enc d_15 s_14)))) (comment \"Blanchet's protocol using named asymmetric keys\"))"

    new_bl_goal = change_vars_goal(bl_goal, map)
    assert new_bl_goal == "(defgoal blanchet (forall ((d data) (s skey) (a b name) (z strd)) (implies (and (p \"init\" z 2) (p \"init\" \"d_15\" z d) (p \"init\" \"s_14\" z s) (p \"init\" \"a_12\" z a) (p \"init\" \"b_13\" z b) (non (privk b)) (uniq-at s z 0)) (exists ((z-0 strd)) (and (p \"resp\" z-0 2) (p \"resp\" \"d_15\" z-0 d) (p \"resp\" \"s_14\" z-0 s) (p \"resp\" \"a_12\" z-0 a) (p \"resp\" \"b_13\" z-0 b) (prec z 0 z-0 0) (prec z-0 1 z 1))))))"

def test_all_interleavings():
    res = all_interleavings([1,2], [3,4])
    assert res == [[1, 2, 3, 4], [1, 3, 2, 4], [1, 3, 4, 2], [3, 1, 2, 4], [3, 1, 4, 2], [3, 4, 1, 2]]

def test_merge_protocols_len():
  merged = merge_protocols(hd, pk)

  assert len(merged.prots) == 72
