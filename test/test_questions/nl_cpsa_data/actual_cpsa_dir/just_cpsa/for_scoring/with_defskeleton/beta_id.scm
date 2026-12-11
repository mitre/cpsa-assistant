(defprotocol betaid basic
  (defrole init
    (vars (n data) (a b c name))
    (trace
     (send (enc (enc n a b c (pubk c)) (pubk b))) 
     (recv (enc n (pubk a))))) 
  (defrole resp
    (vars (n data) (a b c name))
    (trace
     (recv (enc (enc n a b c (pubk c)) (pubk b))) 
     (send (enc n a b c (pubk c))) 
     (recv (enc n a b c (pubk b))) 
     (send (enc n (pubk a))))) 
  (defrole resp2
    (vars (n data) (a b c name))
    (trace
     (recv (enc n a b c (pubk c))) 
     (send (enc n a b c (pubk b))))))(defskeleton betaid (vars) (defstrand init 1))