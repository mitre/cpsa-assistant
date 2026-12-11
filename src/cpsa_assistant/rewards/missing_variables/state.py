# © 2026 The MITRE Corporation. All Rights Reserved.

from dataclasses import dataclass, field
from typing import List

@dataclass
class ModSignals:
    role_syntax: bool = True
    role_in_protocol: bool = False
    message_locn_syntax: bool = True
    message_locn_in_protocol: bool = False
    modified_message_syntax: bool = True
    valid_cpsa_mesg: bool = False
    mesg_only_contains_diff_vars: bool = 0.0
    correct_diff_vars_introduced: bool = False
    best_variable_placement: bool = False

    @property
    def all_valid_syntax(self) -> bool:
        return (
            self.role_syntax
            and self.message_locn_syntax
            and self.modified_message_syntax
        )


@dataclass
class MissingVariableSignals:
    json_parse: bool = True
    json_is_list: bool = True
    json_is_list_of_dicts: bool = True
    mods: List[ModSignals] = field(default_factory=list)
    mesg_pair_in_cpsa: bool = False
    mesg_pair_in_analysis: bool = False
    most_desirable_mesg: int = 0.0