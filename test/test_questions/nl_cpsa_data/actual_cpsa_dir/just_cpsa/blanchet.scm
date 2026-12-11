
(defprotocol blanchet-fixed basic
  (defrole init
    (vars (a b name) (s skey) (d data))
    (trace
      ;; the shared key "s" and name of the resp are digitally signed by the init"s private key
      ;; this digital signature is then encrypted with the resp"s public key
      ;; init sends this message to the resp
     (send (enc (enc s b (privk a)) (pubk b)))
      ;; init receives message from resp
      ;; the shared key "s" is used to encrypt data "d"
     (recv (enc d s))))
  (defrole resp
    (vars (a b name) (s skey) (d data))
    (trace
      ;; resp receives message from init
      ;; the shared key "s" and name of the resp are digitally signed by the init"s private key
      ;; this digital signature is then encrypted with the resp"s public key
     (recv (enc (enc s b (privk a)) (pubk b)))
      ;; the shared key "s" (from the previous message) is used to encrypt data "d"
      ;; resp sends this message to init
     (send (enc d s))))
  (comment "Fixed Blanchets protocol using named asymmetric keys"))