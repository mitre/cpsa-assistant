# © 2026 The MITRE Corporation. All Rights Reserved.

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("cpsa-assistant")
except PackageNotFoundError:
    __version__ = "0.1.0"

from .common import load_from_file, write_to_file, load_from_json, write_to_json
from .score import generate_cpsa_with_suggestion_and_score
from .augment_data.augmentations import auto_augment_and_compare, list_all_txt_files

__all__ = [
    "__version__",
    "generate_cpsa_with_suggestion_and_score",
    "load_from_file",
    "write_to_file",
    "load_from_json",
    "write_to_json",
    "auto_augment_and_compare",
    "list_all_txt_files",
]
