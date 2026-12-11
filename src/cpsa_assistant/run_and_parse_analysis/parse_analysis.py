# © 2026 The MITRE Corporation. All Rights Reserved.

"""Run CPSA and load its full or condensed analysis using temporary files."""

import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from cpsa_assistant.common.file_functions import load_from_file, write_protocol_and_defgoal_to_file
from cpsa_assistant.common.run_cpsa import CPSAError, run_cpsa_all, run_cpsa
from ..common.state import GoalState
from .extract_from_analysis import extract_info_from_analysis
from .condense_shapes import condense_shapes

logger = logging.getLogger(__name__)


def run_and_parse_analysis(defprotocol: str, defgoal: str) -> GoalState:
    """Return full and condensed analysis; failed execution returns an empty state.

    Invalid shape output raises a parsing error. Temporary files are removed on
    success, failed execution, and parsing errors.
    """
    with TemporaryDirectory(prefix="cpsa_") as directory:
        temp_path = Path(directory) / "protocol.scm"
        temp_file = str(temp_path)
        write_protocol_and_defgoal_to_file(defprotocol, defgoal, temp_file)

        try:
            run_cpsa_all(temp_file, generate_graph=False)
        except Exception as error:
            logger.warning("Could not run CPSA analysis: %s", error)
            return GoalState(defgoal=defgoal)

        shape_file = temp_path.with_name("protocol_shapes.txt")
        text_file = temp_path.with_suffix(".txt")
        if not shape_file.is_file() or not text_file.is_file():
            logger.warning("CPSA did not produce the expected text and shape files.")
            return GoalState(defgoal=defgoal)

        shape_info = load_from_file(shape_file)
        gs = GoalState(defgoal=defgoal, cpsa_analysis=load_from_file(text_file))
        extract_info_from_analysis(gs)
        condense_shapes(gs, shape_info)
        return gs


def run_analysis_get_txt(defprotocol: str, defgoal: str) -> str:
    """Return CPSA analysis text, raising on execution failure or missing output.

    Only cpsa4 is needed; temporary files are removed before returning or raising.
    """
    with TemporaryDirectory(prefix="cpsa_") as directory:
        temp_path = Path(directory) / "protocol.scm"
        text_path = temp_path.with_suffix(".txt")
        write_protocol_and_defgoal_to_file(defprotocol, defgoal, str(temp_path))
        run_cpsa(str(temp_path), str(text_path))

        if not text_path.is_file():
            raise CPSAError("CPSA did not produce the expected analysis text file.")
        return load_from_file(text_path)
