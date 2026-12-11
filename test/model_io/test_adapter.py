# © 2026 The MITRE Corporation. All Rights Reserved.

import pytest

from cpsa_assistant.model_io.adapter import (
    load_formated_examples,
    load_train_examples,
    load_test_examples,
)
from cpsa_assistant.model_io.specs import (
    InputSpec,
)


# ------------------------------------------------------------------
# Fake objects
# ------------------------------------------------------------------

class FakeDiffVar:
    def __init__(self, name, value):
        self.name = name
        self.value = value

    def to_dict(self):
        return {
            "name": self.name,
            "value": self.value,
        }


class FakeShape:
    def __init__(self):
        self.message_flow = "A -> B"
        self.diff_vars = [
            FakeDiffVar("x", 1),
            FakeDiffVar("y", 2),
        ]
        self.goal_not_satisfied = "secret not achieved"


class FakeProtocolState:
    def __init__(self):
        self.defprotocol = "protocol test"
        self.defgoal = "goal test"
        self.cpsa_analysis = "PRECOMPUTED ANALYSIS"
        self.shapes = [FakeShape()]


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------

@pytest.fixture
def prompt_file(tmp_path):
    path = tmp_path / "prompt.txt"
    path.write_text("SYSTEM PROMPT")
    return path


@pytest.fixture
def fake_examples():
    return [FakeProtocolState() for _ in range(5)]


# ------------------------------------------------------------------
# InputSpec tests
# ------------------------------------------------------------------

@pytest.mark.parametrize(
    "input_spec, expected_fields",
    [
        (
            InputSpec.PGA,
            [
                "[[ ## protocol ## ]]",
                "[[ ## goal ## ]]",
                "[[ ## cpsa_analysis ## ]]",
            ],
        ),
        (
            InputSpec.PGS,
            [
                "[[ ## protocol ## ]]",
                "[[ ## goal ## ]]",
                "[[ ## message_flow ## ]]",
                "[[ ## diff_vars ## ]]",
                "[[ ## goal_not_satisfied ## ]]",
            ],
        ),
    ],
)
def test_correct_fields_rendered(
    monkeypatch,
    prompt_file,
    fake_examples,
    input_spec,
    expected_fields,
):
    import cpsa_assistant.model_io.adapter as adapter

    monkeypatch.setattr(
        adapter,
        "extract_examples_from_db",
        lambda db_path: fake_examples,
    )

    formatted = load_formated_examples(
        prompt_file,
        input_spec,
    )

    prompt_text = formatted[0]["prompt"][1]["content"]

    for field in expected_fields:
        assert field in prompt_text


# ------------------------------------------------------------------
# Content tests
# ------------------------------------------------------------------

def test_protocol_present(
    monkeypatch,
    prompt_file,
    fake_examples,
):
    import cpsa_assistant.model_io.adapter as adapter

    monkeypatch.setattr(
        adapter,
        "extract_examples_from_db",
        lambda db_path: fake_examples,
    )

    formatted = load_formated_examples(
        prompt_file,
        InputSpec.PGS,
    )

    prompt_text = formatted[0]["prompt"][1]["content"]

    assert "protocol test" in prompt_text


def test_goal_present_for_pga(
    monkeypatch,
    prompt_file,
    fake_examples,
):
    import cpsa_assistant.model_io.adapter as adapter

    monkeypatch.setattr(
        adapter,
        "extract_examples_from_db",
        lambda db_path: fake_examples,
    )

    formatted = load_formated_examples(
        prompt_file,
        InputSpec.PGA,
    )

    prompt_text = formatted[0]["prompt"][1]["content"]

    assert "goal test" in prompt_text


def test_message_flow_present(
    monkeypatch,
    prompt_file,
    fake_examples,
):
    import cpsa_assistant.model_io.adapter as adapter

    monkeypatch.setattr(
        adapter,
        "extract_examples_from_db",
        lambda db_path: fake_examples,
    )

    formatted = load_formated_examples(
        prompt_file,
        InputSpec.PGS,
    )

    prompt_text = formatted[0]["prompt"][1]["content"]

    assert "A -> B" in prompt_text


