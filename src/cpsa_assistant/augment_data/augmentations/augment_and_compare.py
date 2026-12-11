# © 2026 The MITRE Corporation. All Rights Reserved.

from collections import defaultdict
import logging

from cpsa_assistant.common.list_functions import cpsa_to_lst
from .augment import main_augment, create_augmentation
import copy
from cpsa_assistant.common.list_functions import lst_to_cpsa
from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_and_parse_analysis
from .check_augmentation import compare_and_save_analysis, suggested_message_with_aug
from .file_functions import suggestion_is_complete

from cpsa_assistant.common.state import GoalState, ProtocolState

from cpsa_assistant.database.get_from_database import fetch_protocols_queries_suggestions_with_score_reward_1


logger = logging.getLogger(__name__)


def auto_augment_and_compare(aug_goal, payload, db_path, db_path_out, bad_aug_db=None, no_run_db=None):
    """Generate and validate payload augmentations from eligible seed suggestions.

    Save passing suggestions to db_path_out and rejected suggestions to bad_aug_db
    when supplied. Stop at the candidate target or when combinations are exhausted.
    """
    protocols = fetch_protocols_queries_suggestions_with_score_reward_1(db_path)

    for protocol in protocols:
        logger.info("Augmenting seed protocol %s", protocol.file_name)
        # initialize current count of total augs
        total_count = 0
        # initalize iteration of aug
        i = 0

        ## reset combos and aug_dict
        combos = []
        aug_dict = defaultdict(lambda: {
            'augmentations': [],  # This will hold the types of augmentations applied
        })

        protocol_name = protocol.file_name
        protocol_list = cpsa_to_lst(protocol.defprotocol)

        #calculate all possible augmentations
        combos = main_augment(protocol_list, payload, aug_dict)

        while total_count < aug_goal:
            if len(combos) > i:

                # make a copy of the protocol
                protocol_list_copy = copy.deepcopy(protocol_list)

                # incorporate the augmenatation combination at i into the protocol list
                create_augmentation(combos[i], aug_dict, protocol_list_copy)

                aug_protocol = '(' + lst_to_cpsa(protocol_list_copy) + ')'

                analyze_score_compare_save(
                    db_path=db_path_out, protocol_list=protocol_list_copy, protocol=protocol,
                    payload=payload, i=i, total_count=total_count,
                    bad_aug_db=bad_aug_db, no_run_db=no_run_db, aug_protocol=aug_protocol,
                )
                total_count += 1
                i += 1
                logger.debug("Processed candidate %s for %s; total processed: %s", i, protocol_name, total_count)

            else:
                logger.info("No more candidates for %s after processing %s augmentations", protocol_name, total_count)

                break


def analyze_score_compare_save(db_path, protocol_list, protocol:ProtocolState, payload, i, total_count, bad_aug_db, no_run_db, aug_protocol):
    """Run CPSA and evaluate only source repairs without a complete saved result."""
    for idx, orig_analysis in enumerate(protocol.goals):

        assert protocol.defprotocol != aug_protocol, "The augmented protocol is the same as the original protocol, cannot compare analysis files."

        pending = []
        for suggestion in orig_analysis.suggestions:
            remapped = copy.deepcopy(suggestion)
            suggested_message_with_aug(remapped.protocol_modifications, aug_protocol)
            if not suggestion_is_complete(
                aug_protocol, orig_analysis.defgoal, remapped, [db_path, bad_aug_db],
            ):
                pending.append(suggestion)
        if not pending:
            logger.debug("All suggestions already complete for %s, goal %s", protocol.file_name, idx)
            continue

        new_filename = f"{protocol.file_name}_goal_{idx}_aug_{i}"
        logger.debug("Analyzing augmentation %s", new_filename)

        # Parse analysis results
        new_analysis = run_and_parse_analysis(aug_protocol, orig_analysis.defgoal)

        assert type(new_analysis) == GoalState, "CPSA analysis did not return a GoalState object."

        # Compare and update counts
        pending_goal = copy.copy(orig_analysis)
        pending_goal.suggestions = pending
        compare_and_save_analysis(db_path, new_analysis, protocol, payload, total_count, i, bad_aug_db, pending_goal, aug_protocol, new_filename)
