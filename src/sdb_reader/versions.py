"""The versions of the library's three stages (BIB-4).

A caller that keeps texts or readings compares these with what it stored:
a text read at another ``extraction_stage()`` is read from the PDF again, so
are the pictograms found at another ``label_images_stage()``, and a reading
made at another ``PARSER_VERSION`` is made again from the text and the
pictograms.

Whoever changes a stage's code decides here; tests/test_stage_versions.py
asks (BIB-5).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pymupdf

from . import extraction

# Raise when the same PDF can give another text: extraction.py, layout.py,
# line_breaks.py.
EXTRACTION_VERSION = 2

# Raise when the same PDF can give other pictograms from the drawing of its
# label: label_images.py, label_blocks.py and pictogram_references.json
# (SDB-179, SDB-188).
LABEL_IMAGES_VERSION = 2

# Raise when the same text can give another reading: the verdict, the parser,
# the statements and their tables, the findings, the message codes, the JSON
# form, and the heading of a small package's label (label_blocks.py). The
# sentences of the catalogs are no part of a reading.
PARSER_VERSION = 28


def extraction_stage() -> str:
    """The reading stage a text comes from: its version and the PDF library's.

    The text of a PDF depends on both, so a stored text holds for one value of
    this and no other.
    """
    return f"{EXTRACTION_VERSION}+pymupdf-{pymupdf.__version__}"


def extraction_holds(stored: Mapping[str, Any]) -> bool:
    """Whether a text ``extraction_to_dict`` stored still holds (BIB-27).

    It holds when it comes from today's ``extraction_stage()`` and, for a text
    the text recognition read, when the ``tesseract`` installed is the version
    that read it: another version reads the same picture otherwise. A text
    the text recognition read that does not name its version no longer holds.
    A text read from the text layer does not depend on ``tesseract``.

    Asks the installed ``tesseract`` for its version only for a text it read,
    and raises ``ExtractionError`` where that program cannot read, as reading
    the file again would (SDB-116).

    >>> extraction_holds(
    ...     {"stage": extraction_stage(), "extractor": "pymupdf", "text": "",
    ...      "pages_sampled": 1, "warnings": []}
    ... )
    True
    """
    if stored.get("stage") != extraction_stage():
        return False
    if stored.get("extractor") != "pymupdf+ocr":
        return True
    read_with = stored.get("tesseract")
    return bool(read_with) and read_with == extraction._tesseract_version()


def label_images_stage() -> str:
    """The stage the pictograms found in a label's drawing come from: its
    version and the PDF library's, which draws the page (SDB-179)."""
    return f"{LABEL_IMAGES_VERSION}+pymupdf-{pymupdf.__version__}"
