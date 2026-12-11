(defprotocol blanchet basic
  (defrole init
    (vars (a b name) (s skey) (d text))
    (trace
     (send (enc (enc s (privk a)) (pubk b)))
     (recv (enc d s)))
    (uniq-orig s))
  (defrole resp
    (vars (a b name) (s skey) (d text))
    (trace
     (recv (enc (enc s (privk a)) (pubk b)))
     (send (enc d s)))
    (uniq-orig d)))(defskeleton blanchet (vars) (defstrand init 1))