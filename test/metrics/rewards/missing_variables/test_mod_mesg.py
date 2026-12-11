# © 2026 The MITRE Corporation. All Rights Reserved.

import cpsa_assistant.rewards.missing_variables.mod_mesg as rewards

from cpsa_assistant.common.list_functions import (
    cpsa_to_lst
)
from cpsa_assistant.common.state import ShapeState

def test_valid_cpsa_format():
    modify_mesg = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]

    assert rewards.valid_cpsa_mesg(modify_mesg) == True

    modify_mesg = ['enc1', 'n1', 'n2', 'b', ['pubk', 'a']]

    assert rewards.valid_cpsa_mesg(modify_mesg) == False

    modify_mesg = ['enc', 'n1', 'n2', 'b', ['pubka', 'a']]

    assert rewards.valid_cpsa_mesg(modify_mesg) == False

    modify_mesg = ['enc', 'n1', 'n2', 'b', ['pubk', '\"enc\"', 'a']]

    assert rewards.valid_cpsa_mesg(modify_mesg) == True

    modify_mesg = ['enc', 'n1', 'n2', 'b', ['pubk', '\'enc\'', 'a']]

    assert rewards.valid_cpsa_mesg(modify_mesg) == True

    modify_mesg = ['enc', 'n1', 'n2', 'b', ['pubk', '\'enc\'', 'q', 'a']]

    assert rewards.valid_cpsa_mesg(modify_mesg) == False

def test_diff_variable_introduced():
    #same message
    modified_msg = "(enc n1 n2 b (pubk a))"
    msg_at_location = "(enc n1 n2 b (pubk a))"
    diff_vars = ['x']

    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == 0.5

    #removing variable instead of adding
    modified_msg = "(enc n1 n2 b (pubk a))"
    msg_at_location = "(enc n1 n2 (pubk a))"
    diff_vars = ['x']

    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == False

    #same message
    modified_msg = "(enc n1 n2 b (pubk a))"
    msg_at_location = "(enc n1 n2 b (pubk a))"
    diff_vars = ['b']

    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == 0.5

    #adding b
    modified_msg = "(enc n1 n2 b (pubk a))"
    msg_at_location = "(enc n1 n2 (pubk a))"
    diff_vars = ['b', 'z']

    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == True

    #wrong variable
    modified_msg = "(enc n1 n2 (hash a b) (pubk a))"
    msg_at_location = "(enc n1 n2 (pubk a))"
    diff_vars = ['b', 'z', '(hash a b)']

    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == True

    #wrong variable
    modified_msg = "(enc (cat payload (enc s b (privk a))) (pubk b))"
    msg_at_location = "(enc (cat payload (enc s (privk a))) (pubk b))"
    diff_vars = ['b', 'payload']

    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == True

    modified_msg = "(cat payload (enc (enc n (privk a)) (pubk b)))"
    msg_at_location = "(cat payload (enc (cat (enc n (privk a)) b) (pubk b)))"
    diff_vars = ['b', 'payload']

    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == False

    ls1 = ['cat', ['hash', 'n1'], ['enc', 'n2', ['pubk', 'a']]]
    ls2 = ['cat', ['hash', 'n1'], ['enc', ['cat', 'n2', 'b'], ['pubk', 'a']]]
    diff_vars = ['b']

    assert rewards.only_diff_vars(ls2, ls1, diff_vars) == True

    modified_msg = "(cat payload (enc (cat (enc n (privk a)) b) (pubk b)))"
    msg_at_location = "(cat payload (enc (enc n (privk a)) (pubk b)))"
    diff_vars = ['b', 'payload']


    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == True

    #enc added
    modified_msg = "(cat n1 n2 b)"
    msg_at_location = "(enc n1 n2 b (pubk a))"
    diff_vars = ['']

    assert rewards.only_diff_vars(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location), diff_vars) == 0.0

