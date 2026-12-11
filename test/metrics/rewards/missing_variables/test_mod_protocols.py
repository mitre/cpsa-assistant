# © 2026 The MITRE Corporation. All Rights Reserved.

from cpsa_assistant.common.list_functions import get_message_at_location
import cpsa_assistant.rewards.missing_variables.mod_protocols as rewards
from cpsa_assistant.common.state import ModifyProtocol

def test_location_targets_mesg_pair():
    protocol = "(defprotocol ns basic\n  (defrole init\n    (vars (a b name) (n1 n2 text))\n    (trace\n     (send (enc n1 a (pubk b)))\n     (recv (enc n1 n2 (pubk a)))\n     (send (enc n2 (pubk b)))))\n  (defrole resp\n    (vars (b a name) (n2 n1 text))\n    (trace\n     (recv (enc n1 a (pubk b)))\n     (send (enc n1 n2 (pubk a)))\n     (recv (enc n2 (pubk b)))))\n  (comment \"Needham-Schroeder\"))"

    mod1 = ModifyProtocol(
        role="init",
        message_locn=1
    )

    mod2 = ModifyProtocol(
        role="resp",
        message_locn=1
    )

    assert rewards.mesg_pair_in_cpsa([mod1, mod2], protocol) == True

    mod1 = ModifyProtocol(
        role="init",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=1
    )

    assert rewards.mesg_pair_in_cpsa([mod1, mod2], protocol) == False

    mod1 = ModifyProtocol(
        role="init",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=2
    )

    assert rewards.mesg_pair_in_cpsa([mod1, mod2], protocol) == True

    mod1 = ModifyProtocol(
        role="init11",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=2
    )

    assert rewards.mesg_pair_in_cpsa([mod1, mod2], protocol) == False

    mod1 = ModifyProtocol(
        role="init11",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=1112
    )

    assert rewards.mesg_pair_in_cpsa([mod1, mod2], protocol) == False

    protocol = '(defprotocol blanchet basic\n  (defrole init\n    (vars (a b name) (s skey) (d data))\n    (trace\n     (send (enc (enc s (privk a)) (pubk b)))\n     (recv (enc d s))))\n  (defrole resp\n    (vars (a b name) (s skey) (d data))\n    (trace\n     (recv (enc (enc s (privk a)) (pubk b)))\n     (send (enc d s))))\n  (comment "Blanchet\'s protocol using named asymmetric keys"))'

    mod1 = ModifyProtocol(
        role="init",
        message_locn=0
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=0
    )

    assert rewards.mesg_pair_in_cpsa([mod1, mod2], protocol) == True

def test_desirable_mesg_pair():
    
    messages = [[('init', 1), ('resp', 1)], [('init', 2), ('resp', 2)]] 

    mod1 = ModifyProtocol(
        role="init",
        message_locn=1
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=1
    )

    assert rewards.mesg_pair_in_analysis([mod1, mod2], messages, messages) == True

    messages = [[('resp', 1), ('init', 1)], [('init', 2), ('resp', 2)]] 

    mod1 = ModifyProtocol(
        role="init",
        message_locn=1
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=1
    )

    assert rewards.mesg_pair_in_analysis([mod1, mod2], messages, messages)  == True

    messages = [[('resp', 1), ('init', 1)], [('init', 2), ('resp', 2)]] 

    mod1 = ModifyProtocol(
        role="init",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=1
    )

    assert rewards.mesg_pair_in_analysis([mod1, mod2], messages, messages) != True

    messages = [[['resp', 1], ['init', 1]], [['init', 2], ['resp', 2]]] 

    mod1 = ModifyProtocol(
        role="init",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=1
    )

    assert rewards.mesg_pair_in_analysis([mod1, mod2], messages, messages) != True

