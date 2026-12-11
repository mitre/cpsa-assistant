# © 2026 The MITRE Corporation. All Rights Reserved.

from rich import print

import pathlib
import random


from cpsa_assistant.database.get_from_database import fetch_protocols_queries_suggestions_with_score_reward_1, get_prompting_states_from_protocols, sample_protocol_scoring_states, sample_protocol_scoring_states_augmentations
from cpsa_assistant.model_io.specs import INPUT_FIELDS, InputSpec
from cpsa_assistant.model_io.specs import *
from cpsa_assistant.model_io.experiments import Experiment
from cpsa_assistant.model_io.config import get_database_path


def extract_examples_from_db(database_path: pathlib.Path):
    examples = get_prompting_states_from_protocols(fetch_protocols_queries_suggestions_with_score_reward_1(database_path))

    return examples

def load_interleaving_training(database_path: pathlib.Path, sample_number: int=6, seed: int=26):
    examples = sample_protocol_scoring_states(extract_examples_from_db(database_path),sample_number, seed)
    return examples

def load_augmentations_training(database_path: pathlib.Path, sample_number: int=4, seed: int=26):
    examples = sample_protocol_scoring_states_augmentations(extract_examples_from_db(database_path),sample_number, seed)
    return examples

def load_formated_examples(
        prompt_path: pathlib.Path,
        input_spec: INPUT_FIELDS,
        database_path: pathlib.Path | None = None,
        testing: bool = False):
    if database_path is None:
        database_path = get_database_path(DatabaseSpec.AUGMENTATIONS)
    formated_examples = []
    system_prompt_1 = prompt_path.read_text(encoding="utf-8")

    if ("interleavings" in str(database_path) and testing == True):
        examples = load_interleaving_training(database_path)
    elif ("augmentations" in str(database_path) and testing == True):
        examples = load_augmentations_training(database_path)
    else:
        examples = extract_examples_from_db(database_path)

    fields = INPUT_FIELDS[input_spec]

    for example in examples:
        assert len(example.shapes) == 1, "Expected exactly one shape per example"

        sections = []

        for section_name, extractor in fields:
            sections.append(
                f"""
                    [[ ## {section_name} ## ]]
                    {extractor(example)}
                    """
            )

        if input_spec == InputSpec.PGS:
            sections.append(
                """
                    Respond with the corresponding output fields, starting with the field
                    `[[ ## modify_protocol ## ]]` (must be formatted as a valid Python
                    list[Modify]), then `[[ ## completed ## ]]`.
                    """
            )
        elif input_spec == InputSpec.PGA:
            sections.append(
                """
                    Respond with the modified full protocol, starting with the field
                    `[[ ## modify_protocol ## ]]
                    MODIFIED_PROTOCOL
                    [[ ## completed ## ]]`.
                    """
            )

        user_content = "\n".join(sections)

        system_prompt = {'role': 'system', 'content': system_prompt_1}
        user_prompt = {'role': 'user', 'content': user_content}
        prompt = [system_prompt, user_prompt]
        answer = ""
        question = ""
        full_example = {"question": question, "answer": answer, "prompt": prompt}
        formated_examples.append(full_example)

    return formated_examples

def load_test_examples(
        prompt_path: pathlib.Path,
        input_spec: INPUT_FIELDS,
        database_path: pathlib.Path | None = None,
        n: int = 2,
        seed: int = 26):
    """
    This relies on a seed for reproducibility
    """
    random.seed(seed)
    testing_set = load_formated_examples(prompt_path, input_spec, database_path, True)
    if (n != 0 and n != 2):
        testing_set = random.sample(testing_set, n)
    return testing_set

def load_train_examples(
        prompt_path: pathlib.Path,
        input_spec: INPUT_FIELDS,
        database_path: pathlib.Path | None = None,
        n: int = 2,
        seed: int = 26):
    """
    This relies on a seed for reproducibility
    """

    formated_examples = load_formated_examples(prompt_path, input_spec, database_path)
    testing_set = load_test_examples(prompt_path, input_spec, database_path,n,seed)
    training_set = [item for item in formated_examples if item not in testing_set]
    return training_set

if __name__ == "__main__":

    experiment_info = Experiment(model="no-model",prompt_spec="ESG",database_spec="payloadaugs")
    formated_examples = load_train_examples(
        experiment_info.prompt_path,
        experiment_info.input_spec,
        experiment_info.database_path,
        experiment_info.n,
        experiment_info.seed,
    )

    print(len(formated_examples))

    print(formated_examples[1])
