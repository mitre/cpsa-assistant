# © 2026 The MITRE Corporation. All Rights Reserved.

from dataclasses import replace


from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_and_parse_analysis
import cpsa_assistant.run_and_parse_analysis.extract_from_analysis as extract_analysis
import cpsa_assistant.run_and_parse_analysis.condense_shapes as condense_shapes
from cpsa_assistant.common.list_functions import (
    cpsa_to_lst
)
from cpsa_assistant.common.extract_from_scm import extract_block
from cpsa_assistant.common.state import GoalState, ShapeState, DiffVar

value = "{'FILE_NAME': 'modification_1', 'PROTOCOL': ['(defprotocol andrew basic (defrole init (vars (ni nr nr2 data) (i r name) (kir skey)) (trace (send (enc ni (ltk i r))) (recv (enc ni nr (ltk i r))) (send (enc nr (ltk i r))) (recv (enc kir nr2 ni (ltk i r)))) (uniq-orig ni)) (defrole resp (vars (ni nr nr2 data) (i r name) (kir skey)) (trace (recv (enc ni (ltk i r))) (send (enc ni nr (ltk i r))) (recv (enc nr (ltk i r))) (send (enc kir nr2 ni (ltk i r)))) (uniq-orig nr nr2)))'], 'QUERY_DEFSKELETON': '(defskeleton andrew (vars (i r name)) (defstrand init 4 (i i) (r r)) (non-orig (ltk i r)))', 'LISTENER': [{'deflistener': False, 'vars': None, 'secret_released': 'not tested'}], 'SHAPES': [{'QUERY_ASSUMPTIONS': ['(non-orig (ltk i r))', '(uniq-orig ni nr2 nr)'], 'MUST_EXIST_ROLES': ['init', 'resp'], 'MESSAGE_FLOW': ['init (message 0) --> resp (message 0) \t:message authenticated', 'resp (message 1) --> init (message 1) \t:message authenticated', 'init (message 2) --> resp (message 2) \t:message authenticated', 'resp (message 3) --> init (message 3) \t:message authenticated'], 'DIFF_VARS': [{'resp': 'None'}]}]}"

# Function to normalize whitespace (replace tabs, spaces, etc. with a single space)


def test_extract_single_listener():

    # Define directories for testing

    gs = GoalState()

    gs.defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b)
        (p "" z1 1) (p "" "x" z1 n1) ; Listener
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    extract_analysis.extract_listener(gs)

    assert gs.listener_vars == ['n1']

def test_extract_multiple_listeners():

    gs = GoalState()

    gs.defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b)
        (p "" z1 1) (p "" "x" z1 n1) ; Listener
        (p "" z2 1) (p "" "x" z1 b) ; Listener
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    extract_analysis.extract_listener(gs)

    assert gs.listener_vars == ['n1', 'b']

def test_extract_single_query_strand():
    gs = GoalState()

    gs.defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b)
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    hypothesis_conclusion = extract_block(gs.defgoal, 'implies')

    assert len(hypothesis_conclusion) == 1, "Expected exactly one implies block in defgoal."
    hypothesis_conclusion = cpsa_to_lst(hypothesis_conclusion[0])

    assert len(hypothesis_conclusion) == 3, "Expected implies block to have exactly three parts."

    hypothesis = hypothesis_conclusion[1]

    extract_analysis.extract_query_strand(gs, hypothesis)

    assert gs.query_roles == ['init']

def test_extract_multiple_query_strand():
    gs = GoalState()

    gs.defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b) (p "resp" z1 3)
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    hypothesis_conclusion = extract_block(gs.defgoal, 'implies')

    assert len(hypothesis_conclusion) == 1, "Expected exactly one implies block in defgoal."
    hypothesis_conclusion = cpsa_to_lst(hypothesis_conclusion[0])

    assert len(hypothesis_conclusion) == 3, "Expected implies block to have exactly three parts."

    hypothesis = hypothesis_conclusion[1]

    extract_analysis.extract_query_strand(gs, hypothesis)

    assert gs.query_roles == ['init', "resp"]

