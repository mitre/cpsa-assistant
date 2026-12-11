(NATURAL LANGUAGE: The bad-unilateral protocol involves two roles: the initiator (init) and the responder (resp).
From the initiator's point of view: The initiator begins by sending a message over a channel 'ch', which is an encryption of a nonce 'n' encrypted with an asymmetric key 'k'. The initiator then receives a message over the same channel, which is the nonce 'n'. It is assumed in all instances of the initiator that the nonce 'n' is uniquely-originating.
From the responder's point of view: The protocol begins by receiving a message over a channel 'ch', which is an encryption of a nonce 'n' with the inverse of the asymmetric key 'k'. The responder then sends a message over the same channel, this message is the nonce 'n'., CPSA PROTOCOL: (defprotocol bad-unilateral basic
  (defrole init
    (vars (ch chan) (n text) (k akey))
    (trace
     (send ch (enc n k))
     (recv ch n))
    (uniq-orig n)
    (inputs ch k)
    (outputs n))
  (defrole resp
    (vars (ch chan) (n text) (k akey))
    (trace
     (recv ch (enc n (invk k)))
     (send ch n))
    (inputs ch k)
    (outputs n)))
)
