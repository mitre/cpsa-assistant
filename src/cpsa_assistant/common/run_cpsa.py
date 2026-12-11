# © 2026 The MITRE Corporation. All Rights Reserved.

"""Run CPSA commands and generate analysis, shape, and graph files."""

import logging


import subprocess
from pathlib import Path


logger = logging.getLogger(__name__)


class CPSAError(Exception):
    """A CPSA executable failed or could not be started."""


def _run_command(command):
    """Run an argument list without a shell and preserve failure diagnostics."""
    try:
        subprocess.run(command, check=True, text=True, capture_output=True)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or error.stdout or str(error)).strip()
        raise CPSAError(f"{command[0]} failed: {detail}") from error
    except OSError as error:
        raise CPSAError(f"Could not start {command[0]}: {error}") from error


def run_cpsa(input_file, output_file):
    """Run cpsa4 when the output file does not already exist."""
    input_path = Path(input_file)
    if not input_path.is_file():
        raise CPSAError(f"CPSA input file does not exist: {input_path}")
    if not Path(output_file).exists():
        _run_command(["cpsa4", "-o", str(output_file), str(input_path)])


def run_cpsa_all(output_filepath, *, generate_graph=True):
    """Run analysis and shape extraction, optionally attempting graph generation.

    Graph failures are reported without discarding analysis and shapes.
    """
    input_path = Path(output_filepath)
    text_path = input_path.with_suffix(".txt")
    run_cpsa(str(input_path), str(text_path))
    run_cpsa_shapes(str(text_path))
    if generate_graph:
        try:
            run_cpsa_graph(str(input_path), str(text_path))
        except CPSAError as error:
            logger.warning("CPSA graph generation failed: %s", error)


def run_cpsa_shapes(txt_output_filepath):
    """Extract shapes, raising CPSAError when cpsa4shapes fails."""
    text_path = Path(txt_output_filepath)
    shapes_path = text_path.with_name(f"{text_path.stem}_shapes.txt")
    _run_command(["cpsa4shapes", "-o", str(shapes_path), str(text_path)])


def run_cpsa_graph(output_filepath, txt_output_filepath):
    """Generate an XHTML graph, raising CPSAError when cpsa4graph fails."""
    graph_path = Path(output_filepath).with_suffix(".xhtml")
    _run_command(["cpsa4graph", "-o", str(graph_path), str(txt_output_filepath)])


#in order to run cpsa, a defskeleton may be necessary to add - this adds a basic one based on protocol name and role
