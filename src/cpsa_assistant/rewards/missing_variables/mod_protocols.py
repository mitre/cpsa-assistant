# © 2026 The MITRE Corporation. All Rights Reserved.

import logging

from cpsa_assistant.common.extract_from_scm import extract_defrole
from cpsa_assistant.common.state import ProtocolScoringState, ModifyProtocol
from typing import List

from cpsa_assistant.rewards.missing_variables.state import MissingVariableSignals
from cpsa_assistant.common.list_functions import (
    cpsa_to_lst,
    get_message_at_location
)
from .utils import find_message_differences, parse_and_classify
from ..utils import safe_signal

logger = logging.getLogger(__name__)

def check_across_mods(mods: List[ModifyProtocol], mvs: MissingVariableSignals, ps: ProtocolScoringState):
    """Populate and return signals comparing the modifications as a group."""

    if len(ps.shapes) != 1:
        logger.warning("Cross-edit rewards require exactly one original CPSA shape; got %s.", len(ps.shapes))
        return mvs  # Return default signals if unexpected format

    shape = ps.shapes[0]

    in_agreement, not_in_agreement, encrypted, not_encrypted = parse_and_classify(shape.message_flow)

    mvs.mesg_pair_in_cpsa = mesg_pair_in_cpsa(mods, ps.defprotocol)
    mvs.mesg_pair_in_analysis = mesg_pair_in_analysis(mods, in_agreement, not_in_agreement)
    mvs.most_desirable_mesg = most_desirable_mesg(mods, in_agreement, not_in_agreement, encrypted)

    return mvs

@safe_signal(default=False)
def mesg_pair_in_cpsa(mods: List[ModifyProtocol], protocol):

    mesgs = [
        get_message_at_location(protocol, (mod.role, mod.message_locn))
        for mod in mods
    ]

    assert len(mesgs) == 2, "Expected exactly two modified messages for this reward component."

    if all(m == mesgs[0] for m in mesgs):
        return True
    else:
        return check_mesg_in_mesg(mods, mesgs, protocol)

def check_mesg_in_mesg(mods, mesgs, protocol):
    assert len(mesgs) == 2, "Expected exactly two modified messages for this reward component."

    assert len(mods) == 2, "Expected exactly two modified messages for this reward component."

    removed, added = find_message_differences(mesgs[0], mesgs[1])

    if len(removed) != len(added):
        return False

    roles = extract_defrole(protocol)

    assert len(roles) == 2, "Expected exactly two roles in the protocol for this reward component."

    role1_info = cpsa_to_lst(roles[0])
    role2_info = cpsa_to_lst(roles[1])

    role2_name = role2_info[1]

    role1_vars = mesg_sort(role1_info[2])
    role2_vars = mesg_sort(role2_info[2])

    v1, v2 = role1_vars, role2_vars

    if mods[0].role == role2_name:
        r1_diffs, r2_diffs = added, removed
    else:
        r1_diffs, r2_diffs = removed, added

    for d1, d2 in zip(r1_diffs, r2_diffs):
        if d1 == d2:
            continue

        if d1 != d2:
            #if one of them is a mesg than the other is okay
            if d1 in v1 or d2 in v2:
                continue
            else:
                return False

    return True


def mesg_sort(lst):
    for l in lst:
        if isinstance(l, list) and l and l[-1] == 'mesg':
            return l[:-1]
    return []

@safe_signal(default=False)
def mesg_pair_in_analysis(mods: List[ModifyProtocol], in_agreement, not_in_agreement):
    pair = [(mod.role, mod.message_locn) for mod in mods]
    location_pair = tuple(sorted(pair))  # sort by ('role', msg_index)

    def normalize_pairs(pairs):
        if not pairs:
            return []
        return [tuple(sorted(p)) for p in pairs]

    if in_agreement and location_pair in normalize_pairs(in_agreement):
        return True
    if not_in_agreement and location_pair in normalize_pairs(not_in_agreement):
        return True

    return False


@safe_signal(default=False)
def most_desirable_mesg(mods: List[ModifyProtocol], in_agreement, not_in_agreement, encrypted):

    pair = [(mod.role, mod.message_locn) for mod in mods]
    location_pair = tuple(sorted(pair))  # sort by ('role', msg_index)

    def normalize_pairs(pairs):
        if not pairs:
            return []
        return [tuple(sorted(p)) for p in pairs]

    if encrypted:
        #if there are any encrypted messages, then the message pair should be one of those
        if location_pair in normalize_pairs(encrypted):
            #if there are any authenticated messages, then the message pair should be one of those
            if in_agreement:
                if location_pair in normalize_pairs(in_agreement):
                    return 1.0
                elif not_in_agreement and location_pair in normalize_pairs(not_in_agreement):
                    return 0.5
            #if there are no authenticated messages, then just being encrypted is sufficient
            else:
                return 1.0
        else:
            return 0.0
    #if there is no encrypted message, then just choose any message pair
    else:
        return float(mesg_pair_in_analysis(mods, in_agreement, not_in_agreement))