def test_extract_single_query_strand_with_listener():
    gs = GoalState()

    gs.defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b)
        (p "" z1 1) (p "" "x" z1 n1) ; Listener
        (p "" z2 1) (p "" "x" z1 b) ; Listener
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    hypothesis_conclusion = extract_block(gs.defgoal, 'implies')

    assert len(hypothesis_conclusion) == 1, "Expected exactly one implies block in defgoal."
    hypothesis_conclusion = cpsa_to_lst(hypothesis_conclusion[0])

    assert len(hypothesis_conclusion) == 3, "Expected implies block to have exactly three parts."

    hypothesis = hypothesis_conclusion[1]

    extract_analysis.extract_query_strand(gs, hypothesis)

    assert gs.query_roles == ['init']

def test_extract_query_assumptions():
    gs = GoalState()

    gs.defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b)
        (p "" z1 1) (p "" "x" z1 n1) ; Listener
        (p "" z2 1) (p "" "x" z1 b) ; Listener
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    hypothesis_conclusion = extract_block(gs.defgoal, 'implies')

    assert len(hypothesis_conclusion) == 1, "Expected exactly one implies block in defgoal."
    hypothesis_conclusion = cpsa_to_lst(hypothesis_conclusion[0])

    assert len(hypothesis_conclusion) == 3, "Expected implies block to have exactly three parts."

    hypothesis = hypothesis_conclusion[1]

    extract_analysis.extract_query_assumptions(gs, hypothesis)

    assert gs.query_assumptions == ['(non (privk a))', '(non (privk b))', '(uniq n1)']

def test_get_must_exist_roles_conf():

    #condensed for simplicity
    shape = '''(defskeleton ns
        (vars (n1 n2 text) (a b name))
        (deflistener a)
        (defstrand init 3 (n1 n1) (n2 n2) (a a) (b b))
        (non-orig (privk a) (privk b))
        (uniq-orig n1)
        '''

    roles = condense_shapes.get_must_exist_roles(shape)

    assert roles == ['deflistener', 'init']

def test_get_must_exist_roles_auth():

    #condensed for simplicity
    shape = '''(defskeleton ns
        (vars (n1 n2 text) (a b name))
        ((defstrand resp 3 (n1 n1) (n2 n2) (a a) (b b))
        (defstrand init 3 (n1 n1) (n2 n2) (a a) (b b))
        (non-orig (privk a) (privk b))
        (uniq-orig n1)
        '''

    roles = condense_shapes.get_must_exist_roles(shape)

    assert roles == ['resp', 'init']

def test_get_msg_flow():

    #condensed for simplicity
    shape = '''
        (precedes ((0 0) (1 0)) ((0 2) (1 2)) ((1 1) (0 1)) ((1 3) (0 3)))
        (traces
            ((send (enc ni (ltk i r))) (recv (enc ni nr (ltk i r)))
            (send (enc nr (ltk i r))) (recv (enc kir nr2 ni (ltk i r))))
            ((recv (enc ni (ltk i r))) (send (enc ni nr (ltk i r)))
            (recv (enc nr (ltk i r))) (send (enc kir nr2 ni (ltk i r)))))
        '''

    msg_flow = condense_shapes.get_msg_flow(shape, ['init', 'resp'])

    expected_flow = [
        'init (message 0) --> resp (message 0) \t:message authenticated; encrypted message',
        'resp (message 1) --> init (message 1) \t:message authenticated; encrypted message',
        'init (message 2) --> resp (message 2) \t:message authenticated; encrypted message',
        'resp (message 3) --> init (message 3) \t:message authenticated; encrypted message'
    ]

    assert msg_flow == expected_flow

def test_get_role_vars():

    #condensed for simplicity
    shape = '''(defskeleton andrew
        (vars (ni nr2 nr data) (kir skey) (i r name))
        (defstrand init 4 (ni ni) (nr nr) (nr2 nr2) (kir kir) (i i) (r r))
        (defstrand resp 4 (ni ni) (nr nr) (nr2 nr2) (kir kir) (i i) (r r))
        '''

    role_vars = condense_shapes.get_role_vars(shape)

    expected_roles_params = [{'defrole': 'init', 'vars_info': {'ni': 'ni', 'nr': 'nr', 'nr2': 'nr2', 'kir': 'kir', 'i': 'i', 'r': 'r'}}, {'defrole': 'resp', 'vars_info': {'ni': 'ni', 'nr': 'nr', 'nr2': 'nr2', 'kir': 'kir', 'i': 'i', 'r': 'r'}}]

    assert role_vars == expected_roles_params

