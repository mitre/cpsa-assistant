# © 2026 The MITRE Corporation. All Rights Reserved.

"""Helpers for splitting CPSA trace blocks into strand messages."""


def split_sections(trace_str):
    """Split parenthesized trace sections while retaining nested terms."""
    # Initialize variables
    sections = []
    stack = []
    start_idx = 0

    for i, char in enumerate(trace_str):
        if char == '(':
            if not stack:  # Stack is empty, this is the start of a new section
                start_idx = i
            stack.append('(')
        elif char == ')':
            stack.pop()
            if not stack:  # Stack is empty, this is the end of a section
                sections.append(trace_str[start_idx:i+1].strip())

    return sections

def split_trace(trace_str):
    """Return the messages for each strand in a CPSA traces block."""
    # Remove the outermost parentheses and split the trace into role traces
    trace_str = trace_str.strip()[8:-1].strip()  # Remove outer parentheses and trace
    role_traces = split_sections(trace_str)  # Split by roles

    # Process each role trace
    split_roles = []
    for role_trace in role_traces:
        role = role_trace.strip()[1:-1].strip()  # Remove outer parentheses and trace
        messages = split_sections(role)
        split_roles.append(messages)

    return split_roles
