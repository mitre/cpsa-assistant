# © 2026 The MITRE Corporation. All Rights Reserved.

from copy import deepcopy

import pytest

from cpsa_assistant.common.list_functions import cpsa_to_lst
from cpsa_assistant.common.state import ModifyProtocol, SuggestionState
from cpsa_assistant.score.incorporate_suggestion import incorporate_suggestion


@pytest.mark.parametrize("message_index", [-1, -2, -3, -4, -100])
def test_incorporate_suggestion_rejects_negative_indices(message_index):
    protocol = cpsa_to_lst("""(defprotocol demo basic
      (defrole init (vars (n m text))
        (trace (send n) (recv m) (send n))))""")
    original = deepcopy(protocol)
    suggestion = SuggestionState(protocol_modifications=[
        ModifyProtocol(role="init", message_locn=message_index, modified_message="m")
    ])

    with pytest.raises(ValueError, match="Message index must be a nonnegative integer"):
        incorporate_suggestion(protocol, [], suggestion)

    assert protocol == original
