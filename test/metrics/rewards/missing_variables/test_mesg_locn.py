# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest

import cpsa_assistant.rewards.missing_variables.mesg_locn as rewards


def test_role_in_protocol():
    protocol = "(defprotocol ns basic\n  (defrole init\n    (vars (a b name) (n1 n2 text))\n    (trace\n     (send (enc n1 a (pubk b)))\n     (recv (enc n1 n2 (pubk a)))\n     (send (enc n2 (pubk b)))))\n  (defrole resp\n    (vars (b a name) (n2 n1 text))\n    (trace\n     (recv (enc n1 a (pubk b)))\n     (send (enc n1 n2 (pubk a)))\n     (recv (enc n2 (pubk b)))))\n  (comment \"Needham-Schroeder\"))"

    assert rewards.role_in_protocol(protocol, "init") == True
    assert rewards.role_in_protocol(protocol, "resp") == True
    assert rewards.role_in_protocol(protocol, "nonexistent") == False
    assert rewards.role_in_protocol(protocol, "") == False

def test_location_in_protocol():  
    protocol = "(defprotocol ns basic\n  (defrole init\n    (vars (a b name) (n1 n2 text))\n    (trace\n     (send (enc n1 a (pubk b)))\n     (recv (enc n1 n2 (pubk a)))\n     (send (enc n2 (pubk b)))))\n  (defrole resp\n    (vars (b a name) (n2 n1 text))\n    (trace\n     (recv (enc n1 a (pubk b)))\n     (send (enc n1 n2 (pubk a)))\n     (recv (enc n2 (pubk b)))))\n  (comment \"Needham-Schroeder\"))"

    assert rewards.location_in_protocol(protocol, "init", 0) == True
    assert rewards.location_in_protocol(protocol, "resp", 0) == True
    assert rewards.location_in_protocol(protocol, "nonexistent", 0) == False
    assert rewards.location_in_protocol(protocol, "init", -1) == False


@pytest.mark.parametrize("message_index", [-1, -2, -3, -4, -100])
def test_location_in_protocol_rejects_negative_indices(message_index):
    protocol = """(defprotocol demo basic
      (defrole init (vars (n m text))
        (trace (send n) (recv m) (send n))))"""

    assert rewards.location_in_protocol(protocol, "init", message_index) is False

