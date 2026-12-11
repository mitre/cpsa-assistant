# © 2026 The MITRE Corporation. All Rights Reserved.

from cpsa_assistant.score.generate_cpsa_with_suggestion_and_score import score, generate_cpsa_with_suggestion_and_score
from cpsa_assistant.score.generate_cpsa_with_suggestion import generate_cpsa_with_suggestion
from cpsa_assistant.score.check_suggestion import check_goals
from cpsa_assistant.common.state import ModifyProtocol, SuggestionState, ShapeState, DiffVar, ProtocolScoringState, GoalState
from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_and_parse_analysis

def test_generate_cpsa_with_suggestion():
    
    orig_analysis = ProtocolScoringState(
        defprotocol='(defprotocol blanchet basic (defrole init (vars (a b name) (s skey) (d payload data)) (trace (send (cat payload (enc (enc s (privk a)) (pubk b)))) (recv (enc d s)))) (defrole resp (vars (a b name) (s skey) (d payload data)) (trace (recv (cat payload (enc (enc s (privk a)) (pubk b)))) (send (enc d s)))))',
        defgoal='''(defgoal blanchet
            (forall ((d data) (s skey) (a b name) (z strd))
                (implies
                (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s)
                    (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a))
                    (non (privk b)) (uniq s))
                (exists ((z-0 strd))
                    (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a)
                    (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0))))))''',
        shapes=[ShapeState(
            must_exist_roles=['resp', 'init'],
            message_flow=['init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (cat payload-0 (enc (enc s (privk a)) (pubk b-0)))) but resp receives (recv (cat payload (enc (enc s (privk a)) (pubk b))))'],
            diff_vars=[DiffVar(role='init', values={'payload': 'payload-0', 'b': 'b-0'})],
            goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'
        )]
    )

    mod1 = ModifyProtocol(role="init", message_locn=0, modified_message="(cat payload (enc (enc s b (privk a)) (pubk b)))")
    mod2 = ModifyProtocol(role="resp", message_locn=0, modified_message="(cat payload (enc (enc s b (privk a)) (pubk b)))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = generate_cpsa_with_suggestion(orig_analysis, ss)

    # ---- core type check ----
    assert isinstance(result, GoalState)

    # ---- goal metadata ----
    assert result.goal_type == "authentication"
    assert result.goal_satisfied_in_all_shapes is True

    # ---- shapes exist ----
    assert len(result.shapes) == 1
    shape = result.shapes[0]

    # ---- roles preserved ----
    assert set(shape.must_exist_roles) == {"init", "resp"}

    # ---- diff vars tightened correctly ----
    assert len(shape.diff_vars) == 1
    diff = shape.diff_vars[0]
    assert diff.role == "init"
    assert diff.values == {"payload": "payload-0"}

def test_generate_cpsa_with_suggestion_and_score():
    
    orig_analysis = ProtocolScoringState(
        defprotocol='(defprotocol blanchet basic (defrole init (vars (a b name) (s skey) (d payload data)) (trace (send (cat payload (enc (enc s (privk a)) (pubk b)))) (recv (enc d s)))) (defrole resp (vars (a b name) (s skey) (d payload data)) (trace (recv (cat payload (enc (enc s (privk a)) (pubk b)))) (send (enc d s)))))',
        defgoal='''(defgoal blanchet
            (forall ((d data) (s skey) (a b name) (z strd))
                (implies
                (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s)
                    (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a))
                    (non (privk b)) (uniq s))
                (exists ((z-0 strd))
                    (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a)
                    (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0))))))''',
        shapes=[ShapeState(
            must_exist_roles=['resp', 'init'],
            message_flow=['init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (cat payload-0 (enc (enc s (privk a)) (pubk b-0)))) but resp receives (recv (cat payload (enc (enc s (privk a)) (pubk b))))'],
            diff_vars=[DiffVar(role='init', values={'payload': 'payload-0', 'b': 'b-0'})],
            goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'
        )]
    )

    mod1 = ModifyProtocol(role="init", message_locn=0, modified_message="(cat payload (enc (enc s b (privk a)) (pubk b)))")
    mod2 = ModifyProtocol(role="resp", message_locn=0, modified_message="(cat payload (enc (enc s b (privk a)) (pubk b)))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    new_analysis = ProtocolScoringState(
        defprotocol=(
            '(defprotocol blanchet basic (defrole init (vars (a b name) (s skey) (d payload data)) (trace (send (cat payload (enc (enc s b (privk a)) (pubk b)))) (recv (enc d s)))) (defrole resp (vars (a b name) (s skey) (d payload data)) (trace (recv (cat payload (enc (enc s b (privk a)) (pubk b)))) (send (enc d s)))))'
        ),
        defgoal=(
            '(defgoal blanchet (forall ((d data) (s skey) (a b name) (z strd)) (implies (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s) (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a)) (non (privk b)) (uniq s)) (exists ((z-0 strd)) (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a) (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0)))))))'
        ),
        goal_type='authentication',
        goal_satisfied_in_all_shapes=True,
        listener_vars=[],
        shapes=[
            ShapeState(
                must_exist_roles=['resp', 'init'],
                message_flow=[
                    'init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (cat payload-0 (enc (enc s b (privk a)) (pubk b)))) but resp receives (recv (cat payload (enc (enc s b (privk a)) (pubk b))))'
                ],
                diff_vars=[
                    DiffVar(role='init', values={'payload': 'payload-0'})
                ],
                goal_not_satisfied=None
            )
        ]
    )

    result = score(orig_analysis, new_analysis, ss)

    assert result == 1  # Expecting an improvement score

def test_generate_cpsa_with_suggestion_2():
    
    orig_analysis = ProtocolScoringState(
        defprotocol='(defprotocol blanchet basic (defrole init (vars (a b name) (s skey) (d payload data)) (trace (send (cat payload (enc (enc s (privk a)) (pubk b)))) (recv (enc d s)))) (defrole resp (vars (a b name) (s skey) (d payload data)) (trace (recv (cat payload (enc (enc s (privk a)) (pubk b)))) (send (enc d s)))))',
        defgoal='''(defgoal blanchet
            (forall ((d data) (s skey) (a b name) (z strd))
                (implies
                (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s)
                    (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a))
                    (non (privk b)) (uniq s))
                (exists ((z-0 strd))
                    (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a)
                    (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0))))))''',
        shapes=[ShapeState(
            must_exist_roles=['resp', 'init'],
            message_flow=['init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (cat payload-0 (enc (enc s (privk a)) (pubk b-0)))) but resp receives (recv (cat payload (enc (enc s (privk a)) (pubk b))))'],
            diff_vars=[DiffVar(role='init', values={'payload': 'payload-0', 'b': 'b-0'})],
            goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'
        )]
    )

    mod1 = ModifyProtocol(role="init", message_locn=0, modified_message="(cat payload (enc (enc s (privk a)) (pubk b)))")
    mod2 = ModifyProtocol(role="resp", message_locn=0, modified_message="(cat payload (enc (enc s (privk a)) (pubk b)))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    new_analysis = generate_cpsa_with_suggestion(orig_analysis, ss)

    # ---- core type check ----
    assert isinstance(new_analysis, GoalState)

    # ---- goal metadata ----
    assert new_analysis.goal_type == "authentication"
    assert new_analysis.goal_satisfied_in_all_shapes is False

    # ---- shapes don't exist ----
    assert len(new_analysis.shapes) == 1

    result = score(orig_analysis, new_analysis, ss)

    assert result == 0  # No change 

def test_generate_cpsa_with_suggestion_3():
    
    orig_analysis = ProtocolScoringState(
        defprotocol='(defprotocol blanchet basic (defrole init (vars (a b name) (s skey) (d payload data)) (trace (send (cat payload (enc (enc s (privk a)) (pubk b)))) (recv (enc d s)))) (defrole resp (vars (a b name) (s skey) (d payload data)) (trace (recv (cat payload (enc (enc s (privk a)) (pubk b)))) (send (enc d s)))))',
        defgoal='''(defgoal blanchet
            (forall ((d data) (s skey) (a b name) (z strd))
                (implies
                (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s)
                    (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a))
                    (non (privk b)) (uniq s))
                (exists ((z-0 strd))
                    (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a)
                    (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0))))))''',
        shapes=[ShapeState(
            must_exist_roles=['resp', 'init'],
            message_flow=['init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (cat payload-0 (enc (enc s (privk a)) (pubk b-0)))) but resp receives (recv (cat payload (enc (enc s (privk a)) (pubk b))))'],
            diff_vars=[DiffVar(role='init', values={'payload': 'payload-0', 'b': 'b-0'})],
            goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'
        )]
    )

    mod1 = ModifyProtocol(role="init", message_locn=0, modified_message="(enc (enc s b payload(privk a)) (pubk b))")
    mod2 = ModifyProtocol(role="resp", message_locn=0, modified_message="(enc (enc s b payload(privk a)) (pubk b))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    new_analysis = generate_cpsa_with_suggestion(orig_analysis, ss)

    # ---- core type check ----
    assert isinstance(new_analysis, GoalState)

    # ---- goal metadata ----
    assert new_analysis.goal_type == "authentication"
    assert new_analysis.goal_satisfied_in_all_shapes is True

    # ---- shapes exist ----
    assert len(new_analysis.shapes) == 1
    shape = new_analysis.shapes[0]

    # ---- roles preserved ----
    assert set(shape.must_exist_roles) == {"init", "resp"}

    # ---- diff vars tightened correctly ----
    assert len(shape.diff_vars) == 1
    diff = shape.diff_vars[0]
    assert diff.role == "init"
    assert diff.values == ['None']

    result = score(orig_analysis, new_analysis, ss)

    assert result == 1  # Expecting an improvement score

def test_score_goals_1():
    orig_analysis = GoalState(
        shapes=[ShapeState(
            goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'
        )]
    )

    new_analysis = GoalState(
        shapes=[
            ShapeState(
                goal_not_satisfied=None
            )
        ]
    )

    assert check_goals(orig_analysis, new_analysis) == 1

def test_score_goals_2():
    orig_analysis = GoalState(
        shapes=[ShapeState(
            goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'
        )]
    )

    new_analysis = GoalState(
        shapes=[
            ShapeState(
                goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'
            )
        ]
    )

    assert check_goals(orig_analysis, new_analysis) == 0

def test_generate_cpsa_with_suggestion_4_worse_score():
    
    orig_analysis = ProtocolScoringState(
        defprotocol='(defprotocol blanchet basic (defrole init (vars (a b name) (s skey) (d payload data)) (trace (send (cat payload (enc (enc s (privk a)) (pubk b)))) (recv (enc d s)))) (defrole resp (vars (a b name) (s skey) (d payload data)) (trace (recv (cat payload (enc (enc s (privk a)) (pubk b)))) (send (enc d s)))))',
        defgoal='''(defgoal blanchet
            (forall ((d data) (s skey) (a b name) (z strd))
                (implies
                (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s)
                    (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a))
                    (non (privk b)) (uniq s))
                (exists ((z-0 strd))
                    (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a)
                    (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0))))))''',
        shapes=[ShapeState(
            must_exist_roles=['resp', 'init'],
            message_flow=['init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (cat payload-0 (enc (enc s (privk a)) (pubk b-0)))) but resp receives (recv (cat payload (enc (enc s (privk a)) (pubk b))))'],
            diff_vars=[DiffVar(role='init', values={'payload': 'payload-0', 'b': 'b-0'})],
            goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'
        )]
    )

    mod1 = ModifyProtocol(role="init", message_locn=0, modified_message="(cat payload (enc (enc s a (privk a)) (pubk b)))")
    mod2 = ModifyProtocol(role="resp", message_locn=0, modified_message="(cat payload (enc (enc s a (privk a)) (pubk b)))")

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    new_analysis = generate_cpsa_with_suggestion(orig_analysis, ss)

    # ---- core type check ----
    assert isinstance(new_analysis, GoalState)

    # ---- goal metadata ----
    assert new_analysis.goal_type == "authentication"
    assert new_analysis.goal_satisfied_in_all_shapes is False

    # ---- shapes don't exist ----
    assert len(new_analysis.shapes) == 1

    result = score(orig_analysis, new_analysis, ss)

    assert result == 0  # No change

def test_generate_cpsa_with_suggestion_better_score10():
    protocol = '(defprotocol paywave basic\n  (defrole reader\n    (vars (r c name) (opts nr text) (sel nc mesg))\n    (trace (send (cat r opts)) (recv (cat r c sel)) (send (cat r c nr))\n      (recv (cat r c nr nc)) (send (enc nr nc opts (privk r)))\n      (recv (enc nr nc r sel (privk c))))\n    (uniq-orig opts nr))\n  (defrole card\n    (vars (r c name) (opts nr mesg) (sel nc text))\n    (trace (recv (cat r opts)) (send (cat r c sel)) (recv (cat r c nr))\n      (send (cat r c nr nc)) (recv (enc nr nc opts (privk r)))\n      (send (enc nr nc r sel (privk c))))\n    (uniq-orig sel nc)))'

    goal='(defgoal paywave\n  (forall ((opts nr mesg) (sel nc text) (r c name) (z strd))\n    (implies\n      (and (p "card" z 6) (p "card" "opts" z opts) (p "card" "nr" z nr)\n        (p "card" "sel" z sel) (p "card" "nc" z nc) (p "card" "r" z r)\n        (p "card" "c" z c) (non (privk r)) (non (privk c))\n        (uniq-at sel z 1) (uniq-at nc z 3))\n      (exists ((z-0 strd))\n        (and (p "reader" z-0 5)\n          (p "reader" "sel" z-0 sel) (p "reader" "nc" z-0 nc)\n          (p "reader" "opts" z-0 opts) (p "reader" "nr" z-0 nr)\n          (p "reader" "r" z-0 r) (p "reader" "c" z-0 c) (prec z 1 z-0 1)\n          (prec z 3 z-0 3) (prec z-0 0 z 0) (prec z-0 2 z 2)\n          (prec z-0 4 z 4))))))'
    
    orig_analysis = ProtocolScoringState(
        defprotocol=protocol,
        defgoal=goal,
        shapes=[run_and_parse_analysis(
                    protocol,
                    goal,
                ).shapes[0]])

    mod1 = ModifyProtocol(role="reader", message_locn=4, modified_message='(enc nr nc opts c (privk r))')
    mod2 = ModifyProtocol(role="card", message_locn=4, modified_message='(enc nr nc opts c (privk r))')

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    new_analysis = generate_cpsa_with_suggestion(orig_analysis, ss)

    # ---- core type check ----
    assert isinstance(new_analysis, GoalState)

    # ---- goal metadata ----
    assert new_analysis.goal_type == "authentication"
    assert new_analysis.goal_satisfied_in_all_shapes is False

    # ---- shapes don't exist ----
    assert len(new_analysis.shapes) == 1

    result = score(orig_analysis, new_analysis, ss)

    assert result == 1  # improvement

def test_generate_cpsa_with_suggestion_worse_score_mult_shapes():
    protocol = '''(defprotocol paywave basic
  (defrole reader
    (vars
      (r c name)
      (opts nr text)
      (sel nc mesg))
    (trace
      (send (cat r opts))
      (recv (cat r c sel))
      (send (cat r c nr))
      (recv (cat r c nr nc))
      (send (enc nr nc (privk r)))
      (recv (enc nr nc r (privk c))))
    (uniq-orig nr))

  (defrole card
    (vars
      (r c name)
      (opts nr mesg)
      (sel nc text))
    (trace
      (recv (cat r opts))
      (send (cat r c sel))
      (recv (cat r c nr))
      (send (cat r c nr nc))
      (recv (enc nr nc (privk r)))
      (send (enc nr nc r (privk c))))
    (uniq-orig nc)))'''

    goal='''(defgoal paywave
  (forall
    ((sel nc mesg)
     (opts nr text)
     (r c name)
     (z strd))

    (implies
      (and
        (p "reader" z 6)
        (p "reader" "sel" z sel)
        (p "reader" "nc" z nc)
        (p "reader" "opts" z opts)
        (p "reader" "nr" z nr)
        (p "reader" "r" z r)
        (p "reader" "c" z c)
        (non (privk r))
        (non (privk c))
        (uniq-at nr z 2))

      (exists
        ((z-0 strd))
        (and
          (p "card" z-0 6)
          (p "card" "opts" z-0 opts)
          (p "card" "nr" z-0 nr)
          (p "card" "sel" z-0 sel)
          (p "card" "nc" z-0 nc)
          (p "card" "r" z-0 r)
          (p "card" "c" z-0 c)
          (prec z 2 z-0 2)
          (prec z 4 z-0 4)
          (prec z-0 3 z 3)
          (prec z-0 5 z 5))))))'''
    
    orig_analysis = ProtocolScoringState(
        defprotocol=protocol,
        defgoal=goal,
        shapes=[run_and_parse_analysis(
                    protocol,
                    goal,
                ).shapes[0]])

    mod1 = ModifyProtocol(role="reader", message_locn=4, modified_message='(enc (cat nr nc sel) (privk r))')
    mod2 = ModifyProtocol(role="card", message_locn=4, modified_message='(enc (cat nr nc sel) (privk r))')

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    new_analysis = generate_cpsa_with_suggestion(orig_analysis, ss)

    # ---- core type check ----
    assert isinstance(new_analysis, GoalState)

    # ---- goal metadata ----
    assert new_analysis.goal_type == "authentication"
    assert new_analysis.goal_satisfied_in_all_shapes is False

    # ---- shapes don't exist ----
    assert len(new_analysis.shapes) != 1

    result = score(orig_analysis, new_analysis, ss)
    
    assert result == -1  # worse shape

def test_generate_cpsa_with_suggestion_better_score11():
    protocol = '''(defprotocol paywave basic
  (defrole reader
    (vars
      (r c name)
      (opts nr text)
      (sel nc mesg))
    (trace
      (send (cat r opts))
      (recv (cat r c sel))
      (send (cat r c nr))
      (recv (cat r c nr nc))
      (send (enc nr nc (privk r)))
      (recv (enc nr nc r (privk c))))
    (uniq-orig nr))

  (defrole card
    (vars
      (r c name)
      (opts nr mesg)
      (sel nc text))
    (trace
      (recv (cat r opts))
      (send (cat r c sel))
      (recv (cat r c nr))
      (send (cat r c nr nc))
      (recv (enc nr nc (privk r)))
      (send (enc nr nc r (privk c))))
    (uniq-orig nc)))'''

    goal='''(defgoal paywave
  (forall
    ((sel nc mesg)
     (opts nr text)
     (r c name)
     (z strd))

    (implies
      (and
        (p "reader" z 6)
        (p "reader" "sel" z sel)
        (p "reader" "nc" z nc)
        (p "reader" "opts" z opts)
        (p "reader" "nr" z nr)
        (p "reader" "r" z r)
        (p "reader" "c" z c)
        (non (privk r))
        (non (privk c))
        (uniq-at nr z 2))

      (exists
        ((z-0 strd))
        (and
          (p "card" z-0 6)
          (p "card" "opts" z-0 opts)
          (p "card" "nr" z-0 nr)
          (p "card" "sel" z-0 sel)
          (p "card" "nc" z-0 nc)
          (p "card" "r" z-0 r)
          (p "card" "c" z-0 c)
          (prec z 2 z-0 2)
          (prec z 4 z-0 4)
          (prec z-0 3 z 3)
          (prec z-0 5 z 5))))))'''
    
    orig_analysis = ProtocolScoringState(
        defprotocol=protocol,
        defgoal=goal,
        shapes=[run_and_parse_analysis(
                    protocol,
                    goal,
                ).shapes[0]])

    mod1 = ModifyProtocol(role="reader", message_locn=4, modified_message='(enc (cat nr nc sel opts) (privk r))')
    mod2 = ModifyProtocol(role="card", message_locn=4, modified_message='(enc (cat nr nc sel opts) (privk r))')

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    new_analysis = generate_cpsa_with_suggestion(orig_analysis, ss)

    # ---- core type check ----
    assert isinstance(new_analysis, GoalState)

    # ---- goal metadata ----
    assert new_analysis.goal_type == "authentication"
    assert new_analysis.goal_satisfied_in_all_shapes is True

    # ---- shapes don't exist ----
    assert len(new_analysis.shapes) == 1

    result = score(orig_analysis, new_analysis, ss)
    
    assert result == 1 

def test_generate_cpsa_with_suggestion_better_score112():
    protocol = '''(defprotocol ns_hash basic  (defrole init    (vars (n1 n2 data) (a b name))    (trace     (send (enc n1 a (pubk b)))     (recv (cat (hash n1) (enc n2 (pubk a))))     (send (hash n2))))  (defrole resp    (vars (n1 n2 data) (a b name))    (trace     (recv (enc n1 a (pubk b)))     (send (cat (hash n1) (enc n2 (pubk a))))     (recv (hash n2)))))'''

    goal='''(defgoal ns_hash\n  (forall ((n2 data) (a b name) (z strd))    (implies      (and (p "resp" z 3) (p "resp" "n2" z n2)         (p "resp" "b" z b) (p "resp" "a" z a) (non (privk a))        (non (privk b)) (uniq-at n2 z 1))      (exists ((z-0 strd))        (and (p "init" z-0 3)           (p "init" "n2" z-0 n2) (p "init" "a" z-0 a)          (p "init" "b" z-0 b) (prec z 1 z-0 1) (prec z-0 2 z 2))))))'''
    
    orig_analysis = ProtocolScoringState(
        defprotocol=protocol,
        defgoal=goal,
        shapes=[run_and_parse_analysis(
                    protocol,
                    goal,
                ).shapes[0]])

    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message='(cat (hash n1) (enc n2 b (pubk a)))')
    mod2 = ModifyProtocol(role="resp", message_locn=1, modified_message='(cat (hash n1) (enc n2 b (pubk a)))')

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    new_analysis = generate_cpsa_with_suggestion(orig_analysis, ss)

    # ---- core type check ----
    assert isinstance(new_analysis, GoalState)

    # ---- goal metadata ----
    assert new_analysis.goal_type == "authentication"
    assert new_analysis.goal_satisfied_in_all_shapes is False

    # ---- shapes don't exist ----
    assert len(new_analysis.shapes) == 2

    result = score(orig_analysis, new_analysis, ss)
    
    assert result == -1

def test_generate_cpsa_None():
    orig_analysis = None
    ss = None

    result = generate_cpsa_with_suggestion_and_score(orig_analysis, ss)
    
    assert result == -1

def test_generate_cpsa_None_ss():

    protocol = '''(defprotocol ns_hash basic  (defrole init    (vars (n1 n2 data) (a b name))    (trace     (send (enc n1 a (pubk b)))     (recv (cat (hash n1) (enc n2 (pubk a))))     (send (hash n2))))  (defrole resp    (vars (n1 n2 data) (a b name))    (trace     (recv (enc n1 a (pubk b)))     (send (cat (hash n1) (enc n2 (pubk a))))     (recv (hash n2)))))'''
    
    goal='''(defgoal ns_hash\n  (forall ((n2 data) (a b name) (z strd))    (implies      (and (p "resp" z 3) (p "resp" "n2" z n2)         (p "resp" "b" z b) (p "resp" "a" z a) (non (privk a))        (non (privk b)) (uniq-at n2 z 1))      (exists ((z-0 strd))        (and (p "init" z-0 3)           (p "init" "n2" z-0 n2) (p "init" "a" z-0 a)          (p "init" "b" z-0 b) (prec z 1 z-0 1) (prec z-0 2 z 2))))))'''
    
    orig_analysis = ProtocolScoringState(
        defprotocol=protocol,
        defgoal=goal,
        shapes=[run_and_parse_analysis(
                    protocol,
                    goal,
                ).shapes[0]])

    result = generate_cpsa_with_suggestion_and_score(orig_analysis, None)
    
    assert result == -1

def test_generate_cpsa_None_ps():

    mod1 = ModifyProtocol(role="init", message_locn=1, modified_message='(cat (hash n1) (enc n2 b (pubk a)))')
    mod2 = ModifyProtocol(role="resp", message_locn=1, modified_message='(cat (hash n1) (enc n2 b (pubk a)))')

    ss = SuggestionState(protocol_modifications=[mod1, mod2])

    result = generate_cpsa_with_suggestion_and_score(None, ss)
    
    assert result == -1