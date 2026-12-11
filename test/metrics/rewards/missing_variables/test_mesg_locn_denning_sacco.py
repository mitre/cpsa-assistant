# © 2026 The MITRE Corporation. All Rights Reserved.

import cpsa_assistant.rewards.missing_variables.mesg_locn as rewards


def test_role_in_protocol():
    protocol = """(defprotocol denning-sacco basic

  (defrole init
    (vars (w mesg) (kir skey) (t text) (i r s name))
    (trace
      (send (cat i r))
      (recv (enc r kir t w (ltk i s)))
      (send w)))

  (defrole resp
    (vars (kir skey) (t text) (i r s name))
    (trace
      (recv (enc kir i t (ltk r s)))))

  (defrole server
    (vars (kir skey) (t text) (i r s name))
    (trace
      (recv (cat i r))
      (send
        (enc r kir t
             (enc kir i t (ltk r s))
            (ltk i s))))
    (uniq-orig kir)
    (non-orig (ltk i s) (ltk r s))))"""

    assert rewards.role_in_protocol(protocol, "init") == True
    assert rewards.role_in_protocol(protocol, "resp") == True
    assert rewards.role_in_protocol(protocol, "nonexistent") == False
    assert rewards.role_in_protocol(protocol, "") == False

def test_location_in_protocol():  
    protocol = """(defprotocol denning-sacco basic

  (defrole init
    (vars (w mesg) (kir skey) (t text) (i r s name))
    (trace
      (send (cat i r))
      (recv (enc r kir t w (ltk i s)))
      (send w)))

  (defrole resp
    (vars (kir skey) (t text) (i r s name))
    (trace
      (recv (enc kir i t (ltk r s)))))

  (defrole server
    (vars (kir skey) (t text) (i r s name))
    (trace
      (recv (cat i r))
      (send
        (enc r kir t
             (enc kir i t (ltk r s))
            (ltk i s))))
    (uniq-orig kir)
    (non-orig (ltk i s) (ltk r s))))"""

    assert rewards.location_in_protocol(protocol, "init", 0) == True
    assert rewards.location_in_protocol(protocol, "resp", 0) == True
    assert rewards.location_in_protocol(protocol, "nonexistent", 0) == False
    assert rewards.location_in_protocol(protocol, "init", -1) == False

