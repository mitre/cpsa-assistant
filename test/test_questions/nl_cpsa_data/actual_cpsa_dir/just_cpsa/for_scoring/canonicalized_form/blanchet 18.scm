(comment "CPSA 4.4.2")
(comment
  "All input read from ./test/test_data/actual_cpsa_dir/just_cpsa/for_scoring/with_defskeleton/blanchet 18.scm")

(defprotocol blanchet basic
  (defrole init
    (vars (a b name) (s skey) (d text))
    (trace (send (enc (enc s (privk a)) (pubk b))) (recv (enc d s)))
    (uniq-orig s))
  (defrole resp
    (vars (a b name) (s skey) (d text))
    (trace (recv (enc (enc s (privk a)) (pubk b))) (send (enc d s)))
    (uniq-orig d))
  (defgenrule neqRl_indx
    (forall ((x indx)) (implies (fact neq x x) (false))))
  (defgenrule neqRl_strd
    (forall ((x strd)) (implies (fact neq x x) (false))))
  (defgenrule neqRl_mesg
    (forall ((x mesg)) (implies (fact neq x x) (false)))))

(defskeleton blanchet
  (vars (s skey) (a b name))
  (defstrand init 1 (s s) (a a) (b b))
  (uniq-orig s)
  (traces ((send (enc (enc s (privk a)) (pubk b)))))
  (label 0)
  (realized)
  (shape)
  (maps ((0) ((a a) (b b) (s s))))
  (origs (s (0 0))))

(comment "Nothing left to do")
