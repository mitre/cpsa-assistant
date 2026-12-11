# © 2026 The MITRE Corporation. All Rights Reserved.

from cpsa_assistant.rewards.missing_variables.state import ModSignals
from ...common.list_functions import (
    cpsa_to_lst,
    find_role,
    get_message_at_location
)
from ..utils import safe_signal
from cpsa_assistant.common.state import ProtocolScoringState, ModifyProtocol

def mv_mod_locn(mod: ModifyProtocol, ps: ProtocolScoringState, ms: ModSignals):
    """Populate and return ModSignals for the role and message location."""

    role = mod.role
    msg_locn = mod.message_locn

    ms.role_in_protocol = role_in_protocol(ps.defprotocol, role)
    ms.message_locn_in_protocol = location_in_protocol(ps.defprotocol, role, msg_locn)

    return ms

########################################
# Reward component helpers
########################################
@safe_signal(default=False)
def role_in_protocol(protocol, role):
    """Role must be a non-empty string."""
    return find_role(cpsa_to_lst(protocol), role) is not None

@safe_signal(default=False)
def location_in_protocol(protocol, role, msg_locn):
    """Check that the role contains the specified nonnegative message index."""
    return get_message_at_location(protocol, (role, msg_locn)) is not None
