# © 2026 The MITRE Corporation. All Rights Reserved.

import re
import json
import ast

from cpsa_assistant.common.state import ProtocolState, ShapeState, SuggestionState


def extract_modify_protocol(text):
    pattern = r"\[\[\s*##\s*(?:modify_protocol|mods)\s*##\s*\]\]\s*(.*?)\s*\[\[\s*##\s*completed\s*##\s*\]\]"
    match = re.search(pattern, text, re.DOTALL)

    if match:
        return match.group(1).strip()

    # Fallback: response may just be raw JSON
    try:
        parsed = json.loads(text.strip())

        if isinstance(parsed, (list, dict)):
            return text.strip()
    except json.JSONDecodeError:
        pass

    return None


def extract_protocol_state(text):
    protocol = extract_protocol(text)
    shape = extract_shape(text)

    protocol_state = ProtocolState(
        defprotocol=protocol,
        shapes=[ShapeState.from_dict(shape)]
    )

    return protocol_state

def extract_protocol(text):
    protocol = None
    pattern = r"\[\[\s*##\s*protocol\s*##\s*\]\]\s*(.*?)\s*\[\[\s*##"
    match = re.search(pattern, text, re.DOTALL)

    if match:
        protocol = match.group(1).strip()

    return protocol

def extract_goal(text):
    protocol = None
    pattern = r"\[\[\s*##\s*goal\s*##\s*\]\]\s*(.*?)\s*\[\[\s*##"
    match = re.search(pattern, text, re.DOTALL)

    if match:
        protocol = match.group(1).strip()

    return protocol

def extract_message_flow(text):
    message_flow = None
    pattern = r"\[\[\s*##\s*message_flow\s*##\s*\]\]\s*(.*?)\s*\[\[\s*##"
    match = re.search(pattern, text, re.DOTALL)

    if match:
        message_flow = match.group(1).strip()

    return message_flow

def extract_diff_vars(text):
    diff_vars = None
    pattern = r"\[\[\s*##\s*diff_vars\s*##\s*\]\]\s*(.*?)\s*\[\[\s*##"
    match = re.search(pattern, text, re.DOTALL)

    if match:
        diff_vars = match.group(1).strip()

    return diff_vars

def extract_goal_not_satisfied(text):
    goal_not_satisfied = None
    pattern = r"\[\[\s*##\s*goal_not_satisfied\s*##\s*\]\]\s*(.*?)\s*Respond"
    match = re.search(pattern, text, re.DOTALL)

    if match:
        goal_not_satisfied = match.group(1).strip()

    return goal_not_satisfied

def extract_shape(text):
    shape = {}
    shape["message_flow"] = ast.literal_eval(extract_message_flow(text))
    shape["diff_vars"] = ast.literal_eval(extract_diff_vars(text))
    shape["goal_not_satisfied"] = extract_goal_not_satisfied(text)
    return shape

def extract_dspy_markdown_blocks(text):
    return extract_modify_protocol(text)

def summarize_response(response):
    extracted_response = extract_dspy_markdown_blocks(response)
    return extracted_response

def extract_suggestion_state(text):
    modify_locations = convert_modify_locations(text["modify_locations"])
    modified_message = convert_modified_message(text["modified_message"])

    suggestion_state = SuggestionState(
        modify_locations=modify_locations,
        modified_message=modified_message
    )

    return suggestion_state

def convert_modify_locations(text):
    x = json.loads(text)
    if type(x) == list:
        x = x[0]

    #converting expected output from LLM to reward format
    modify_location = [[[x["role1"], x["loc1"]], [x["role2"], x["loc2"]]]]
    return modify_location

def convert_modified_message(text):
    modified_message = json.loads(text)
    return modified_message
