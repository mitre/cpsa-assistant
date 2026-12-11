# © 2026 The MITRE Corporation. All Rights Reserved.

from cpsa_assistant.common.list_functions import (
    cpsa_to_lst,
    lst_to_cpsa, 
    replace_in_nested
)

from cpsa_assistant.common.state import(
    ModifyProtocol
)

def update_modifications(mods: list[ModifyProtocol], ht_map: dict, prot_vmap: dict) -> list[ModifyProtocol]:
    """Return repairs with role names, message indices, and message variables remapped.

    Read one-based heights from ht_map and return zero-based message_locn values.
    Leave the input modifications unchanged. Raise ValueError if a source role,
    message index, or required height-map entry is invalid.
    """
    new_mods = []
    for m in mods:
        context = f"role {m.role!r}, message index {m.message_locn!r}"
        if not isinstance(m.role, str) or not m.role:
            raise ValueError(f"Cannot remap {context}: a nonempty role is required.")
        if type(m.message_locn) is not int or m.message_locn < 0:
            raise ValueError(f"Cannot remap {context}: message index must be a nonnegative integer.")
        # Sometimes role names get a numerical suffix if it's the same as some variable
        if m.role in prot_vmap:
            rl = "\"" + prot_vmap[m.role] + "\""
        else:
            rl = "\"" + m.role + "\""
        loc = str(m.message_locn + 1) # add one to represent 1-based
        mesg_lst = cpsa_to_lst(m.modified_message)

        try:
            mapped_role = ht_map[rl]['1'][0].strip('"')
            mapped_index = int(ht_map[rl][loc][1]) - 1 # Subtract one to go back to 0-based
            if not mapped_role or mapped_index < 0:
                raise ValueError("The mapped role must be nonempty and message height must be positive.")
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
            raise ValueError(
                f"Cannot remap {context}: invalid or missing height mapping for {rl}, height {loc}."
            ) from error

        new_mod = ModifyProtocol(role=mapped_role, message_locn=mapped_index)

        new_mod.modified_message = '('+lst_to_cpsa(replace_in_nested(mesg_lst, prot_vmap))+')'

        new_mods.append(new_mod)
    return new_mods
