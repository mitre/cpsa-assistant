(defprotocol ns_hash basic
  (defrole init
    (vars (n1 n2 data) (a b name))
    (trace
     (send (enc n1 a (pubk b)))
     (recv (cat (hash n1) (enc n2 (pubk a))))
     (send (hash n2))))
  (defrole resp
    (vars (n1 n2 data) (a b name))
    (trace
     (recv (enc n1 a (pubk b)))
     (send (cat (hash n1) (enc n2 (pubk a))))
     (recv (hash n2)))))

(defgoal ns_hash
  (forall ((n2 data) (a b name) (z strd))
    (implies
      (and (p "resp" z 3) (p "resp" "n2" z n2) ;(p "resp" "n1" z n1)
        (p "resp" "b" z b) (p "resp" "a" z a) (non (privk a))
        (non (privk b)) (uniq-at n2 z 1))
      (exists ((z-0 strd))
        (and (p "init" z-0 3) ;(p "init" "n1" z-0 n1)
          (p "init" "n2" z-0 n2) (p "init" "a" z-0 a)
          (p "init" "b" z-0 b) (prec z 1 z-0 1) (prec z-0 2 z 2))))))

