# © 2026 The MITRE Corporation. All Rights Reserved.

import logging

from cpsa_assistant.common.list_functions import cpsa_to_lst, lst_to_cpsa, replace_in_nested
from cpsa_assistant.common.state import(
    RenamedProtocol,
    MergedProtList,
    MergedPair
)
from cpsa_assistant.common.extract_from_scm import (
    extract_block,
)
from itertools import combinations

logger = logging.getLogger(__name__)


def protocols(uaps):
    """Return sorted unique protocol texts and all distinct source pairs."""
    init_prots = [input.defprotocol for input in uaps]

    prots = sorted(set(init_prots))

    return prots, list(combinations(prots, 2))

def merge_all_protocols(uaps) -> list[MergedPair]:

    """Return compatible merged pairs from the supplied protocol states."""
    prots, prot_pairs = protocols(uaps)
    logger.debug("Merging %s seed protocols in %s pairs", len(prots), len(prot_pairs))

    merge_all = [MergedPair(prot_pair, merge_protocols(prot_pair[0], prot_pair[1])) for prot_pair in prot_pairs]
    merged = [m for m in merge_all if m.merged.prots != []]
    logger.debug("Found %s compatible merged protocol pairs", len(merged))
    return merged

def all_interleavings(list1: list[any], list2: list[any]) -> list[any]:
    """Return every interleaving while preserving the order within each input list."""
    if not list1:
        return [list2]
    if not list2:
        return [list1]

    res = []

    for rest in all_interleavings(list1[1:], list2):
        res.append([list1[0]] + rest)

    for rest in all_interleavings(list1, list2[1:]):
        res.append([list2[0]] + rest)

    return res

def merge_renamed_protocols(rnprot1: RenamedProtocol, rnprot2: RenamedProtocol) -> MergedProtList:
    # Assumes protocol variables have been renamed

    # Save merged protocol name for later
    """Return compatible merged variants and the source variable maps.

    The input RenamedProtocol objects must already use distinct variable names.
    """
    prot1 = rnprot1.prot
    prot2 = rnprot2.prot
    pv_map1 = rnprot1.pv_map
    pv_map2 = rnprot2.pv_map
    prot1_name = cpsa_to_lst(prot1)[1]
    prot2_name = cpsa_to_lst(prot2)[1]

    new_prot_name = prot1_name + "_" + prot2_name

    # Extract defrole lists
    prot1_roles = extract_block(prot1, "defrole")
    prot2_roles = extract_block(prot2, "defrole")
    prot1_roles_lst = [cpsa_to_lst(role) for role in prot1_roles]
    prot2_roles_lst = [cpsa_to_lst(role) for role in prot2_roles]


    # Save each trace with its role name in front: [rolename, [events]]
    prot1_traces = []
    for idx in range(len(prot1_roles)):
        prot1_traces.append([prot1_roles_lst[idx][1],
            extract_block(prot1_roles[idx], 'send', 'recv')])
    prot2_traces = []
    for idx in range(len(prot2_roles)):
        prot2_traces.append([prot2_roles_lst[idx][1],
                                extract_block(prot2_roles[idx], 'send', 'recv')])

    # Compute all interleavings of one trace from each protocol
    interleavings = []
    for prot1_trace in prot1_traces:
        for prot2_trace in prot2_traces:
            interleavings.append([prot1_trace[0], prot2_trace[0]] +
                                all_interleavings(prot1_trace[1],prot2_trace[1]))

    # Combine interleavings into valid pairs of traces
    new_traces = []
    for i in range(len(interleavings)):
        for j in range(i, len(interleavings)):
            #Ensure we only take interleavings with one copy of each role
            if (interleavings[i][0] != interleavings[j][0] and
                interleavings[i][1] != interleavings[j][1]):
                for k in interleavings[i][2:]:
                    for l in interleavings[j][2:]:
                        new_traces.append([interleavings[i][:2] + k,
                                           interleavings[j][:2] + l])

    new_roles = []
    # Each ts is a valid pair of interleaved traces
    for ts in new_traces:
        add_roles = []
        # Each t is one of the interleaved traces
        for t in ts:
            for r in prot1_roles_lst:
                if r[1] == t[0]: #role name matches first interleaved role
                    new_prot1_vars = r[2][1:] # store variable assignments
                    new_prot1_tail = r[4:] # store any post-trace declarations
            for r in prot2_roles_lst: #role name matches second interleaved role
                if r[1] == t[1]:
                    new_prot2_vars = r[2][1:]
                    new_prot2_tail = r[4:]
            # Create new combined role list with both sets of vars and decls
            new_rl_lst = ['defrole', t[0] + "_" + t[1], 
                          ['vars'] + new_prot1_vars + new_prot2_vars, 
                          ['trace'] + t[2:]] + new_prot1_tail + new_prot2_tail
            add_roles.append(new_rl_lst)
        new_roles.append(add_roles)
        # new_roles has the roles for new protocols

    # assemble the new roles into a protocol
    new_prots = []
    for rls in new_roles:
        prot = ['defprotocol', new_prot_name, 'basic'] + rls
        new_prots.append("(" + lst_to_cpsa(prot) + ")")
    return MergedProtList(new_prots, pv_map1, pv_map2)

def change_vars_prot(protocol: str, suffix: int) -> tuple[str, int, dict]:
    """Return protocol text with renamed variables, the next suffix, and the name map.

    Begin numbering variables at the supplied suffix to avoid collisions when
    renaming the next source protocol.
    """
    protocol_lst = cpsa_to_lst(protocol)

    #extract vars
    vars = extract_block(protocol, "vars")

    #change roles and vars into lists
    vars_lst = [cpsa_to_lst(var) for var in vars]

    #get all the vars
    pv_map = {}

    #if there are two roles with all the same vars some will be duplicates and rectified later
    for role_vars in vars_lst:
        for var in role_vars:
            if isinstance(var, list):
                for v in var[:-1]: #exclude the last element which is the type)
                    pv_map[v] = f"{v}_{str(suffix)}"
                    suffix += 1

    # Replace vars in protocol_lst
    modified_protocol_lst = replace_in_nested(protocol_lst, pv_map)
    new_cpsa = '(' + lst_to_cpsa(modified_protocol_lst) + ')'

    return new_cpsa, suffix, pv_map

def merge_protocols(prot1: str, prot2: str) -> MergedProtList:
    # Do not merge protocols with the same name
    """Rename variables and return compatible interleaved variants of two protocols.

    Return an empty variant list if the source protocols have the same name.
    """
    if cpsa_to_lst(prot1)[1] == cpsa_to_lst(prot2)[1]:
        return MergedProtList([],{},{})

    # Rename variables
    new_prot1, ct, pv_map1 = change_vars_prot(prot1, 0)
    new_prot2, _, pv_map2 = change_vars_prot(prot2, ct)

    # Return list of merged protocols and the protocol variable maps
    return merge_renamed_protocols(RenamedProtocol(new_prot1, pv_map1),
                                   RenamedProtocol(new_prot2, pv_map2))
