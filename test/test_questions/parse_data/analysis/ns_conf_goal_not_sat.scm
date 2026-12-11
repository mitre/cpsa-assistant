;NOTE - this protocol is not an example to use, purely for testing when conf has a goal not sat
(defprotocol ns basic
(defrole init
(vars (a b name) (n1 n2 text))
(trace (send a)
(recv (enc n1 n2 (pubk a)))
(send (enc n2 (pubk b)))))
(defrole resp 
(vars (a b name) (n1 n2 text))
(trace (send a)
(recv (enc n1 n2 (pubk a)))
(send (enc n2 (pubk b))))))


;; goal from the manual
(defgoal ns
(forall ((a b name) (n1 text) (z0 z1 strd))
(implies
(and (p "init" z0 3) (p "init" "n1" z0 n1)
(p "init" "a" z0 a) (p "init" "b" z0 b)
(p "" z1 1) (p "" "x" z1 a) ; Listener
(non (privk a)) (non (privk b))
(uniq n1))
(false))))
