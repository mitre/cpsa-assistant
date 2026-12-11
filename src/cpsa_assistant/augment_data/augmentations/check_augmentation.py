# © 2026 The MITRE Corporation. All Rights Reserved.

# check_augmentation.py

import re
import logging
import copy

from cpsa_assistant.common.list_functions import cpsa_to_lst, lst_to_cpsa, get_message_at_location
from cpsa_assistant.common.state import ProtocolScoringState, ProtocolState, DiffVar, GoalState
from cpsa_assistant.database.write_to_database import write_protocol_states
from cpsa_assistant.rewards.missing_variables.rewards import mv_rewards
from .merge_augmentations import merge_augmentations
from cpsa_assistant.score.generate_cpsa_with_suggestion_and_score import generate_cpsa_with_suggestion_and_score

logger = logging.getLogger(__name__)


def normalize_message_flow(flow):
    """Replace mismatching sent and received message terms with placeholders.

    Preserve role names and the surrounding message-flow description.
    """
    if not isinstance(flow, str):
        raise ValueError("Expected a string for the message flow")

    # Match and replace the specific structure of the message flow
    normalized_flow = re.sub(r'(\t:message not in agreement, not authenticated(?:; encrypted message)?\. .*? sends )(.*?)( but .*? receives )(.*)', r'\1*\3*', flow)

    return normalized_flow

def compare_normalized_message_flows(flow1, flow2):

    """Return whether message flows match after normalizing message terms."""
    normalized_flow1 = normalize_message_flow(flow1)
    normalized_flow2 = normalize_message_flow(flow2)

    if normalized_flow1 != normalized_flow2:
        return False  # Return false if any flow does not match

    return True  # All flows matched

def compare_message_flow(flows1, flows2):

    """Return comparison results for corresponding message-flow entries."""
    arr = []

    for mf1, mf2 in zip(flows1, flows2):

        if mf1 == mf2:
            arr.append(True)
        else:
            nmf = compare_normalized_message_flows(mf1, mf2)
            arr.append(nmf)


    return arr


def compare_diff_vars(diff_vars1, diff_vars2, payload_key):

    """Compare variable differences while ignoring bindings with payload-prefixed values.

    Return a list of comparison results; a length mismatch returns [False].
    """
    result = []

    if not isinstance(diff_vars1, list) or not isinstance(diff_vars2, list):
        raise ValueError("Both inputs must be lists.")

    if len(diff_vars1) != len(diff_vars2):
        return [False]

    for dv1, dv2 in zip(diff_vars1, diff_vars2):
        if not isinstance(dv1, DiffVar) or not isinstance(dv2, DiffVar):
            raise ValueError("Elements must be DiffVar objects.")

        if dv1.role != dv2.role:
            result.append(False)
            continue

        if dv1.values == ['None'] and dv2.values == ['None']:
            result.append(True)
            continue

        if dv1.values == ['None'] or dv2.values == ['None']:
            result.append(False)
            continue

        # Filter out bindings whose instantiated value starts with payload_key
        v1_filtered = {
            k: v for k, v in dv1.values.items()
            if not v.startswith(payload_key)
        }

        v2_filtered = {
            k: v for k, v in dv2.values.items()
            if not v.startswith(payload_key)
        }

        # Compare non-payload fields
        result.append(v1_filtered == v2_filtered)

    return result


def compare_and_save_analysis(db_path, new_analysis:GoalState, protocol:ProtocolState, payload, total_count, i, bad_aug_db, orig_analysis:GoalState, aug_protocol, new_filename):

    """Evaluate each remapped suggestion and save it to the appropriate database.

    Keep suggestions with reward and score equal to 1 in db_path. Save rejected
    suggestions to bad_aug_db when supplied. Return the updated index and supplied count.
    """
    for suggestion in orig_analysis.suggestions:

        new_suggestion = copy.deepcopy(suggestion)
        mods_copy = new_suggestion.protocol_modifications

        # Make a copy here before merging
        #update the message in the suggestion to be the merged message with the augmentation
        suggested_message_with_aug(mods_copy, aug_protocol)

        new_suggestion.protocol_modifications = mods_copy

        new_pss = ProtocolScoringState.from_goal(
            defprotocol=aug_protocol,
            augmented_from=protocol.file_name,
            goal=new_analysis,
        )

        reward = mv_rewards(new_pss, new_suggestion)

        score = generate_cpsa_with_suggestion_and_score(new_pss, new_suggestion)

        new_suggestion.reward = reward
        new_suggestion.score = score

        keep_analysis = True

        if reward != 1 or score != 1:
            keep_analysis = False

        logger.debug(
            "Augmentation %s: %s (reward=%s, score=%s)",
            new_filename, "keep" if keep_analysis else "discard", reward, score,
        )

        if keep_analysis:
            new_ps = ProtocolState(
                file_name=new_filename,
                defprotocol=aug_protocol,
                augmented_from=protocol.file_name,
                goals=[GoalState(
                    defgoal=new_analysis.defgoal,
                    goal_type=new_analysis.goal_type,
                    goal_satisfied_in_all_shapes=new_analysis.goal_satisfied_in_all_shapes,
                    listener_vars=new_analysis.listener_vars,
                    shapes=new_analysis.shapes,
                    cpsa_analysis=new_analysis.cpsa_analysis,
                    suggestions=[new_suggestion]
                )]
            )
            #save the good analysis
            write_protocol_states(db_path, [new_ps])

        else:
            if bad_aug_db is not None:
                rejected_goal = copy.deepcopy(new_analysis)
                rejected_goal.suggestions = [new_suggestion]
                rejected_protocol = ProtocolState(
                    file_name=new_filename,
                    defprotocol=aug_protocol,
                    augmented_from=protocol.file_name,
                    goals=[rejected_goal],
                )
                write_protocol_states(bad_aug_db, [rejected_protocol])
            i += 1

    return i, total_count

def suggested_message_with_aug(orig_sug, aug_protocol):

    """Merge augmented protocol messages into suggested repairs in place.

    Update each ModifyProtocol.modified_message at its role and zero-based
    message_locn. The function does not return the modified objects.
    """
    for mod in orig_sug:
        role = mod.role
        mesg_locn = mod.message_locn
        orig_mesg = cpsa_to_lst(mod.modified_message)

        aug_protocol_mesg = get_message_at_location(aug_protocol, (role, mesg_locn))

        # CASE 1: identical → keep original
        if orig_mesg == aug_protocol_mesg:
            mod.modified_message = "(" + lst_to_cpsa(orig_mesg) + ")"
            continue

        # CASE 2: different → merge
        new = merge_augmentations(orig_mesg, aug_protocol_mesg)

        mod.modified_message = "(" + lst_to_cpsa(new) + ")"
