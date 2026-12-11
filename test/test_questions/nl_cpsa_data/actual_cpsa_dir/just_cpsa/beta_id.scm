 (defprotocol betaid basic
  (defrole init
    (vars (n data) (a b c name))
    (trace
     (send (enc (enc n a b c (pubk c)) (pubk b))) ;primary
     (recv (enc n (pubk a))))) ;primary
  (defrole resp
    (vars (n data) (a b c name))
    (trace
     (recv (enc (enc n a b c (pubk c)) (pubk b))) ;primary
     (send (enc n a b c (pubk c))) ;secondary
     (recv (enc n a b c (pubk b))) ;secondary
     (send (enc n (pubk a))))) ;primary
  (defrole resp2
    (vars (n data) (a b c name))
    (trace
     (recv (enc n a b c (pubk c))) ;secondary
     (send (enc n a b c (pubk b)))))) ;secondary
     