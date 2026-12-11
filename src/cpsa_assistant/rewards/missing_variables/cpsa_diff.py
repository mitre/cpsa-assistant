# © 2026 The MITRE Corporation. All Rights Reserved.

"""Extract and validate CPSA message edits for missing-variable rewards."""

from functools import lru_cache
from typing import Dict, List

from ...common.list_functions import cpsa_to_lst, get_message_at_location, lst_to_cpsa
from ...common.state import ModifyProtocol, ProtocolScoringState, SuggestionState


def _flatten_cat_terms(terms):
    """Expand cat groups within a message's terms without unwrapping constructors."""
    flattened = []
    for term in terms:
        if isinstance(term, list) and term and term[0] == "cat":
            flattened.extend(_flatten_cat_terms(term[1:]))
        else:
            flattened.append(term)
    return flattened


def is_additive_message_edit(original, modified) -> bool:
    """Keep original terms in order, allowing cat grouping and preserving keys."""
    if not isinstance(original, list) or not isinstance(modified, list):
        return original == modified
    if not original or not modified or original[0] != modified[0]:
        return False

    if original[0] == "enc":
        if len(original) < 3 or len(modified) < 3 or original[-1] != modified[-1]:
            return False
        original_terms, modified_terms = original[1:-1], modified[1:-1]
    else:
        original_terms, modified_terms = original[1:], modified[1:]

    # Compare concatenated message terms; encryption keys remain checked above.
    original_terms = _flatten_cat_terms(original_terms)
    modified_terms = _flatten_cat_terms(modified_terms)

    @lru_cache(maxsize=None)
    def aligns(original_index: int, modified_index: int) -> bool:
        if original_index == len(original_terms):
            return True
        if modified_index == len(modified_terms):
            return False
        return (
            is_additive_message_edit(
                original_terms[original_index], modified_terms[modified_index]
            )
            and aligns(original_index + 1, modified_index + 1)
        ) or aligns(original_index, modified_index + 1)

    return aligns(0, 0)


def all_modifications_replace_messages(
    protocol: ProtocolScoringState, suggestion: SuggestionState
) -> bool:
    """Recognize a set of whole-message replacements, not additions."""
    if not suggestion.protocol_modifications:
        return False

    for mod in suggestion.protocol_modifications:
        if not isinstance(mod.modified_message, str):
            return False
        try:
            original = get_message_at_location(
                protocol.defprotocol, (mod.role, mod.message_locn)
            )
            modified = cpsa_to_lst(mod.modified_message)
        except (AttributeError, IndexError, TypeError, ValueError):
            return False
        if is_additive_message_edit(original, modified):
            return False

    return True


def _role_messages_from_cpsa(protocol: str) -> Dict[str, List[str]]:
    """Extract trace messages for each role from a CPSA protocol."""
    protocol_lst = cpsa_to_lst(protocol)
    role_messages = {}

    for item in protocol_lst:
        if not isinstance(item, list) or len(item) < 2 or item[0] != "defrole":
            continue

        role = item[1]
        trace = next(
            (
                sub_item
                for sub_item in item
                if isinstance(sub_item, list) and sub_item and sub_item[0] == "trace"
            ),
            None,
        )

        if trace is None:
            role_messages[role] = []
            continue

        role_messages[role] = [
            lst_to_cpsa(event[1])
            for event in trace[1:]
            if isinstance(event, list) and len(event) >= 2 and event[0] in {"send", "recv"}
        ]

    return role_messages


def suggestion_from_cpsa_diff(
    original_protocol: str, new_protocol: str
) -> SuggestionState:
    """Convert changed trace messages into a suggestion for scoring."""
    original_role_messages = _role_messages_from_cpsa(original_protocol)
    new_role_messages = _role_messages_from_cpsa(new_protocol)

    if set(original_role_messages) != set(new_role_messages):
        raise ValueError("Original and new CPSA must contain the same roles")

    protocol_modifications = []
    for role, original_messages in original_role_messages.items():
        new_messages = new_role_messages[role]
        if len(original_messages) != len(new_messages):
            raise ValueError(
                f"Role '{role}' must have the same number of trace messages in both CPSAs"
            )

        for message_locn, (original_message, new_message) in enumerate(
            zip(original_messages, new_messages)
        ):
            if original_message != new_message:
                protocol_modifications.append(
                    ModifyProtocol(
                        role=role,
                        message_locn=message_locn,
                        modified_message=f"({new_message})",
                    )
                )

    return SuggestionState(protocol_modifications=protocol_modifications)
