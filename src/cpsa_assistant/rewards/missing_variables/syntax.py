# © 2026 The MITRE Corporation. All Rights Reserved.

import ast
from typing import Dict, Any, Optional
import json
from .state import ModSignals, MissingVariableSignals

def json_parse_signal(response: str, signals: MissingVariableSignals) -> Optional[Any]:
    """Parse a nonempty list of modification dictionaries and update signals."""
    #changing default to false since through LLM
    signals.json_parse = False
    signals.json_is_list = False
    signals.json_is_list_of_dicts = False

    parsed = None

    # --- First attempt: strict JSON ---
    try:
        parsed = json.loads(response)
        signals.json_parse = True
    except (json.JSONDecodeError, TypeError):
        pass

    # --- Fallback: Python literal parsing ---
    if parsed is None:
        try:
            parsed = ast.literal_eval(response)
            signals.json_parse = True
        except (ValueError, SyntaxError) as e:
            return None

    # Check if parsed JSON is a list of dicts
    if isinstance(parsed, list):
        signals.json_is_list = True
        if all(isinstance(item, dict) for item in parsed) and len(parsed) >= 1:
            signals.json_is_list_of_dicts = True
            return parsed
        else:
            signals.json_is_list_of_dicts = False
            return None
    else:
        signals.json_is_list = False
        return None

def mv_syntax(mod_dict: Dict[str, Any], ms: ModSignals):
    """Populate and return ModSignals for the modification field types."""
    ms.role_syntax = isinstance(mod_dict.get("role"), str)
    ms.message_locn_syntax = isinstance(mod_dict.get("message_locn"), int)
    ms.modified_message_syntax = isinstance(mod_dict.get("modified_message"), str)

    return ms
