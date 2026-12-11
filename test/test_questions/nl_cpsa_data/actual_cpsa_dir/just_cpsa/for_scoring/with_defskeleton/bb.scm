(defprotocol bb2 basic
  (defrole init
    (vars (a b name) (s text) (k skey))
    (trace
     (send (enc (enc k b (privk a)) (pubk b)))
     (recv (enc s k))))
  (defrole resp
    (vars (a b name) (s text) (k skey))
    (trace
     (recv (enc (enc k b (privk a)) (pubk b)))
     (send (enc s k)))))(defskeleton bb2 (vars) (defstrand init 1))