(comment "CPSA 4.4.2")
(comment
  "All input read from ./test/test_data/actual_cpsa_dir/just_cpsa/for_scoring/with_defskeleton/bb.scm")

(defprotocol bb2 basic
  (defrole init
    (vars (a b name) (s text) (k skey))
    (trace (send (enc (enc k b (privk a)) (pubk b))) (recv (enc s k))))
  (defrole resp
    (vars (a b name) (s text) (k skey))
    (trace (recv (enc (enc k b (privk a)) (pubk b))) (send (enc s k))))
  (defgenrule neqRl_indx
    (forall ((x indx)) (implies (fact neq x x) (false))))
  (defgenrule neqRl_strd
    (forall ((x strd)) (implies (fact neq x x) (false))))
  (defgenrule neqRl_mesg
    (forall ((x mesg)) (implies (fact neq x x) (false)))))

(defskeleton bb2
  (vars (k skey) (a b name))
  (defstrand init 1 (k k) (a a) (b b))
  (traces ((send (enc (enc k b (privk a)) (pubk b)))))
  (label 0)
  (realized)
  (shape)
  (maps ((0) ((a a) (b b) (k k))))
  (origs))

(comment "Nothing left to do")
