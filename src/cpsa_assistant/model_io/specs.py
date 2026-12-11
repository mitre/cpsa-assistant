# © 2026 The MITRE Corporation. All Rights Reserved.

from enum import Enum
from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_analysis_get_txt
from cpsa_assistant.rewards.missing_variables.rewards import mv_rewards_from_llm, mv_rewards_from_cpsa_diff
from cpsa_assistant.model_io.parsers import extract_protocol_state, extract_suggestion_state, summarize_response, extract_protocol, extract_shape, extract_goal
from cpsa_assistant.run_and_parse_analysis.parse_analysis import run_and_parse_analysis


class InputSpec(Enum):
    PGA = "protocol_goal_analysis"
    PGS = "protocol_goal_shape"

class RewardSpec(Enum):
    PROTOCOL = "protocol"
    SUGGESTION = "suggestion"

class PromptSpec(Enum):
    BASIC = "basic.txt"
    EFP = "expert_crafted_full_protocol" 
    ESG = "expert_crafted_suggestion_output_with_goal_input"

class DatabaseSpec(Enum):
    SEEDS = "seeds"
    AUGMENTATIONS = "augmentations"
    INTERLEAVINGS = "interleavings"

INPUT_TO_REWARD = {
    InputSpec.PGA: RewardSpec.PROTOCOL,
    InputSpec.PGS: RewardSpec.SUGGESTION,
}

PROMPT_TO_INPUT = {
    PromptSpec.BASIC: InputSpec.PGA,
    PromptSpec.EFP: InputSpec.PGA,
    PromptSpec.ESG: InputSpec.PGS,
}

INPUT_FIELDS = {
    InputSpec.PGA: [
        ("protocol", lambda ex: ex.defprotocol),
        ("goal", lambda ex: ex.defgoal),
        ("cpsa_analysis", lambda ex: ex.cpsa_analysis),
    ],

    InputSpec.PGS: [
        ("protocol", lambda ex: ex.defprotocol),
        ("goal", lambda ex: ex.defgoal),
        ("message_flow", lambda ex: ex.shapes[0].message_flow),
        ("diff_vars",
            lambda ex: [dv.to_dict() for dv in ex.shapes[0].diff_vars]
        ),
        ("goal_not_satisfied",
            lambda ex: str(ex.shapes[0].goal_not_satisfied)
        ),
    ],
}

REWARD_FIELDS = {
    RewardSpec.PROTOCOL: {
        "function": mv_rewards_from_cpsa_diff,
        "args": lambda question, response: (
            lambda protocol, goal, extracted_response: {
                "original_protocol": protocol,
                "new_protocol": extracted_response,
                "shape": run_and_parse_analysis(
                    protocol,
                    goal,
                ).shapes[0],
            }
        )(
            extract_protocol(question),
            extract_goal(question),
            summarize_response(response),
        ),
    },
    RewardSpec.SUGGESTION: {
        "function": mv_rewards_from_llm,
        "args": lambda question, response: {
            "response": summarize_response(response),
            "protocol": extract_protocol(question),
            "shape": extract_shape(question),
        },
    },
}

