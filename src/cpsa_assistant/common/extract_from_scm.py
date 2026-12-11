# © 2026 The MITRE Corporation. All Rights Reserved.

#common/extract_from_scm.py

import os
import re
from typing import List

def extract_block(input_data, word, second_word=None):
    """
    Extracts blocks from a file or string content based on the provided word(s).

    Parameters:
    - input_data (str or dict): File path or dictionary containing the content.
    - word (str): The primary word to look for.
    - second_word (Optional[str]): The secondary word to look for.

    Returns:
    - blocks (list or None): List of extracted blocks, or None if no match is found for the primary word.
    """
    if isinstance(input_data, str):
        if os.path.isfile(input_data):
            with open(input_data, 'r') as file:
                content = file.read()
        else:
            content = input_data
    elif isinstance(input_data, dict):
        content = input_data.get('content', '')
    else:
        raise ValueError("input_data must be a valid file path or a str containing the content.")

    # Define patterns for primary and optional secondary word
    pattern1 = rf'\({word}\b'
    pattern2 = rf'\({second_word}\b' if second_word else None

    # Find all occurrences of the primary and/or secondary patterns
    block_starts = [(m.start(), m.group()) for m in re.finditer(pattern1, content)]

    if pattern2:
        block_starts += [(m.start(), m.group()) for m in re.finditer(pattern2, content)]

    if not block_starts:
        return 'E' #return E (for empty) as a place holder

    # Sort by the start positions to maintain order
    block_starts.sort(key=lambda x: x[0])

    # List to store the complete blocks
    blocks = []

    # Extract each block
    for start, _ in block_starts:
        end = find_matching_closing_index(start, content)
        if end != -1:
            blocks.append(content[start:end+1])

    return blocks

# Function to find the matching closing parenthesis for a given start position
def find_matching_closing_index(start_idx, content):
    stack = []
    for idx, char in enumerate(content[start_idx:], start=start_idx):
        if char == '(':
            stack.append('(')
        elif char == ')':
            if stack:
                stack.pop()
            if not stack:
                return idx
    return -1


def extract_defrole(defstrand: str) -> List[str]:
    """Helper to extract defroles from a defstrand."""
    return extract_block(defstrand, 'defrole')