def test_most_desirable_mesg():
    
    message_flow = [
            "reader (message 2) --> card (message 2) \t:message not in agreement, not authenticated; not encrypted message. reader sends (send (cat r c-0 nr)) but card receives (recv (cat r c nr))",
            "card (message 3) --> reader (message 3) \t:message not in agreement, not authenticated; not encrypted message. card sends (send (cat r c nr nc)) but reader receives (recv (cat r c-0 nr nc))",
            "reader (message 4) --> card (message 4) \t:message authenticated; encrypted message"
        ] 

    in_agreement, not_in_agreement, encrypted, not_encrypted = rewards.parse_and_classify(message_flow)

    assert len(in_agreement) == 1
    assert len(not_in_agreement) == 2
    assert len(encrypted) == 1
    assert len(not_encrypted) == 2

    mod1 = ModifyProtocol(
        role="card",
        message_locn=1
    )
    
    mod2 = ModifyProtocol(
        role="reader",
        message_locn=1
    )

    assert rewards.most_desirable_mesg([mod1, mod2], in_agreement, not_in_agreement, encrypted) == False

    mod1 = ModifyProtocol(
        role="card",
        message_locn=4
    )
    
    mod2 = ModifyProtocol(
        role="reader",
        message_locn=4
    )

    assert rewards.most_desirable_mesg([mod1, mod2], in_agreement, not_in_agreement, encrypted) == True

    #simplified message flow
    message_flow = [
            "reader (message 2) --> card (message 2) \t:message not in agreement, not authenticated; encrypted message.",
            "card (message 3) --> reader (message 3) \t:message not in agreement, not authenticated; not encrypted message."
        ] 

    in_agreement, not_in_agreement, encrypted, not_encrypted = rewards.parse_and_classify(message_flow)

    assert len(in_agreement) == 0
    assert len(not_in_agreement) == 2
    assert len(encrypted) == 1
    assert len(not_encrypted) == 1

    mod1 = ModifyProtocol(
        role="card",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="reader",
        message_locn=2
    )

    assert rewards.most_desirable_mesg([mod1, mod2], in_agreement, not_in_agreement, encrypted) == True

    #simplified message flow
    message_flow = [
            "reader (message 2) --> card (message 2) \t:message not in agreement, not authenticated; not encrypted message.",
            "card (message 3) --> reader (message 3) \t:message not in agreement, not authenticated; not encrypted message."
        ] 

    in_agreement, not_in_agreement, encrypted, not_encrypted = rewards.parse_and_classify(message_flow)

    assert len(in_agreement) == 0
    assert len(not_in_agreement) == 2
    assert len(encrypted) == 0
    assert len(not_encrypted) == 2

    mod1 = ModifyProtocol(
        role="card",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="reader",
        message_locn=2
    )

    assert rewards.most_desirable_mesg([mod1, mod2], in_agreement, not_in_agreement, encrypted) == True

    message_flow =  [
            "resp (message 1) --> init (message 1) \t:message authenticated; encrypted message",
            "init (message 2) --> resp (message 2)  \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc n2 (pubk b-0))) but resp receives (recv (enc n2 (pubk b)))"
        ]
    
    in_agreement, not_in_agreement, encrypted, not_encrypted = rewards.parse_and_classify(message_flow)

    assert len(in_agreement) == 1
    assert len(not_in_agreement) == 1
    assert len(encrypted) == 2
    assert len(not_encrypted) == 0

    mod1 = ModifyProtocol(
        role="init",
        message_locn=1
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=1
    )

    assert rewards.most_desirable_mesg([mod1, mod2], in_agreement, not_in_agreement, encrypted) == True

    message_flow =  [
            "resp (message 1) --> init (message 1) \t:message authenticated; encrypted message",
            "init (message 2) --> resp (message 2)  \t:message not in agreement, not authenticated; encrypted message. init sends (send (enc n2 (pubk b-0))) but resp receives (recv (enc n2 (pubk b)))"
        ]
    
    in_agreement, not_in_agreement, encrypted, not_encrypted = rewards.parse_and_classify(message_flow)

    assert len(in_agreement) == 1
    assert len(not_in_agreement) == 1
    assert len(encrypted) == 2
    assert len(not_encrypted) == 0

    mod1 = ModifyProtocol(
        role="init",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=2
    )

    assert rewards.most_desirable_mesg([mod1, mod2], in_agreement, not_in_agreement, encrypted) == 0.5

    #----Messages with hash instead of encryption----
    #simplified message flow
    message_flow = [
            'resp (message 1) --> init (message 1) \t:message not in agreement, not authenticated; encrypted message; contains hash. resp sends (send (cat (hash n1) (enc n2 (pubk a)))) but init receives (recv (cat (hash n1-0) (enc n2 (pubk a))))', 'init (message 2) --> resp (message 2) \t:message authenticated; not encrypted message; contains hash'
        ] 

    in_agreement, not_in_agreement, encrypted, not_encrypted = rewards.parse_and_classify(message_flow)

    assert len(in_agreement) == 1
    assert len(not_in_agreement) == 1
    assert len(encrypted) == 2
    assert len(not_encrypted) == 0

    mod1 = ModifyProtocol(
        role="init",
        message_locn=2
    )
    
    mod2 = ModifyProtocol(
        role="resp",
        message_locn=2
    )

    assert rewards.most_desirable_mesg([mod1, mod2], in_agreement, not_in_agreement, encrypted) == True

