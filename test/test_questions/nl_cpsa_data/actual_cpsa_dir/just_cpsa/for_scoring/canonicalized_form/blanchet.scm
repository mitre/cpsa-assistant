(comment "CPSA 4.4.2")
(comment
  "All input read from ./test/test_data/actual_cpsa_dir/just_cpsa/for_scoring/with_defskeleton/blanchet.scm")

(defprotocol blanchet-fixed basic
  (defrole init
    (vars (a b name) (s skey) (d data))
    (trace (send (enc (enc s b (privk a)) (pubk b))) (recv (enc d s))))
  (defrole resp
    (vars (a b name) (s skey) (d data))
    (trace (recv (enc (enc s b (privk a)) (pubk b))) (send (enc d s))))
  (defgenrule neqRl_indx
    (forall ((x indx)) (implies (fact neq x x) (false))))
  (defgenrule neqRl_strd
    (forall ((x strd)) (implies (fact neq x x) (false))))
  (defgenrule neqRl_mesg
    (forall ((x mesg)) (implies (fact neq x x) (false)))))

(defskeleton blanchet-fixed
  (vars (s skey) (a b name))
  (defstrand init 1 (s s) (a a) (b b))
  (traces ((send (enc (enc s b (privk a)) (pubk b)))))
  (label 0)
  (realized)
  (shape)
  (maps ((0) ((a a) (b b) (s s))))
  (origs))

(comment "Nothing left to do")
