# © 2026 The MITRE Corporation. All Rights Reserved.

#common/extract_from_cpsa.py

## functions that pull directly from cpsa
## use extract_from_scm to pull right from .scm file

import re
from typing import Optional, Dict


def extract_role(defstrand: str) -> Optional[str]:
    """Helper to extract the role from a defrole."""
    pattern = re.compile(r'\(defstrand\s+([\w-]+)\s+')
    match = pattern.search(defstrand)
    return match.group(1) if match else None

def extract_defrole(defstrand: str) -> Optional[str]:
    """Helper to extract the role from a defrole."""
    pattern = re.compile(r'\(defrole\s+([\w-]+)\s+')
    match = pattern.search(defstrand)
    return match.group(1) if match else None

def extract_listener(deflistener: str) -> Optional[str]:
    """Helper to extract the listener from a deflistener."""
    pattern = re.compile(r'\(deflistener\b.*\)')
    match = pattern.search(deflistener)
    return match.group(0).split()[0][1:] if match else None

def extract_role_from_defstrand(defstrand: str) -> Optional[str]:
    """Extract role or listener from the defstrand."""
    # Attempt to extract the role first
    role = extract_role(defstrand)

    if role:
        return role

    # If no role found, attempt to extract the listener
    listener = extract_listener(defstrand)
    if listener:
        return listener

    # Return None if neither role nor listener is found
    return None

def extract_vars_info(defstrand: str) -> Dict[str, str]:
    """Helper to extract (VAR VAR) pairs from a defstrand."""
    vars_pattern = r'\(([\w-]+)\s+([\w-]+)\)'
    vars_info = re.findall(vars_pattern, defstrand)
    return dict(vars_info)