def test_get_role_vars_different():

    #condensed for simplicity
    shape = '''
        (defstrand resp 2 (d d) (s s) (a a) (b b))
        (defstrand init 1 (s s) (a a) (b b-0))
    '''

    role_vars = condense_shapes.get_role_vars(shape)

    expected_roles_params = [{'defrole': 'resp', 'vars_info': {'d': 'd', 's': 's', 'a': 'a', 'b': 'b'}}, {'defrole': 'init', 'vars_info': {'s': 's', 'a': 'a', 'b': 'b-0'}}]

    assert role_vars == expected_roles_params

def test_get_diff_vars():

    #condensed for simplicity
    shape = '''
        (defstrand resp 2 (d d) (s s) (a a) (b b))
        (defstrand init 1 (s s) (a a) (b b-0))
    '''

    diff_vars = condense_shapes.get_diff_vars(shape, ['resp', 'init'])

    expected_diff = [DiffVar(role='init', values={'b': 'b-0'})]

    assert diff_vars == expected_diff

def test_get_goals_not_satisfied():

    #condensed for simplicity
    shape = ''' 
        (satisfies (no (p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)))
    '''

    goals_not_satisfied = condense_shapes.get_goals_not_satisfied(shape)

    expected_goals = '(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)'

    assert goals_not_satisfied == expected_goals

def test_condense_shapes_conf_goal_sat():

    # Define directories for testing
    shape_file = 'test/test_questions/parse_data/analysis/ns_conf_shapes.txt'

    gs = GoalState()

    #set defgoal
    gs.defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b)
        (p "" z1 1) (p "" "x" z1 n1) ; Listener
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    #determine if there is a listener and goal type
    extract_analysis.extract_listener(gs)
    assert gs.goal_type == "confidentiality"

    condense_shapes.condense_shapes(gs, shape_file)

    assert gs.goal_satisfied_in_all_shapes == True

    shapes = gs.shapes
    assert len(shapes) == 0

def test_condense_shapes_conf_goal_not_sat():

    # Define directories for testing
    shape_file = 'test/test_questions/parse_data/analysis/ns_conf_goal_not_sat_shapes.txt'

    gs = GoalState()

    #set defgoal
    gs.defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b)
        (p "" z1 1) (p "" "x" z1 a) ; Listener
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    #determine if there is a listener and goal type
    extract_analysis.extract_listener(gs)
    assert gs.goal_type == "confidentiality"

    condense_shapes.condense_shapes(gs, shape_file)

    assert gs.goal_satisfied_in_all_shapes == False

    shapes = gs.shapes
    assert len(shapes) == 1

    assert shapes[0].must_exist_roles == ['deflistener', 'init']

    assert shapes[0].message_flow == None

    assert shapes[0].diff_vars == []

    assert shapes[0].goal_not_satisfied == '(fact false) (a a) (b b) (n1 n1) (z0 1) (z1 0)'

def test_parse_analysis_defgoal_conf():

    # Define directories for testing
    defprotocol = '''(defprotocol ns basic
        (defrole init
        (vars (a b name) (n1 n2 text))
        (trace (send (enc n1 a (pubk b)))
        (recv (enc n1 n2 (pubk a)))
        (send (enc n2 (pubk b)))))
        (defrole resp 
        (vars (a b name) (n1 n2 text))
        (trace (send (enc n1 a (pubk b)))
        (recv (enc n1 n2 (pubk a)))
        (send (enc n2 (pubk b))))))'''

    defgoal = '''(defgoal ns
        (forall ((a b name) (n1 text) (z0 z1 strd))
        (implies
        (and (p "init" z0 3) (p "init" "n1" z0 n1)
        (p "init" "a" z0 a) (p "init" "b" z0 b)
        (p "" z1 1) (p "" "x" z1 n1) ; Listener
        (non (privk a)) (non (privk b))
        (uniq n1))
        (false))))'''

    gs = run_and_parse_analysis(defprotocol, defgoal)

    actual_value = GoalState(defgoal='(defgoal ns\n        (forall ((a b name) (n1 text) (z0 z1 strd))\n        (implies\n        (and (p "init" z0 3) (p "init" "n1" z0 n1)\n        (p "init" "a" z0 a) (p "init" "b" z0 b)\n        (p "" z1 1) (p "" "x" z1 n1) ; Listener\n        (non (privk a)) (non (privk b))\n        (uniq n1))\n        (false))))', goal_type='confidentiality', goal_satisfied_in_all_shapes=True, listener_vars=['n1'], shapes=[], suggestions=[])

    assert '(comment "CPSA' in gs.cpsa_analysis
    assert "(defprotocol" in gs.cpsa_analysis
    assert replace(gs, cpsa_analysis="") == actual_value

