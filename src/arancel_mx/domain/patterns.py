"""Shared regular expressions for reading DOF text.

Each pattern is measured on real DOF notes by ``scripts/regex_benchmark.py``
against the cases in ``tests/fixtures/regex_cases.json``. A pattern that cannot
decide a case leaves it unmatched, so the caller sends it to human review.
"""
from __future__ import annotations

import re

# A fraction written as 0000.00.00, optionally followed by its NICO (.00).
# It must stand alone: not glued to letters, digits, "_" or a leading dot, so
# pieces of longer codes (``080.889.2533.01.00``) and file names
# (``..._2020.03.17.pdf``) are not read as fractions. A trailing dot that ends
# a sentence is allowed. Pieces split across lines are not joined: in the DOF
# tables a line break separates cells (``8415.83.`` then heading ``84.16``).
FRACTION = re.compile(r"(?<![\w.])(\d{4})\.(\d{2})\.(\d{2})(?:\.(\d{2}))?(?!\w|\.\d)")

# Deliberately broad: also counts compact (01012101) and partly separated
# (0101.21 01) codes. Used only to check that a table parser saw every code;
# any extra match makes the coverage check fail, and the decree goes to review.
FRACTION_COVERAGE = re.compile(r"(?<!\d)\d{4}[.\s]?\d{2}[.\s]?\d{2}(?!\d)")

# A full date in text that was lowercased and stripped of accents. The day may
# be written 1, 1o, 1o., 1.° or "primero" (after NFKD "1º" becomes "1o" and "1°"
# loses the sign). Years in words or relative dates stay unmatched.
DATE = r"(\d{1,2}|primero)\.?(?:o\.?)? de ([a-z]+) de(?:l)? (\d{4})"


def fraction_codes(text: str) -> list[str]:
    """Return each fraction mentioned in ``text`` as eight digits, in order."""
    return ["".join(match.groups()[:3]) for match in FRACTION.finditer(text)]


def nico_codes(text: str) -> list[str]:
    """Return each NICO mentioned as ``0000.00.00.00``, as ten digits."""
    return ["".join(match.groups()) for match in FRACTION.finditer(text) if match.group(4)]
