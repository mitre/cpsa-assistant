# © 2026 The MITRE Corporation. All Rights Reserved.

from cpsa_assistant.common.extract_from_scm import (
    extract_block,
)
from functools import reduce
from cpsa_assistant.common.list_functions import (
    cpsa_to_lst,
    lst_to_cpsa, 
    replace_in_nested
)

def rolename(defrole: str) -> str:
    """Return the role name from a defrole expression.

    Raise ValueError if the expression is not a defrole.
    """
    role_lst = cpsa_to_lst(defrole)
    if role_lst[0] != 'defrole':
        raise ValueError("rolename requires a defrole as input")
    return role_lst[1]

def make_ht_maps(prot1: str, prot2: str, merged_prots: list[str]) -> tuple[list[dict]]:
    """Return message-height maps for both source protocols in each merged variant.

    Args:
        prot1: First protocol with variables already renamed for merging.
        prot2: Second protocol with variables already renamed for merging.
        merged_prots: Merged protocol variants in output order.

    Returns:
        Two lists of maps, one per source protocol, aligned with merged_prots.
        Each map associates a quoted source role and one-based message height
        with a quoted merged role and one-based message height.
    """
    # Extract defrole lists
    prot1_roles = extract_block(prot1, "defrole")
    prot2_roles = extract_block(prot2, "defrole")
    prot1_roles_lst = [cpsa_to_lst(role) for role in prot1_roles]
    prot2_roles_lst = [cpsa_to_lst(role) for role in prot2_roles]

    new_roles = [extract_block(merged_prot, "defrole") for merged_prot in merged_prots]
    new_traces = [([rolename(role[0])] + extract_block(role[0], "send", "recv"), 
                    [rolename(role[1])] + extract_block(role[1], "send", "recv")) for role in new_roles]

    # Save each trace with its role name in front
    prot1_traces = []
    for idx in range(len(prot1_roles)):
        prot1_traces.append([prot1_roles_lst[idx][1], 
            extract_block(prot1_roles[idx], 'send', 'recv')])
    prot2_traces = []
    for idx in range(len(prot2_roles)):
        prot2_traces.append([prot2_roles_lst[idx][1], 
                                extract_block(prot2_roles[idx], 'send', 'recv')])

    #for each new protocol or new_trace, make a height map for the goal
    # role1 : 0 |-> (new_role_name, new_index)
    prot_ht_maps = [[],[]]
    prot_traces = [prot1_traces, prot2_traces]
    for p_idx in new_traces: #p_idx is a pair of new protocol traces
        for i in [0,1]: #i indexes which protocol the ht_map is for
            ht_map = {}
            for trace in prot_traces[i]: #get the original trace
                ht_map["\""+trace[0]+"\""] = {} #make a map for this role and trace
                for idx in range(len(trace[1])): #source idx for map
                    for t_idx in range(len(p_idx)): #t_idx picks one of the protocol traces
                        for new_idx in range(1,len(p_idx[t_idx])): #scan along the trace
                            #Look for a message that matches the one at the source idx
                            if trace[1][idx] == p_idx[t_idx][new_idx]:
                                #add it to the height map, adding 1 to idx for 1-based
                                ht_map["\""+trace[0]+"\""][str(idx+1)] = (
                                    # no need to add 1 to new_idx because it's already 1-based
                                    "\""+p_idx[t_idx][0]+"\"",str(new_idx))
                if ht_map["\""+trace[0]+"\""] == {}:
                    raise Exception(f"Emtpy ht_map for {trace}")
            prot_ht_maps[i].append(ht_map)
    return prot_ht_maps[0], prot_ht_maps[1]

def make_strd_map(strd_map: dict, data: any) -> dict:
    """Populate and return the strand-variable-to-role map from goal predicates."""
    if isinstance(data, list):
        if len(data) == 4 and data[0] == 'p':
            strd_map[data[2]] = data[1]
            return strd_map
        else:
            return reduce(lambda x, y: make_strd_map(x, y), data, strd_map)
    else:
        return strd_map
    
def map_prot_names(prot1: str, prot2: str) -> dict:
    """Return a mapping from both source protocol names to their combined name."""
    prot1_name = cpsa_to_lst(prot1)[1]
    prot2_name = cpsa_to_lst(prot2)[1]
    new_name = prot1_name + "_" + prot2_name
    return {prot1_name: new_name, prot2_name: new_name}

def apply_ht_map_to_goal(data: any, htmap: dict, strd_map: dict):
    """Return a goal term with role names, heights, and event indices remapped.

    Use strd_map to identify roles in precedence and uniqueness predicates.
    Height-map entries are one-based; event indices remain zero-based.
    """
    if isinstance(data, list):
        # (p "role" strd_var ht)
        if len(data) == 4 and data[0] == 'p':
            return ['p', htmap[data[1]]['1'][0], data[2], htmap[data[1]][data[3]][1]]
        if len(data) == 5 and data[0] == 'p':
            return ['p', htmap[data[1]]['1'][0], data[2], data[3], data[4]]
        if len(data) == 4 and data[0] == 'uniq-at':
            # (uniq-at s z 0) uses index, not height
            # find which role z corresponds to, so we can use that ht_map
            role = strd_map[data[2]]
            return ['uniq-at', data[1], data[2], 
                    str(int(htmap[role][str(int(data[3])+1)][1])-1)]
        if len(data) == 5 and data[0] == 'prec':
            # (prec z0 idx0 z1 idx1)
            # find which roles z0 z1 correspond to, so we can use those ht_maps
            role1 = strd_map[data[1]]
            role2 = strd_map[data[3]]
            return ['prec', data[1], str(int(htmap[role1][str(int(data[2])+1)][1])-1), 
                            data[3], str(int(htmap[role2][str(int(data[4])+1)][1])-1)]
        else:
            return [apply_ht_map_to_goal(elt, htmap, strd_map) for elt in data]
    else:
        return data

def change_vars_goal(goal: str, pv_map: dict) -> str:
    """Return goal text with quoted names replaced using the protocol variable map."""
    goal_lst = cpsa_to_lst(goal)
    #make the corresponding map to use for replacing role variables in goals
    goal_vars = {}
    for v in pv_map:
        goal_vars["\""+v+"\""] = "\""+pv_map[v]+"\""

    #replace vars in goal_lst
    modified_goal_lst = replace_in_nested(goal_lst, goal_vars)
    new_goal = '(' + lst_to_cpsa(modified_goal_lst) + ')'

    return new_goal
