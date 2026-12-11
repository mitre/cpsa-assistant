# © 2026 The MITRE Corporation. All Rights Reserved.

from pathlib import Path
import subprocess
from unittest.mock import Mock

import pytest

import cpsa_assistant.common.run_cpsa as commands
import cpsa_assistant.run_and_parse_analysis.parse_analysis as parsing


GOAL = '(defgoal demo (forall ((z strd)) (implies (and (p "init" z 1)) (false))))'
SKELETON = '(defskeleton demo (vars (n text)) (deflistener n) (unrealized (0 0)))'


def write_outputs(input_file):
    path = Path(input_file)
    path.with_suffix(".txt").write_text("full analysis")
    path.with_name(f"{path.stem}_shapes.txt").write_text(SKELETON)
    path.with_suffix(".xhtml").write_text("graph")


@pytest.mark.parametrize("text_only", [False, True])
def test_analysis_cleans_all_temporary_files_after_success(monkeypatch, text_only):
    inputs = []

    def run(input_file, *args, **kwargs):
        inputs.append(Path(input_file))
        write_outputs(input_file)
        if not text_only:
            assert kwargs == {"generate_graph": False}

    monkeypatch.setattr(parsing, "run_cpsa_all", run)
    monkeypatch.setattr(parsing, "run_cpsa", run)
    if text_only:
        result = parsing.run_analysis_get_txt("protocol", GOAL)
        assert result == "full analysis"
    else:
        result = parsing.run_and_parse_analysis("protocol", GOAL)
        assert result.cpsa_analysis == "full analysis"

    assert len(inputs) == 1
    assert not inputs[0].parent.exists()


@pytest.mark.parametrize("text_only", [False, True])
def test_execution_failure_cleans_partial_outputs(monkeypatch, text_only):
    inputs = []

    def fail(input_file, *args, **kwargs):
        inputs.append(Path(input_file))
        write_outputs(input_file)
        raise commands.CPSAError("invalid repair")

    monkeypatch.setattr(parsing, "run_cpsa_all", fail)
    monkeypatch.setattr(parsing, "run_cpsa", fail)
    if text_only:
        with pytest.raises(commands.CPSAError, match="invalid repair"):
            parsing.run_analysis_get_txt("protocol", GOAL)
    else:
        result = parsing.run_and_parse_analysis("protocol", GOAL)
        assert result.shapes == []
        assert result.cpsa_analysis == ""

    assert not inputs[0].parent.exists()


def test_parsing_failure_cleans_temporary_files(monkeypatch):
    inputs = []

    def run(input_file, **kwargs):
        inputs.append(Path(input_file))
        write_outputs(input_file)
        inputs[0].with_name("protocol_shapes.txt").write_text("")

    monkeypatch.setattr(parsing, "run_cpsa_all", run)
    with pytest.raises(ValueError, match="complete defskeleton block"):
        parsing.run_and_parse_analysis("protocol", GOAL)

    assert not inputs[0].parent.exists()


@pytest.mark.parametrize("text_only", [False, True])
def test_missing_output_cleans_temporary_files(monkeypatch, text_only):
    inputs = []

    def run(input_file, *args, **kwargs):
        inputs.append(Path(input_file))

    monkeypatch.setattr(parsing, "run_cpsa_all", run)
    monkeypatch.setattr(parsing, "run_cpsa", run)
    if text_only:
        with pytest.raises(commands.CPSAError, match="expected analysis text"):
            parsing.run_analysis_get_txt("protocol", GOAL)
    else:
        assert parsing.run_and_parse_analysis("protocol", GOAL).shapes == []

    assert not inputs[0].parent.exists()


@pytest.mark.parametrize("command", ["cpsa4", "cpsa4shapes", "cpsa4graph"])
def test_commands_preserve_paths_with_spaces(monkeypatch, tmp_path, command):
    directory = tmp_path / "parent.scm.txt with spaces"
    directory.mkdir()
    source = directory / "input protocol.scm"
    source.write_text("protocol")
    text = source.with_suffix(".txt")
    run = Mock()
    monkeypatch.setattr(commands.subprocess, "run", run)

    if command == "cpsa4":
        commands.run_cpsa(source, text)
        output, input_path = text, source
    elif command == "cpsa4shapes":
        commands.run_cpsa_shapes(text)
        output, input_path = directory / "input protocol_shapes.txt", text
    else:
        commands.run_cpsa_graph(source, text)
        output, input_path = source.with_suffix(".xhtml"), text

    run.assert_called_once_with(
        [command, "-o", str(output), str(input_path)],
        check=True, text=True, capture_output=True,
    )


@pytest.mark.parametrize("failure", [
    subprocess.CalledProcessError(1, "cpsa4shapes", stderr="invalid CPSA output"),
    FileNotFoundError("executable missing"),
])
def test_shape_command_reports_failure(monkeypatch, failure):
    monkeypatch.setattr(commands.subprocess, "run", Mock(side_effect=failure))

    with pytest.raises(commands.CPSAError, match="invalid CPSA output|executable missing"):
        commands.run_cpsa_shapes("analysis.txt")


def test_graph_failure_preserves_analysis_and_shapes(monkeypatch, tmp_path, caplog):
    source = tmp_path / "protocol.scm"
    source.write_text("protocol")
    events = []

    def run(command, **kwargs):
        events.append(command[0])
        if command[0] == "cpsa4graph":
            raise FileNotFoundError("graph executable missing")
        Path(command[2]).write_text("output")

    monkeypatch.setattr(commands.subprocess, "run", run)
    commands.run_cpsa_all(source)

    assert events == ["cpsa4", "cpsa4shapes", "cpsa4graph"]
    assert source.with_suffix(".txt").read_text() == "output"
    assert source.with_name("protocol_shapes.txt").read_text() == "output"
    assert "graph executable missing" in caplog.text


def test_graph_generation_can_be_disabled(monkeypatch):
    monkeypatch.setattr(commands, "run_cpsa", Mock())
    monkeypatch.setattr(commands, "run_cpsa_shapes", Mock())
    graph = Mock()
    monkeypatch.setattr(commands, "run_cpsa_graph", graph)

    commands.run_cpsa_all("protocol.scm", generate_graph=False)

    graph.assert_not_called()


def test_text_analysis_does_not_require_shapes_or_graph(monkeypatch):
    def run(input_file, output_file):
        Path(output_file).write_text("analysis text")

    monkeypatch.setattr(parsing, "run_cpsa", run)
    run_all = Mock(side_effect=AssertionError("Only cpsa4 should run"))
    monkeypatch.setattr(parsing, "run_cpsa_all", run_all)

    assert parsing.run_analysis_get_txt("protocol", GOAL) == "analysis text"
    run_all.assert_not_called()


@pytest.mark.parametrize("text_only", [False, True])
def test_input_write_failure_stops_cpsa_and_cleans_up(monkeypatch, text_only):
    inputs = []

    def fail_write(protocol, goal, input_file):
        inputs.append(Path(input_file))
        raise PermissionError("cannot write protocol")

    monkeypatch.setattr(parsing, "write_protocol_and_defgoal_to_file", fail_write)
    run_all = Mock()
    run_text = Mock()
    monkeypatch.setattr(parsing, "run_cpsa_all", run_all)
    monkeypatch.setattr(parsing, "run_cpsa", run_text)
    analyze = parsing.run_analysis_get_txt if text_only else parsing.run_and_parse_analysis

    with pytest.raises(PermissionError, match="cannot write protocol"):
        analyze("protocol", GOAL)

    run_all.assert_not_called()
    run_text.assert_not_called()
    assert not inputs[0].parent.exists()
