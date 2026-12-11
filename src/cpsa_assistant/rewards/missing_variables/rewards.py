# © 2026 The MITRE Corporation. All Rights Reserved.

import logging

from .syntax import json_parse_signal, mv_syntax
from typing import Any, Dict, List, Optional, Union
from .mesg_locn import mv_mod_locn
from .state import MissingVariableSignals, ModSignals
from ...common.state import ProtocolScoringState, ModifyProtocol, ShapeState, SuggestionState
from .mod_mesg import mv_mod_mesg
from .mod_protocols import check_across_mods
from .cpsa_diff import (
    suggestion_from_cpsa_diff,
)

logger = logging.getLogger(__name__)


def mv_rewards_from_cpsa_diff(
    original_protocol: str,
    new_protocol: str,
    shape: Dict[str, Any],
    expected_mods: Optional[int] = 2,
):
    """
    Given an original CPSA, a new CPSA, and the shape information, derive the
    suggestion-format message modifications and compute their reward.

    Return (reward, protocol state, suggestion state). States may be None when
    parsing or message-diff extraction fails.
    """
    try:
        if isinstance(shape, ShapeState):
            shape_obj = shape
        else:
            shape_obj = ShapeState.from_dict(shape)

        ps = ProtocolScoringState(
            defprotocol=original_protocol,
            shapes=[shape_obj]
        )

        ss = suggestion_from_cpsa_diff(original_protocol, new_protocol)
        if expected_mods is not None and len(ss.protocol_modifications) > expected_mods:
            return 0.0, ps, ss

    except Exception as e:
        logger.warning("Could not parse protocol, shape, or CPSA diff: %s", e)
        return -0.05, None, None

    return mv_rewards(ps, ss, expected_mods=expected_mods), ps, ss

def mv_rewards_from_llm(response: Union[str, List[Dict[str, Any]]], protocol: str, shape: Dict[str, Any], expected_mods: Optional[int] = 2):

    """
    Given a response from the LLM, the protocol, and the shape,
    compute the missing variable rewards.

    Args:
        response (Union[str, List[Dict[str, Any]]]): The response from the LLM.
        protocol (str): The protocol in CPSA syntax.
        shape (dict or ShapeState): The single original CPSA shape.
        expected_mods (int): Number of modifications expected for full credit.

    Returns:
        tuple: (reward, protocol state, suggestion state). States may be None
            when the input cannot be parsed.
    """
    try:
        if isinstance(shape, ShapeState):
            shape_obj = shape
        else:
            shape_obj = ShapeState.from_dict(shape)

        ps = ProtocolScoringState(
            defprotocol=protocol,
            shapes=[shape_obj]
        )

    except Exception as e:
        logger.warning("Could not parse protocol or shape: %s", e)
        return -0.05, None, None


    # Parse the response to extract modify protocol dicts
    mvs = MissingVariableSignals()
    #check if parseable json format
    if isinstance(response, list) and all(isinstance(item, dict) for item in response):
        modify_protocol_dicts = response
    elif isinstance(response, str):
        modify_protocol_dicts = json_parse_signal(response, mvs)

        if not mvs.json_parse or not mvs.json_is_list or not mvs.json_is_list_of_dicts or len(modify_protocol_dicts) == 0:
            return mv_rewards(ps, None, mvs, expected_mods=expected_mods), None, None
    else:
        raise ValueError("Unexpected response type")

    protocol_modifications = []
    for mod_dict in modify_protocol_dicts:

        #check syntax
        ms = ModSignals()
        ms = mv_syntax(mod_dict, ms)

        #put into correct format for reward calculations
        mod = ModifyProtocol.from_dict(mod_dict)
        protocol_modifications.append(mod)

        mvs.mods.append(ms)

    ss = SuggestionState(protocol_modifications=protocol_modifications)

    return mv_rewards(ps, ss, mvs, expected_mods=expected_mods), ps, ss

def mv_rewards(ps: ProtocolScoringState, ss: Optional[SuggestionState], mvs: Optional[MissingVariableSignals] = None, expected_mods: Optional[int] = 2):
    """Compute modification reward, returning -0.05 for a missing suggestion."""

    if ss is None:
        return -0.05

    if ss is not None:
        mvs = mv_rewards_signals(ps, ss, mvs)

    mod_rewards = []

    if mvs is not None:
        #max of 6
        combo_rewards = compute_across_mods_rewards(mvs)
        # All three parsing checks must pass to compute a modification reward.
        parse_rewards = compute_parse_rewards(mvs)
    else:
        combo_rewards = 0.0
        parse_rewards = 0.0

    #max of 14
    mod_rewards = complete_mod_rewards(mvs, mod_rewards, expected_mods)

    #got all parse rewards
    if parse_rewards == 3.0:
        return (mod_rewards + combo_rewards)/20.0
    else:
        return -0.05