# ------------------------------------------------------------------
# Analysis test
# ------------------------------------------------------------------

def test_precomputed_analysis_present(
    monkeypatch,
    prompt_file,
    fake_examples,
):
    import cpsa_assistant.model_io.adapter as adapter

    monkeypatch.setattr(
        adapter,
        "extract_examples_from_db",
        lambda db_path: fake_examples,
    )

    formatted = load_formated_examples(
        prompt_file,
        InputSpec.PGA,
    )

    prompt_text = formatted[0]["prompt"][1]["content"]

    assert fake_examples[0].cpsa_analysis in prompt_text


# ------------------------------------------------------------------
# Sampling tests
# ------------------------------------------------------------------

def test_train_examples_count(
    monkeypatch,
    prompt_file,
):
    import cpsa_assistant.model_io.adapter as adapter

    fake = [{"id": i} for i in range(20)]

    monkeypatch.setattr(
        adapter,
        "load_formated_examples",
        lambda *args, **kwargs: fake,
    )

    train = load_train_examples(
        prompt_file,
        InputSpec.PGS,
        n=5,
    )

    assert len(train) == 15


def test_train_examples_reproducible(
    monkeypatch,
    prompt_file,
):
    import cpsa_assistant.model_io.adapter as adapter

    fake = [{"id": i} for i in range(20)]

    monkeypatch.setattr(
        adapter,
        "load_formated_examples",
        lambda *args, **kwargs: fake,
    )

    train1 = load_train_examples(
        prompt_file,
        InputSpec.PGS,
        n=5,
        seed=17,
    )

    train2 = load_train_examples(
        prompt_file,
        InputSpec.PGS,
        n=5,
        seed=17,
    )

    assert train1 == train2


def test_test_set_is_complement(
    monkeypatch,
    prompt_file,
):
    import cpsa_assistant.model_io.adapter as adapter

    fake = [{"id": i} for i in range(20)]

    monkeypatch.setattr(
        adapter,
        "load_formated_examples",
        lambda *args, **kwargs: fake,
    )

    train = load_train_examples(
        prompt_file,
        InputSpec.PGS,
        n=5,
        seed=17,
    )

    test = load_test_examples(
        prompt_file,
        InputSpec.PGS,
        n=5,
        seed=17,
    )

    assert len(test) == 5

    train_ids = {x["id"] for x in train}
    test_ids = {x["id"] for x in test}

    assert train_ids.isdisjoint(test_ids)
    assert train_ids | test_ids == {x["id"] for x in fake}


@pytest.mark.parametrize("case", ["missing", "directory", "invalid-encoding"])
def test_prompt_read_errors_stop_before_loading_examples(tmp_path, monkeypatch, case):
    from unittest.mock import Mock
    import cpsa_assistant.model_io.adapter as adapter

    prompt = tmp_path / "prompt.txt"
    expected_error = FileNotFoundError
    if case == "directory":
        prompt.mkdir()
        expected_error = IsADirectoryError
    elif case == "invalid-encoding":
        prompt.write_bytes(b"\xff")
        expected_error = UnicodeDecodeError
    load = Mock()
    monkeypatch.setattr(adapter, "extract_examples_from_db", load)

    with pytest.raises(expected_error):
        load_formated_examples(prompt, InputSpec.PGS, tmp_path / "unopened.db")

    load.assert_not_called()


def test_prompt_permission_error_reaches_caller(prompt_file, tmp_path, monkeypatch):
    from unittest.mock import Mock, patch
    import cpsa_assistant.model_io.adapter as adapter

    failure = PermissionError(13, "Permission denied", str(prompt_file))
    load = Mock()
    monkeypatch.setattr(adapter, "extract_examples_from_db", load)
    with patch("pathlib.Path.read_text", side_effect=failure):
        with pytest.raises(PermissionError) as error:
            load_formated_examples(prompt_file, InputSpec.PGS, tmp_path / "unopened.db")

    assert error.value is failure
    load.assert_not_called()
