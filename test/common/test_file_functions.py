# © 2026 The MITRE Corporation. All Rights Reserved.

from unittest.mock import mock_open, patch

import pytest

from cpsa_assistant.common.file_functions import (
    append_to_file,
    write_to_file,
    write_protocol_and_defgoal_to_file,
    write_protocol_with_suggestion_and_defgoal_to_file,
)


@pytest.mark.parametrize("writer", [write_to_file, append_to_file])
def test_missing_parent_error_reaches_caller(writer, tmp_path):
    path = tmp_path / "missing" / "protocol.scm"

    with pytest.raises(FileNotFoundError):
        writer(path, "protocol")

    assert not path.exists()


@pytest.mark.parametrize("writer", [write_to_file, append_to_file])
def test_permission_error_reaches_caller(writer, tmp_path):
    with patch("cpsa_assistant.common.file_functions.open", create=True,
               side_effect=PermissionError("access denied")):
        with pytest.raises(PermissionError, match="access denied"):
            writer(tmp_path / "protocol.scm", "protocol")


@pytest.mark.parametrize("writer", [write_to_file, append_to_file])
def test_error_during_write_reaches_caller(writer, tmp_path):
    opened = mock_open()
    opened.return_value.write.side_effect = OSError("disk full")
    with patch("cpsa_assistant.common.file_functions.open", opened, create=True):
        with pytest.raises(OSError, match="disk full"):
            writer(tmp_path / "protocol.scm", "protocol")


def test_successful_write_overwrites_and_append_keeps_newline(tmp_path):
    path = tmp_path / "protocol.scm"
    path.write_text("old content")

    write_to_file(path, "protocol")
    assert path.read_text() == "protocol"

    append_to_file(path, "goal")
    assert path.read_text() == "protocolgoal\n"


def test_protocol_writer_appends_goal_to_selected_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "protocol.scm"

    write_protocol_with_suggestion_and_defgoal_to_file(
        ["defprotocol", "demo", "basic"], ["defgoal", "demo", ["false"]], str(path),
    )

    assert path.read_text() == "(defprotocol demo basic)\n\n\n(defgoal demo (false))\n"
    assert list(tmp_path.iterdir()) == [path]


def test_text_protocol_writer_keeps_protocol_and_goal(tmp_path):
    path = tmp_path / "protocol.scm"

    write_protocol_and_defgoal_to_file(
        "(defprotocol demo basic)", "(defgoal demo (false))", path,
    )

    assert path.read_text() == "(defprotocol demo basic)\n\n\n(defgoal demo (false))\n"
