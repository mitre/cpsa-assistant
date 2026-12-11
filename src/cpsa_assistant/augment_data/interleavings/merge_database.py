# © 2026 The MITRE Corporation. All Rights Reserved.

"""Pure transformations for interleavings, goals, and suggestions."""

from dataclasses import replace
import hashlib
from itertools import combinations, islice

from cpsa_assistant.common.interleaving_provenance import get_augmented_from
from cpsa_assistant.common.list_functions import (
    cpsa_to_lst,
    lst_to_cpsa,
    replace_in_nested
)
from cpsa_assistant.augment_data.interleavings.merge_protocols import change_vars_prot, merge_protocols
from cpsa_assistant.augment_data.interleavings.mappings import (
    change_vars_goal,
    make_ht_maps,
    make_strd_map,
    apply_ht_map_to_goal,
    map_prot_names
)
from cpsa_assistant.augment_data.interleavings.update_mod import update_modifications

from cpsa_assistant.common.state import MergedPair, MergedDBItem, ProtocolState, GoalState


def generate_DB_items_single_pair(input: ProtocolState, merged: MergedPair) -> list[MergedDBItem]:
    """Return remapped goals and suggestions for one source protocol and merged pair.

    Args:
        input: Source ProtocolState containing goals and suggestions.
        merged: MergedPair containing the source pair, merged variants, and
            variable-renaming maps. The input protocol must belong to the pair.

    Returns:
        MergedDBItem objects containing merged protocol text, an updated goal,
        and remapped ModifyProtocol objects for each source suggestion/variant.
    """
    goals = input.goals
    prot_pairs = []
    for goal in goals:
        for suggestion in goal.suggestions:

            # Record protocol being paired
            prot1, ct, _ = change_vars_prot(merged.pair[0], 0)
            prot2, _, _ = change_vars_prot(merged.pair[1], ct)
            new_prots = merged.merged.prots

            # Figure out which of prot1 or prot2 input corresponds to
            if input.defprotocol == merged.pair[0]:
                new_goal = change_vars_goal(goal.defgoal, merged.merged.pv_map1)
                pv_map = merged.merged.pv_map1
                ht_maps, _ = make_ht_maps(prot1, prot2, new_prots)
            elif input.defprotocol == merged.pair[1]:
                new_goal = change_vars_goal(goal.defgoal, merged.merged.pv_map2)
                pv_map = merged.merged.pv_map2
                _, ht_maps = make_ht_maps(prot1, prot2, new_prots)
            else:
                raise ValueError("input protocol is not one of the ones being merged")

            # convert renamed goal to list
            goal_lst = cpsa_to_lst(new_goal)

            # update goal indices for each merged prot and pair them
            for idx, prot in enumerate(new_prots):
                # update to get the new goal
                strd_map = make_strd_map({}, goal_lst)
                ng = apply_ht_map_to_goal(goal_lst, ht_maps[idx], strd_map)
                ng1 = replace_in_nested(ng, map_prot_names(prot1, prot2))
                new_goal = '(' + lst_to_cpsa(ng1) + ')'

                # update the suggested modification
                nm = update_modifications(suggestion.protocol_modifications, ht_maps[idx], pv_map)

                prot_pairs.append(MergedDBItem(prot, new_goal, nm))
    return prot_pairs


def iter_interleaved_protocols(
    protocols: list[ProtocolState],
    *,
    max_pairs: int | None = None,
    max_interleavings: int | None = None,
):
    """Yield merged protocol states with remapped goals and suggestions.

    Each state contains one goal and suggestion, retaining source metadata but
    leaving analysis and scores unset. Protocol text groups states belonging
    to the same merged protocol. No database access, CPSA, or scoring occurs.
    Provenance is a category-pair bucket key derived from the merged CPSA name;
    names outside the nine supported categories have no bucket key.

    max_pairs limits source pairs. max_interleavings limits variants per pair
    after enumeration, so it does not limit the memory used to enumerate a pair.
    """
    pairs = combinations(sorted(protocols, key=lambda p: p.defprotocol), 2)
    if max_pairs is not None:
        pairs = islice(pairs, max_pairs)
    for left, right in pairs:
        merged = merge_protocols(left.defprotocol, right.defprotocol)
        if max_interleavings is not None:
            merged.prots = merged.prots[:max_interleavings]
        pair = MergedPair((left.defprotocol, right.defprotocol), merged)
        for source in (left, right):
            for goal in source.goals:
                for suggestion in goal.suggestions:
                    single = replace(source, goals=[replace(goal, suggestions=[suggestion])])
                    for item in generate_DB_items_single_pair(single, pair):
                        digest = hashlib.sha256(item.merged_prot.encode()).hexdigest()
                        yield ProtocolState(
                            file_name=f"interleaving_{digest}",
                            defprotocol=item.merged_prot,
                            augmented_from=get_augmented_from(item.merged_prot),
                            goals=[GoalState(
                                defgoal=item.new_goal,
                                goal_type=goal.goal_type,
                                suggestions=[replace(
                                    suggestion,
                                    protocol_modifications=item.new_mods,
                                    suggestion_id=None, reward=None, score=None,
                                )],
                            )],
                        )
