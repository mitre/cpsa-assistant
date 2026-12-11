# © 2026 The MITRE Corporation. All Rights Reserved.

from dataclasses import dataclass
from pathlib import Path
from .specs import *
from .config import get_database_path, get_prompt_path
from typing import Union

def _parse_prompt_spec(value: Union[str, PromptSpec]) -> PromptSpec:
    if isinstance(value, PromptSpec):
        return value

    key = str(value).strip().upper()
    aliases = {
        "B": PromptSpec.BASIC,
        "BASIC": PromptSpec.BASIC,
        "ESG": PromptSpec.ESG,
        "EFP": PromptSpec.EFP,
    }

    if key not in aliases:
        valid = ", ".join(aliases.keys())
        raise ValueError(f"Unknown prompt_spec: {value}. Valid options: {valid}")

    return aliases[key]


def _parse_database_spec(value: Union[str, DatabaseSpec]) -> DatabaseSpec:
    if isinstance(value, DatabaseSpec):
        return value

    key = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "seeds": DatabaseSpec.SEEDS,
        "payload_augs": DatabaseSpec.AUGMENTATIONS,
        "payloadaugs": DatabaseSpec.AUGMENTATIONS,
        "payload_augmentations": DatabaseSpec.AUGMENTATIONS,
        "interleavings": DatabaseSpec.INTERLEAVINGS,
        "interleaving": DatabaseSpec.INTERLEAVINGS,
    }

    if key not in aliases:
        valid = ", ".join(aliases.keys())
        raise ValueError(f"Unknown database_spec: {value}. Valid options: {valid}")

    return aliases[key]

@dataclass(frozen=True)
class Experiment:
    model: str
    prompt_spec: Union[str, PromptSpec]
    database_spec: Union[str, DatabaseSpec]
    n: int = 50
    seed: int = 17

    def __post_init__(self):        
        object.__setattr__(self, "prompt_spec", _parse_prompt_spec(self.prompt_spec))        
        object.__setattr__(self, "database_spec", _parse_database_spec(self.database_spec))                  
        object.__setattr__(self, "n",0)       

    @property
    def prompt_path(self) -> Path:
        return get_prompt_path(self.prompt_spec)

    @property
    def database_path(self) -> Path:
        return get_database_path(self.database_spec)

    @property
    def agentic_prompt_path(self) -> Path:
        return get_prompt_path(self.prompt_spec, agentic=True)


    @property
    def input_spec(self) -> InputSpec:
        return PROMPT_TO_INPUT[self.prompt_spec]

    @property
    def reward_spec(self) -> RewardSpec:
        input_spec = self.input_spec
        return INPUT_TO_REWARD[input_spec]

    @classmethod
    def from_user_input(
        cls,
        model: str,
        prompt: str,
        database: str,
        n: int = 50,
        seed: int = 17,
    ) -> "Experiment":
        return cls(
            model=model,
            prompt_spec=prompt,
            database_spec=database,
            n=n,
            seed=seed,
        )
    
EXPERIMENTS = {
    "1": Experiment(
        model="gpt-5.4",
        prompt_spec=PromptSpec.BASIC,
        database_spec=DatabaseSpec.SEEDS,
    ),
    "2": Experiment(
        model="gpt-5.4",
        prompt_spec=PromptSpec.ESG,
        database_spec=DatabaseSpec.SEEDS,
    ),
    "3": Experiment(
        model="gpt-5.4",
        prompt_spec=PromptSpec.EFP,
        database_spec=DatabaseSpec.SEEDS,
        n=0
    ),
}