def complete_mod_rewards(mvs, mod_rewards, expected_mods):
    """Average modification rewards over the expected count and penalize extras."""

    for mod in mvs.mods:
        mod_rewards.append(compute_mod_rewards(mod))

    # Missing modifications contribute zero; excess modifications incur a penalty.
    if len(mod_rewards) > expected_mods:
        mod_rewards = mod_rewards[:expected_mods]
        mod_rewards = sum(mod_rewards) / expected_mods if mod_rewards else 0.0
        mod_rewards = mod_rewards - 2
    else:
        mod_rewards = sum(mod_rewards) / expected_mods if mod_rewards else 0.0

    if mod_rewards > 14.0:
        logger.warning("Modification reward %s exceeds 14.0; capping at 14.0.", mod_rewards)
        mod_rewards = 14.0

    return mod_rewards

#max value is 14
def compute_mod_rewards(mod: ModSignals):
    """Combine syntax, location, and missing-variable signals, worth up to 14."""

    s0 = mod.role_syntax
    s1 = mod.role_in_protocol
    s2 = mod.message_locn_syntax
    s3 = mod.message_locn_in_protocol
    s4 = mod.modified_message_syntax
    s5 = mod.valid_cpsa_mesg
    s6 = mod.mesg_only_contains_diff_vars
    s7 = mod.correct_diff_vars_introduced
    s8 = mod.best_variable_placement

    #general syntax check
    raw = (
        1.0 * (s0 + s2 + s4)
        #general cpsa formatting
        + 1.0 * (s1 + s3 + s5)
        #checking the role, locn match the modified message (minus any diff vars)
        + 4.0 * int(s4 and s5) * s6
        #checking semantics of diff vars introduced
        + 2.0 * int(s6) * s7
        + 2.0 * int(s7) * s8
    )

    return raw

#max value is 6
def compute_across_mods_rewards(mvs: MissingVariableSignals):
    """Combine message-pair and message-selection signals, worth up to 6."""
    s0 = mvs.mesg_pair_in_cpsa
    s1 = mvs.mesg_pair_in_analysis
    s2 = mvs.most_desirable_mesg

    raw = (
        2.0 * (s0 + s1 + s2)
    )

    if raw > 6.0:
        logger.warning("Across-modification reward %s exceeds 6.0; capping at 6.0.", raw)
        raw = 6.0

    return raw

def compute_parse_rewards(mvs: MissingVariableSignals):
    """Count the three successful response-parsing checks."""
    s0 = mvs.json_parse
    s1 = mvs.json_is_list
    s2 = mvs.json_is_list_of_dicts

    raw = (
        1.0 * (s0 + s1 + s2)
    )

    return raw

def mv_rewards_signals(
        ps: ProtocolScoringState,
        ss: SuggestionState,
        mvs: Optional["MissingVariableSignals"] = None
    ):
    """Populate and return per-edit and cross-edit reward signals."""

    if mvs is None:
        mvs = MissingVariableSignals()

    # Calculate signals for each suggested modification.
    for (index, s) in enumerate(ss.protocol_modifications):
        mvs = mod_signals(s, mvs, ps, index)

    #check across suggestions for additional signals
    mvs = check_across_mods(ss.protocol_modifications, mvs, ps)

    return mvs

def mod_signals(
    mod: ModifyProtocol,
    mvs: MissingVariableSignals,
    ps: ProtocolScoringState,
    index: int
):
    """Populate the signals for one modification and return the signal collection."""
    # Get existing ModSignals at index or create new
    if index < len(mvs.mods):
        ms = mvs.mods[index]
    else:
        ms = ModSignals()
        # Append a placeholder now to reserve the index
        mvs.mods.append(ms)

    #Update syntax if needed
    ms.role_syntax = False if mod.role is None else isinstance(mod.role, str)
    ms.message_locn_syntax = False if mod.message_locn is None else isinstance(mod.message_locn, int)
    ms.modified_message_syntax = False if mod.modified_message is None else isinstance(mod.modified_message, str)

    # Update ModSignals
    ms = mv_mod_locn(mod, ps, ms)
    ms = mv_mod_mesg(mod, ps, ms)

    # Ensure it's stored in the correct position (update in place)
    mvs.mods[index] = ms

    return mvs
