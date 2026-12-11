# © 2026 The MITRE Corporation. All Rights Reserved.

import logging

from cpsa_assistant.rewards.missing_variables.state import ModSignals
from ...common.list_functions import (
    cpsa_to_lst,
    get_message_at_location,
    lst_to_cpsa
)
from ..utils import safe_signal
from .utils import remove_quoted_terms, find_added_elements, contains_added_enc
from cpsa_assistant.common.state import ProtocolScoringState, ModifyProtocol

logger = logging.getLogger(__name__)

def mv_mod_mesg(mod: ModifyProtocol, ps: ProtocolScoringState, ms: ModSignals):
    """Populate and return ModSignals for message syntax and variable placement."""

    mesg = mod.modified_message
    role = mod.role
    msg_locn = mod.message_locn

    if mesg is not None:
        lst_modified_msg = cpsa_to_lst(mesg)
    else:
        return ms

    if len(ps.shapes) != 1:
        logger.warning("Message rewards require exactly one original CPSA shape; got %s.", len(ps.shapes))
        return ms  # Return default signals if unexpected format

    shape = ps.shapes[0]
    diff_vars = extract_diff_vars(shape.diff_vars)


    try:
        msg_at_location = get_message_at_location(ps.defprotocol, (role, msg_locn))
    except Exception:
        msg_at_location = None
        # Invalid locations are reflected in the reward signals.

    ms.valid_cpsa_mesg = valid_cpsa_mesg(lst_modified_msg)
    ms.mesg_only_contains_diff_vars = only_diff_vars(lst_modified_msg, msg_at_location, diff_vars)
    ms.correct_diff_vars_introduced = correct_diff_variable_introduced(shape, lst_modified_msg, msg_at_location)
    ms.best_variable_placement = var_in_enc(lst_modified_msg, msg_at_location)

    return ms

########################################
# Reward component helpers
########################################
@safe_signal(default=False)
def valid_cpsa_mesg(modify_message):
    """Modified message must be valid CPSA syntax."""
    term_list = ['enc', 'privk', 'pubk', 'hash', 'cat', 'invk', 'bltk', 'ltk']

    # Remove quoted terms recursively
    msg = remove_quoted_terms(modify_message)

    def traverse(element):
        """Recursively traverse msg and sublists."""
        if isinstance(element, list):
            if not element:  # empty list is okay
                return True
            first_element = element[0]

            if first_element in term_list:
                # Apply term-specific length rules
                if first_element in ['ltk', 'bltk'] and len(element) != 3:
                    return False
                elif first_element in ['invk', 'pubk', 'privk'] and len(element) != 2:
                    return False
            else:
                return False  # Invalid term

            # Recurse into every item in the sublist
            for sub in element:
                if not traverse(sub):
                    return False

        return True

    return traverse(msg)

@safe_signal(default=0.0)
def only_diff_vars(msg_suggested, msg_original, diff_vars):
    """
    Ensure the single difference is a variable already in DIFF_VARS.
    """
    diff = find_added_elements(msg_original, msg_suggested)

    #half credit if right message but no diff variable introduced
    if diff is None or (isinstance(diff, list) and len(diff) == 0):
        return 0.5

    for var in diff:
        if isinstance(var, list) and len(var) > 1:
            var = '(' + lst_to_cpsa(var) + ')'

        if var not in diff_vars:
            return 0.0

    return 1.0

@safe_signal(default=False)
def correct_diff_variable_introduced(shape, msg_suggested, msg_original):
    goal = shape.goal_not_satisfied
    goal_lst = cpsa_to_lst('(' + goal + ')')
    goal_var_lst = [lst for lst in goal_lst if len(lst) == 5]
    goal_var = [lst[2].strip('"') for lst in goal_var_lst if lst[0] != 'prec']

    diff = find_added_elements(msg_original, msg_suggested)

    if diff is None or (isinstance(diff, list) and len(diff) == 0):
        return False

    for var in diff:
        if isinstance(var, list) and len(var) > 1:
            var = '(' + lst_to_cpsa(var) + ')'
        if var not in goal_var:
            return False
    return True

@safe_signal(default=False)
def var_in_enc(msg_suggested, msg_original):
    """
    Return True iff the single differing term occurs in the
    plaintext of some (possibly nested) encryption.
    """
    diff = find_added_elements(msg_original, msg_suggested)
    if diff is None or (isinstance(diff, list) and len(diff) == 0):
        return False

    def walk(term, var, in_plaintext=False):
        """
        term: current CPSA term
        var: variable we are looking for
        in_plaintext: True iff this term is inside the plaintext
                      of some encryption
        """
        if term == var:
            return in_plaintext

        if not isinstance(term, list):
            return False

        # Encryption node
        if term and term[0] in ('enc', 'hash'):
            #exclude the key if encryption
            plaintext = term[1:-1] if term[0] == 'enc' else term[1:]
            key = term[-1]

            # Walk plaintext with in_plaintext=True
            for t in plaintext:
                if walk(t, var, in_plaintext=True):
                    return True

            # Walk key with in_plaintext=False
            return walk(key, var, in_plaintext=False)

        # Any other list: propagate context unchanged
        return any(walk(t, var, in_plaintext) for t in term)

    for var in diff:
        if not walk(msg_suggested, var, in_plaintext=False):
            return False

    return True

def extract_diff_vars(diff_vars):
    """Flatten CPSA diff-vars structure."""
    vars = []

    for d in diff_vars:
        for val in d.values:
            vars.append(val)

    return vars

@safe_signal(default=0.0)
def enc_added(msg_suggested, msg_original):
    """
    Ensure the difference is just an encryption added
    """
    #half credit if right message but nothing changed
    if msg_suggested == msg_original:
        return 0.5

    return int(contains_added_enc(msg_original, msg_suggested))
