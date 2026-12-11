(comment "CPSA 4.4.2")
(comment
  "All input read from ./test/test_data/actual_cpsa_dir/just_cpsa/for_scoring/with_defskeleton/beta_id.scm")

(defprotocol betaid basic
  (defrole init
    (vars (n data) (a b c name))
    (trace (send (enc (enc n a b c (pubk c)) (pubk b)))
      (recv (enc n (pubk a)))))
  (defrole resp
    (vars (n data) (a b c name))
    (trace (recv (enc (enc n a b c (pubk c)) (pubk b)))
      (send (enc n a b c (pubk c))) (recv (enc n a b c (pubk b)))
      (send (enc n (pubk a)))))
  (defrole resp2
    (vars (n data) (a b c name))
    (trace (recv (enc n a b c (pubk c))) (send (enc n a b c (pubk b)))))
  (defgenrule neqRl_indx
    (forall ((x indx)) (implies (fact neq x x) (false))))
  (defgenrule neqRl_strd
    (forall ((x strd)) (implies (fact neq x x) (false))))
  (defgenrule neqRl_mesg
    (forall ((x mesg)) (implies (fact neq x x) (false)))))

(defskeleton betaid
  (vars (n data) (a b c name))
  (defstrand init 1 (n n) (a a) (b b) (c c))
  (traces ((send (enc (enc n a b c (pubk c)) (pubk b)))))
  (label 0)
  (realized)
  (shape)
  (maps ((0) ((n n) (a a) (b b) (c c))))
  (origs))

(comment "Nothing left to do")
