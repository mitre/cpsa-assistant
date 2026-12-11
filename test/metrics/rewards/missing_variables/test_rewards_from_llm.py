# © 2026 The MITRE Corporation. All Rights Reserved.

import json

from cpsa_assistant.common.state import ShapeState
from cpsa_assistant.rewards.missing_variables.rewards import mv_rewards_from_llm


def test_single_modification_reward_matches_list_and_json():
    protocol = """(defprotocol demo basic
      (defrole init (vars (a b name) (n text))
        (trace (send (enc n (pubk b)))))
      (defrole resp (vars (a b name) (n text))
        (trace (recv (enc n (pubk b))))))"""
    shape = ShapeState(
        message_flow=[
            "init (message 0) --> resp (message 0) "
            ":message not in agreement, not authenticated; encrypted message"
        ],
        goal_not_satisfied='(p "init" "b" z b)',
    )
    response = [{
        "role": "init",
        "message_locn": 0,
        "modified_message": "(enc n b (pubk b))",
    }]

    list_reward, _, _ = mv_rewards_from_llm(response, protocol, shape)
    json_reward, _, _ = mv_rewards_from_llm(json.dumps(response), protocol, shape)
    one_expected_reward, _, _ = mv_rewards_from_llm(
        response, protocol, shape, expected_mods=1
    )

    assert json_reward == list_reward
    assert json_reward > -0.05
    assert json_reward < one_expected_reward


def test_reward_for_missing_variable():
    response = '''[
        {
            "role": "init", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        }, 
        {
            "role": "resp", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        }
    ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)

    assert result == 1.0

def test_reward_for_missing_variable_2():
    response = '''[
        {
            "role": "init2", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        }, 
        {
            "role": "resp", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        }
    ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)

    assert result == 0.45

def test_reward_for_missing_variable_3():
    response = '''[
        {
            "r": "init2", 
            "m": 1, 
            "mmm": "(enc n1 n2 b (pubk a))"
        }, 
        {
            "r": "resp", 
            "m": 1, 
            "mmm": "(enc n1 n2 b (pubk a))"
        }
    ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)

    assert result == 0.0

def test_reward_for_missing_variable_4():
    response = '''[
        
            "r": "init2", 
            "m": 1, 
            "mmm": "(enc n1 n2 b (pubk a))"
        , 
        {
            "r": "resp", 
            "m": 1, 
            "mmm": "(enc n1 n2 b (pubk a))"
        }
    ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)

    assert result == -0.05

def test_reward_for_missing_variable_5():
    response = ''''''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)

    assert result == -0.05

def test_reward_for_missing_variable_6():
    response = '''[]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)

    assert result == -0.05

def test_reward_for_missing_variable_7():
    response = '''[{}, {}]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)

    #points for json_parse, json_is_list
    
    assert result == 0.13043478260869565

def test_reward_for_missing_variable_7():
    response = '''[
        {  "role": "init" }, 
        {}
        ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)

    #points for json_parse, json_is_list
    
    assert result == 0.05

def test_reward_for_missing_variable_8():
    response = '''[
        {  "role": "init898",
            "message_locn": 90,
            "modified_message": "hello"
        }, 
        {}
        ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)
    
    assert result == 0.075

def test_reward_for_missing_variable_9():
    response = '''[
        {  "role": "init898",
            "message_locn": 90,
            "modified_message": "hello"
        }, 
        {  "role": "init898",
            "message_locn": 90,
            "modified_message": "hello"
        }
        ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)
    
    assert result == 0.15

def test_reward_for_missing_variable_10():
    response = '''Empty'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict)
    
    assert result == -0.05

def test_reward_for_missing_variable_extra_mod():
    response = '''[
        {
            "role": "init", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        }, 
        {
            "role": "resp", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        },
        {
            "role": "resp", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        }, 
        {
            "role": "resp", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        },
    ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict, expected_mods=2)

    assert result == 0.6

def test_reward_for_missing_variable_less_mod():
    response = '''[
        {
            "role": "init", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        }, 
        {
            "role": "resp", 
            "message_locn": 1, 
            "modified_message": "(enc n1 n2 b (pubk a))"
        }
    ]'''
   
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

    result, _, _ = mv_rewards_from_llm(response, protocol, shape_dict, expected_mods=3)

    assert result == 0.7666666666666667