def test_parse_analysis_defgoal_auth():

    # Define directories for testing
    defprotocol = '''(defprotocol blanchet basic
    (defrole init
        (vars (a b name) (s skey) (d data))
        (trace (send (enc (enc s (privk a)) (pubk b))) (recv (enc d s))))
    (defrole resp
        (vars (a b name) (s skey) (d data))
        (trace (recv (enc (enc s (privk a)) (pubk b))) (send (enc d s)))))'''

    defgoal = '''(defgoal blanchet
  (forall ((d data) (s skey) (a b name) (z strd))
    (implies
      (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s)
        (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a))
        (non (privk b)) (uniq s))
      (exists ((z-0 strd))
        (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a)
          (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0))))))'''

    gs = run_and_parse_analysis(defprotocol, defgoal)

    actual_value = GoalState(defgoal='(defgoal blanchet\n  (forall ((d data) (s skey) (a b name) (z strd))\n    (implies\n      (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s)\n        (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a))\n        (non (privk b)) (uniq s))\n      (exists ((z-0 strd))\n        (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a)\n          (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0))))))', goal_type='authentication', goal_satisfied_in_all_shapes=False, listener_vars=[], shapes=[ShapeState(must_exist_roles=['resp', 'init'], message_flow=['init (message 0) --> resp (message 0) \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc (enc s (privk a)) (pubk b-0))) but resp receives (recv (enc (enc s (privk a)) (pubk b)))'], diff_vars=[DiffVar(role='init', values={'b': 'b-0'})], goal_not_satisfied='(p "init" "b" z-0 b) (d d) (s s) (a a) (b b) (z 0)')])

    assert '(comment "CPSA' in gs.cpsa_analysis
    assert "(defprotocol" in gs.cpsa_analysis
    assert replace(gs, cpsa_analysis="") == actual_value

#this checks that the message flow contains some information about the message containing a hash
def test_parse_hash_in_msg():

    defprotocol = '''
(defprotocol ns_hash basic
  (defrole init
    (vars (n1 n2 data) (a b name))
    (trace
     (send (enc n1 a (pubk b)))
     (recv (cat (hash n1) (enc n2 (pubk a))))
     (send (hash n2))))
  (defrole resp
    (vars (n1 n2 data) (a b name))
    (trace
     (recv (enc n1 a (pubk b)))
     (send (cat (hash n1) (enc n2 (pubk a))))
     (recv (hash n2)))))'''

    defgoal = '''(defgoal ns_hash
  (forall ((n2 data) (a b name) (z strd))
    (implies
      (and (p "resp" z 3) (p "resp" "n2" z n2) ;(p "resp" "n1" z n1)
        (p "resp" "b" z b) (p "resp" "a" z a) (non (privk a))
        (non (privk b)) (uniq-at n2 z 1))
      (exists ((z-0 strd))
        (and (p "init" z-0 3) ;(p "init" "n1" z-0 n1)
          (p "init" "n2" z-0 n2) (p "init" "a" z-0 a)
          (p "init" "b" z-0 b) (prec z 1 z-0 1) (prec z-0 2 z 2))))))'''

    gs = run_and_parse_analysis(defprotocol, defgoal)

    msg_flow = gs.shapes[0].message_flow


    hash_tag = "contains hash"

    #the second message in the trace (first message in msg flow) contains a hash
    assert hash_tag in msg_flow[0]
    #third message in the trace (second message in msg flow) contain a hash
    assert hash_tag in msg_flow[1]