def test_correct_diff_variable_introduced():
    #simplified shape
    shape_dict = {
        "diff_vars": [
            {
                "role": "init",
                "values": {
                    "b": "b-0",
                    "payload": "payload-0"
                }
            }
        ],
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (n1 n1) (n2 n2) (a a) (b b) (z 0)"
    }

    modified_message = ["(enc n1 n2 b (pubk a))"]
    orig_message = ["(enc n1 n2 (pubk a))"]

    shape = ShapeState.from_dict(shape_dict)

    result = rewards.correct_diff_variable_introduced(shape, cpsa_to_lst(modified_message[0]), cpsa_to_lst(orig_message[0]))

    assert result == True

    #simplified shape
    shape_dict = {
        "diff_vars": [
            {
                "role": "init",
                "values": {
                    "b": "b-0",
                    "payload": "payload-0"
                }
            }
        ],
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (p \"init\" \"c\" z-0 b) (n1 n1) (n2 n2) (a a) (b b) (z 0)"
    }

    modified_message = ["(enc n1 n2 b (pubk a))"]
    orig_message = ["(enc n1 n2 (pubk a))"]

    shape = ShapeState.from_dict(shape_dict)

    result = rewards.correct_diff_variable_introduced(shape, cpsa_to_lst(modified_message[0]), cpsa_to_lst(orig_message[0]))

    assert result == True

    #simplified shape
    shape_dict = {
        "diff_vars": [
            {
                "role": "init",
                "values": {
                    "b": "b-0",
                    "payload": "payload-0"
                }
            }
        ],
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (p \"init\" \"c\" z-0 b) (n1 n1) (n2 n2) (a a) (b b) (z 0)"
    }

    modified_message = ["(enc n1 n2 c (pubk a))"]
    orig_message = ["(enc n1 n2 (pubk a))"]

    shape = ShapeState.from_dict(shape_dict)

    result = rewards.correct_diff_variable_introduced(shape, cpsa_to_lst(modified_message[0]), cpsa_to_lst(orig_message[0]))

    assert result == True

    #simplified shape
    shape = {
        "diff_vars": [
            {
                "role": "init",
                "values": {
                    "b": "b-0",
                    "payload": "payload-0"
                }
            }
        ],
        "goal_not_satisfied": "(p \"init\" \"c\" z-0 b) (n1 n1) (n2 n2) (a a) (b b) (z 0)"
    }

    modified_message = ["(enc n1 n2 b (pubk a))"]
    orig_message = ["(enc n1 n2 (pubk a))"]

    result = rewards.correct_diff_variable_introduced(shape, cpsa_to_lst(modified_message[0]), cpsa_to_lst(orig_message[0]))

    assert result == False

    modified_message = ["(enc n1 n2 (pubk a))"]
    orig_message = ["(enc n1 n2 (pubk a))"]

    result = rewards.correct_diff_variable_introduced(shape, cpsa_to_lst(modified_message[0]), cpsa_to_lst(orig_message[0]))

    assert result == False

    #multiple diff vars added
    shape_dict = {
        "diff_vars": [
            {
                "role": "init",
                "values": {
                    "b": "b-0",
                    "payload": "payload-0"
                }
            }
        ],
        "goal_not_satisfied": "(p \"init\" \"b\" z-0 b) (p \"init\" \"payload\" z-0 payload) (n1 n1) (n2 n2) (a a) (b b) (z 0)"
    }

    modified_message = ["(enc n1 n2 b payload (pubk a))"]
    orig_message = ["(enc n1 n2 (pubk a))"]

    shape = ShapeState.from_dict(shape_dict)

    result = rewards.correct_diff_variable_introduced(shape, cpsa_to_lst(modified_message[0]), cpsa_to_lst(orig_message[0]))

    assert result == True

def test_var_in_enc():
    modified_msg = "(enc n1 n2 b (pubk a))"
    msg_at_location = "(enc n1 n2 (pubk a))"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == True

    modified_msg = "b (enc n1 n2 (pubk a))"
    msg_at_location = "(enc n1 n2 (pubk a))"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == False

    modified_msg = "(enc n1 n2 (enc b a) (pubk a))"
    msg_at_location = "(enc n1 n2 (enc a)(pubk a))"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == True

    modified_msg = "(enc n1 n2 (enc a b c) (pubk a))"
    msg_at_location = "(enc n1 n2 (enc a b) (pubk a))"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == False

    modified_msg = "(enc n1 n2 (enc a c b) (pubk a))"
    msg_at_location = "(enc n1 n2 (enc a b) (pubk a))"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == True

    ##---TREATING HASH AS ENC----
    modified_msg = "(hash b n2)"
    msg_at_location = "(hash n2)"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == True

    ##---TREATING HASH AS ENC----
    modified_msg = "(hash n2 b)"
    msg_at_location = "(hash n2)"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == True

    modified_msg = "(enc n1 n2 b c (pubk a))"
    msg_at_location = "(enc n1 n2 (pubk a))"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == True

    modified_msg = "(cat d (enc n1 n2 b c (pubk a)))"
    msg_at_location = "(enc n1 n2 (pubk a))"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == False

    modified_msg = "(cat (hash n1) (enc (cat n2 b) (pubk a)))"
    msg_at_location = "(cat (hash n1) (enc n2 (pubk a)))"

    assert rewards.var_in_enc(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == True

#-------------------------

def test_enc_added():
    #same message
    msg_at_location = "(cat n1 n2 b)"
    modified_msg = "(cat n1 n2 b)"

    assert rewards.enc_added(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == 0.5

    msg_at_location = "(cat n1 n2 b)"
    modified_msg = "(enc n1 n2 b (pubk a))"

    assert rewards.enc_added(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == 1.0

    #removing enc instead of adding
    modified_msg = "(cat n1 n2 b (pubk a))"
    msg_at_location = "(enc n1 n2 (pubk a))"

    assert rewards.enc_added(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == 0.0

    #different key
    modified_msg = "(enc n1 n2 b (pubk b))"
    msg_at_location = "(enc n1 n2 b (pubk a))"

    assert rewards.enc_added(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == 0.0

    #additional enc
    modified_msg = "(enc a (enc n1 n2 b (pubk a)) s)"
    msg_at_location = "(enc n1 n2 b (pubk a))"

    assert rewards.enc_added(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == 1.0

    #additional nested enc
    modified_msg = "(enc n1 (enc n2 d) b (pubk a))"
    msg_at_location = "(enc n1 n2 b (pubk a))"

    assert rewards.enc_added(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == 1.0

    #additional nested enc
    modified_msg = "(cat n1 (enc n2 d) b (pubk a))"
    msg_at_location = "(cat n1 n2 b (pubk a))"

    assert rewards.enc_added(cpsa_to_lst(modified_msg), cpsa_to_lst(msg_at_location)) == 1.0
