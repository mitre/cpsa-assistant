# © 2026 The MITRE Corporation. All Rights Reserved.

from cpsa_assistant.common.list_functions import cpsa_to_lst
from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_and_parse_analysis
from .incorporate_suggestion import incorporate_suggestion
from cpsa_assistant.common.file_functions import convert_protocol_and_goal_lst
from cpsa_assistant.common.state import ProtocolState, SuggestionState


def generate_cpsa_with_suggestion(orig_analysis:ProtocolState,suggestion:SuggestionState):
    """Apply the message edits and return the new parsed CPSA goal analysis."""

    protocol_list = cpsa_to_lst(orig_analysis.defprotocol)
    defgoal_list = cpsa_to_lst(orig_analysis.defgoal)

    # put the suggestion into the protocol
    incorporate_suggestion(protocol_list, defgoal_list, suggestion)

    # call the analysis parsing script
    protocol, goal = convert_protocol_and_goal_lst(protocol_list, defgoal_list)
    new_cpsa_analysis = run_and_parse_analysis(protocol, goal)

    return new_cpsa_analysis
