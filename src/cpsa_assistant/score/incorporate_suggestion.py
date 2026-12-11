# © 2026 The MITRE Corporation. All Rights Reserved.

from cpsa_assistant.common.list_functions import cpsa_to_lst, set_element_at_index, find_role, find_mesg
from cpsa_assistant.common.state import SuggestionState

def incorporate_suggestion(protocol_list, defgoal_list, suggestion:SuggestionState):
    """Apply suggested message edits to the protocol list in place."""

    modifications = suggestion.protocol_modifications

    for modification in modifications:
        role = modification.role
        mesg_num = modification.message_locn
        message = modification.modified_message

        # find where mesg in protocol
        role_index = find_role(protocol_list, role)
        message_index = find_mesg(role_index[0], mesg_num)

        # convert message suggestion into list
        suggestion_lst = cpsa_to_lst(message)

        # incorporate the suggestion into the protocol
        set_element_at_index(protocol_list, message_index, suggestion_lst)
