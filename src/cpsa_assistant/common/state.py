# © 2026 The MITRE Corporation. All Rights Reserved.

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

@dataclass
class ModifyProtocol:
    role: Optional[str] = None
    message_locn: Optional[int] = None
    modified_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert ModifyProtocol to a dictionary."""
        return {
            "role": self.role,
            "message_locn": self.message_locn,
            "modified_message": self.modified_message
        }

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "ModifyProtocol":
        """Create a ModifyProtocol from a dictionary."""
        return ModifyProtocol(
            role=d.get("role") or None,
            message_locn=d.get("message_locn") if d.get("message_locn") is not None else None,
            modified_message=d.get("modified_message") or None
        )

@dataclass
class SuggestionState:
    suggestion_type: str = ""
    rationale: str = ""
    protocol_modifications: List[ModifyProtocol] = field(default_factory=list)
    suggestion_id: int = None
    reward: int = None
    score: int = None

    def __post_init__(self):
        # Convert dicts to ModifyProtocol automatically
        self.protocol_modifications = [
            loc if isinstance(loc, ModifyProtocol) else ModifyProtocol(**loc)
            for loc in self.protocol_modifications
        ]

    def is_empty(self) -> bool:
        return not (self.protocol_modifications)

    def to_dict(self) -> Dict[str, Any]:
        """Convert SuggestionState to a dictionary."""
        return {
            "suggestion_type": self.suggestion_type,
            "rationale": self.rationale,
            "protocol_modifications": [
                modification.to_dict() for modification in self.protocol_modifications
            ],
            "suggestion_id": self.suggestion_id,
            "reward": self.reward,
            "score": self.score,
        }

@dataclass
class DiffVar:
    role: str
    values: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "values": self.values
        }

    @staticmethod
    def from_dict(d: dict) -> "DiffVar":
        return DiffVar(
            role=d["role"],
            values=d.get("values", {})
        )


@dataclass
class ShapeState:
    must_exist_roles: List[str] = field(default_factory=list)
    message_flow: List[str] = field(default_factory=list)
    diff_vars: List[DiffVar] = field(default_factory=list)
    goal_not_satisfied: str = ""

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "ShapeState":
        """Create a ShapeState from a dictionary."""
        return ShapeState(
            must_exist_roles=d.get("must_exist_roles", []),
            message_flow=d.get("message_flow", []),
            diff_vars=[DiffVar(role=dd.get("role", ""), values=dd.get("values", {}))
                       for dd in d.get("diff_vars", [])],
            goal_not_satisfied=d.get("goal_not_satisfied", "")
        )
    def to_dict(self) -> Dict[str, Any]:
        """Convert the ShapeState to a dictionary."""
        return {
            "must_exist_roles": self.must_exist_roles,
            "message_flow": self.message_flow,
            "diff_vars": [{"role": dv.role, "values": dv.values} for dv in self.diff_vars],
            "goal_not_satisfied": self.goal_not_satisfied
        }

@dataclass
class GoalState:
    defgoal: str = ""
    goal_type: str = ""
    goal_satisfied_in_all_shapes: bool = False
    listener_vars: List[str] = field(default_factory=list)
    shapes: List[ShapeState] = field(default_factory=list)
    cpsa_analysis: str = ""
    suggestions: List[SuggestionState] = field(default_factory=list)
    query_id: int = None

@dataclass
class ProtocolState:
    file_name: str = ""
    defprotocol: str = ""
    augmented_from: str = ""
    goals: List[GoalState] = field(default_factory=list)


@dataclass
class AugmentationState:
    protocol: ProtocolState
    suggestion: SuggestionState

@dataclass
class RenamedProtocol:
    prot: str
    pv_map: dict

@dataclass
class MergedProtList:
    prots: list[str]
    pv_map1: dict
    pv_map2: dict

@dataclass
class MergedPair:
    pair: tuple[str]
    merged: MergedProtList

@dataclass
class MergedDBItem:
    merged_prot: str
    new_goal: str
    new_mods: dict


@dataclass
class ProtocolScoringState:
    defprotocol: str = ""
    augmented_from: str = ""
    defgoal: str = ""
    goal_type: str = ""
    goal_satisfied_in_all_shapes: bool = False
    listener_vars: List[str] = field(default_factory=list)
    shapes: List[ShapeState] = field(default_factory=list)
    cpsa_analysis: str = ""

    @classmethod
    def from_goal(
        cls,
        defprotocol: str,
        augmented_from: str,
        goal: GoalState
    ) -> "ProtocolScoringState":
        return cls(
            defprotocol=defprotocol,
            augmented_from=augmented_from,
            defgoal=goal.defgoal,
            goal_type=goal.goal_type,
            goal_satisfied_in_all_shapes=goal.goal_satisfied_in_all_shapes,
            listener_vars=goal.listener_vars,
            shapes=goal.shapes,
            cpsa_analysis=goal.cpsa_analysis
        )

    @classmethod
    def from_protocol_shape(
        cls,
        defprotocol: str,
        shapes: ShapeState
    ) -> "ProtocolScoringState":
        return cls(
            defprotocol=defprotocol,
            shapes=shapes
        )