def test_check_mesg_in_mesg_1():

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
    
    mod1 = ModifyProtocol(role="auth", message_locn=1, modified_message="(cat (enc (enc tc k n2 (privk as)) (pubk c)) c (enc ak c tk (ltk as t)) (enc ak n1 tk t k))")
    mod2 = ModifyProtocol(role="client", message_locn=1, modified_message="(cat (enc (enc tc k n2 (privk as)) (pubk c)) c tgt (enc ak n1 tk t k))")

    mesgs = [
        get_message_at_location(protocol, (mod.role, mod.message_locn))
        for mod in [mod1, mod2]
    ]

    assert all(m == mesgs[0] for m in mesgs) == False
    
    assert rewards.check_mesg_in_mesg([mod1, mod2], mesgs, protocol) == True

def test_check_mesg_in_mesg_2():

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
    
    mod2 = ModifyProtocol(role="auth", message_locn=1, modified_message="(cat (enc (enc tc k n2 (privk as)) (pubk c)) c (enc ak c tk (ltk as t)) (enc ak n1 tk t k))")
    mod1 = ModifyProtocol(role="client", message_locn=1, modified_message="(cat (enc (enc tc k n2 (privk as)) (pubk c)) c tgt (enc ak n1 tk t k))")

    mesgs = [
        get_message_at_location(protocol, (mod.role, mod.message_locn))
        for mod in [mod1, mod2]
    ]

    assert all(m == mesgs[0] for m in mesgs) == False
    
    assert rewards.check_mesg_in_mesg([mod1, mod2], mesgs, protocol) == True

def test_check_mesg_in_mesg_3():

    protocol = """(defprotocol test basic
  (defrole client
    (vars (a b c d text))
    (trace 
        (send a b c))
    )
  (defrole auth
    (vars (a b c d text) (abc mesg))
      (trace 
        (send abc))
    ))"""
    
    mod2 = ModifyProtocol(role="auth", message_locn=0, modified_message="a b c d")
    mod1 = ModifyProtocol(role="client", message_locn=0, modified_message="abc d")

    mesgs = [
        get_message_at_location(protocol, (mod.role, mod.message_locn))
        for mod in [mod1, mod2]
    ]

    assert all(m == mesgs[0] for m in mesgs) == False
    
    assert rewards.check_mesg_in_mesg([mod1, mod2], mesgs, protocol) == True

def test_check_mesg_in_mesg_4():

    protocol = """(defprotocol test basic
  (defrole client
    (vars (a b c d e text))
    (trace 
        (send a b c d))
    )
  (defrole auth
    (vars (a b c d e text) (ab cd mesg))
      (trace 
        (send ab cd))
    ))"""
    
    mod2 = ModifyProtocol(role="auth", message_locn=0, modified_message="a b c d e")
    mod1 = ModifyProtocol(role="client", message_locn=0, modified_message="ab cd e")

    mesgs = [
        get_message_at_location(protocol, (mod.role, mod.message_locn))
        for mod in [mod1, mod2]
    ]

    assert all(m == mesgs[0] for m in mesgs) == False
    
    assert rewards.check_mesg_in_mesg([mod1, mod2], mesgs, protocol) == True

def test_check_mesg_in_mesg_5():

    protocol = """(defprotocol test basic
  (defrole client
    (vars (a b c d e text))
    (trace 
        (send a b c d))
    )
  (defrole auth
    (vars (a b c d e text) (ab cd mesg))
      (trace 
        (send ab cd))
    ))"""
    
    mod1 = ModifyProtocol(role="auth", message_locn=0, modified_message="a b c d e")
    mod2 = ModifyProtocol(role="client", message_locn=0, modified_message="ab cd e")

    mesgs = [
        get_message_at_location(protocol, (mod.role, mod.message_locn))
        for mod in [mod1, mod2]
    ]

    assert all(m == mesgs[0] for m in mesgs) == False
    
    assert rewards.check_mesg_in_mesg([mod1, mod2], mesgs, protocol) == True