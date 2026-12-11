(defprotocol blanchet basic
  (defrole init
    (vars (a b name) (s skey) (d data))
    (trace (send (enc (enc s (privk a)) (pubk b))) (recv (enc d s))))
  (defrole resp
    (vars (a b name) (s skey) (d data))
    (trace (recv (enc (enc s (privk a)) (pubk b))) (send (enc d s)))))

(defgoal blanchet
  (forall ((d data) (s skey) (a b name) (z strd))
    (implies
      (and (p "resp" z 2) (p "resp" "d" z d) (p "resp" "s" z s)
        (p "resp" "a" z a) (p "resp" "b" z b) (non (privk a))
        (non (privk b)) (uniq s))
      (exists ((z-0 strd))
        (and (p "init" z-0 1) (p "init" "s" z-0 s) (p "init" "a" z-0 a)
          (p "init" "b" z-0 b) (prec z-0 0 z 0) (uniq-at s z-0 0))))))
