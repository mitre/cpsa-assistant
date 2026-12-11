# © 2026 The MITRE Corporation. All Rights Reserved.

from typing import Dict, Any
from cpsa_assistant.rewards.missing_variables.state import ModSignals, MissingVariableSignals
from cpsa_assistant.rewards.missing_variables.syntax import json_parse_signal, mv_syntax  # adjust import path


def test_json_parse_signal_valid_list_of_dicts():
    response = '[{"role": "init", "message_locn": 1, "modified_message": "hello"}, {"role": "resp", "message_locn": 2}]'
    signals = MissingVariableSignals()

    parsed = json_parse_signal(response, signals)

    # Parsed should be a list of dicts
    assert parsed is not None
    assert isinstance(parsed, list)
    assert all(isinstance(item, dict) for item in parsed)

    # Signals should be updated
    assert signals.json_parse is True
    assert signals.json_is_list is True
    assert signals.json_is_list_of_dicts is True


def test_json_parse_signal_single_modification():
    signals = MissingVariableSignals()
    parsed = json_parse_signal('[{"role": "init", "message_locn": 0}]', signals)

    assert parsed == [{"role": "init", "message_locn": 0}]
    assert signals.json_is_list_of_dicts is True


def test_json_parse_signal_empty_list():
    signals = MissingVariableSignals()

    assert json_parse_signal('[]', signals) is None
    assert signals.json_is_list_of_dicts is False


def test_json_parse_signal_invalid_json():
    response = '{"role": "init", "message_locn": 1'  # malformed JSON
    signals = MissingVariableSignals()

    parsed = json_parse_signal(response, signals)

    assert parsed is None
    assert signals.json_parse is False
    assert signals.json_is_list is False
    assert signals.json_is_list_of_dicts is False


def test_json_parse_signal_not_list_of_dicts():
    response = '{"role": "init", "message_locn": 1}'  # JSON is a dict, not list
    signals = MissingVariableSignals()

    parsed = json_parse_signal(response, signals)

    assert parsed is None
    assert signals.json_parse is True  # JSON parses
    assert signals.json_is_list is False  # Not a list
    assert signals.json_is_list_of_dicts is False


def test_mv_syntax_valid_fields():
    mod_dict: Dict[str, Any] = {
        "role": "init",
        "message_locn": 1,
        "modified_message": "hello"
    }
    ms = ModSignals()

    ms = mv_syntax(mod_dict, ms)

    assert ms.role_syntax is True
    assert ms.message_locn_syntax is True
    assert ms.modified_message_syntax is True


def test_mv_syntax_invalid_fields():
    mod_dict: Dict[str, Any] = {
        "role": 123,  # should be string
        "message_locn": "first",  # should be int
        "modified_message": 456  # should be str
    }
    ms = ModSignals()

    ms = mv_syntax(mod_dict, ms)

    assert ms.role_syntax is False
    assert ms.message_locn_syntax is False
    assert ms.modified_message_syntax is False


def test_mv_syntax_partial_fields():
    mod_dict: Dict[str, Any] = {
        "role": "resp",
        "message_locn": 5,
        # modified_message missing, defaults to None, which is not a string
    }
    ms = ModSignals()

    ms = mv_syntax(mod_dict, ms)

    assert ms.role_syntax is True
    assert ms.message_locn_syntax is True
    assert ms.modified_message_syntax is False

def test_mv_syntax_all_valid():
    mod_dict = {
        "role": "init",
        "message_locn": 1,
        "modified_message": "hello"
    }
    ms = ModSignals()
    ms = mv_syntax(mod_dict, ms)

    assert ms.role_syntax is True
    assert ms.message_locn_syntax is True
    assert ms.modified_message_syntax is True


def test_mv_syntax_all_invalid():
    mod_dict = {
        "role": 123,                # invalid, should be str
        "message_locn": "first",    # invalid, should be int
        "modified_message": 456     # invalid, should be str
    }
    ms = ModSignals()
    ms = mv_syntax(mod_dict, ms)

    assert ms.role_syntax is False
    assert ms.message_locn_syntax is False
    assert ms.modified_message_syntax is False


def test_mv_syntax_partial_missing():
    mod_dict = {
        "role": "resp",
        "message_locn": 5
        # modified_message missing
    }
    ms = ModSignals()
    ms = mv_syntax(mod_dict, ms)

    assert ms.role_syntax is True
    assert ms.message_locn_syntax is True
    # Since modified_message is missing, `isinstance(None, str)` is False
    assert ms.modified_message_syntax is False


def test_mv_syntax_empty_dict():
    mod_dict = {}
    ms = ModSignals()
    ms = mv_syntax(mod_dict, ms)

    assert ms.role_syntax is False
    assert ms.message_locn_syntax is False
    assert ms.modified_message_syntax is False
