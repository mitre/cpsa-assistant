# © 2026 The MITRE Corporation. All Rights Reserved.

"""Identify interleaving source categories from a merged CPSA protocol name."""

import re


INTERLEAVING_CATEGORIES = (
    "ns", "paywave", "blanchet", "xh", "hd",
    "signal", "pkinit", "skinit_var", "ns_hash",
)


def get_augmented_from(defprotocol: str) -> str | None:
    """Return a bucket key such as '[ns, blanchet]' for two allowed categories.

    Match the complete merged name against category pairs so underscores within
    category names are preserved. Unrecognized names return None.
    """
    match = re.search(r"\(defprotocol\s+([^\s()]+)", defprotocol)
    if not match:
        return None
    name = match.group(1)
    for left in INTERLEAVING_CATEGORIES:
        for right in INTERLEAVING_CATEGORIES:
            if left != right and name == f"{left}_{right}":
                return f"[{left}, {right}]"
    return None
