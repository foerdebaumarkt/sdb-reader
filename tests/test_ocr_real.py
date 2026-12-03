"""Text recognition itself, not a stand-in (SDB-224).

Most tests of a scanned sheet replace what it reads. These run it, so that a
change in how it is called, or in what the reader makes of its output, shows
up before a user's scan does.
"""

from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest

from sdb_reader import (
    DocumentKind,
    ExtractionError,
    Message,
    extract_pdf_text,
    extraction as extraction_module,
    extraction_from_dict,
    extraction_to_dict,
    read_sheet,
    reading_to_dict,
)

# What tesserocr brings. Another version reads the same scan otherwise: before
# this changes, measure what it changes (SDB-224).
TESSERACT = "5.5.4"

SHEET = """Sicherheitsdatenblatt
gemäß Verordnung (EG) Nr. 1907/2006
ABSCHNITT 1: Bezeichnung des Stoffs bzw. des Gemischs und des Unternehmens
Handelsname: Musterreiniger
ABSCHNITT 2: Mögliche Gefahren
Signalwort: Achtung
H315 Verursacht Hautreizungen.
"""


def _scan(path: Path) -> Path:
    """A PDF whose only page is a picture of the sheet: no text layer."""
    with pymupdf.open() as written:
        written.new_page().insert_text((72, 90), SHEET, fontsize=13)
        picture = written[0].get_pixmap(dpi=200)
    with pymupdf.open() as scanned:
        page = scanned.new_page()
        page.insert_image(page.rect, pixmap=picture)
        scanned.save(path)
    return path


@pytest.mark.spec("SDB-46", "SDB-224")
def test_a_scanned_sheet_is_read_by_text_recognition(tmp_path: Path) -> None:
    path = _scan(tmp_path / "scan.pdf")
    with pymupdf.open(path) as document:
        assert document[0].get_text().strip() == ""

    extraction = extract_pdf_text(path)

    assert extraction.extractor == "pymupdf+ocr"
    # Tesseract's version goes with the text it read, and into what is stored
    # and printed.
    version = extraction.metadata["tesseract"]
    assert version == TESSERACT
    assert extraction_to_dict(extraction)["tesseract"] == version
    assert (
        extraction_from_dict(extraction_to_dict(extraction)).metadata["tesseract"]
        == version
    )
    assert "Sicherheitsdatenblatt" in extraction.text
    assert "H315" in extraction.text

    # A label of H315 alone lacks GHS07, so it is read as printed (SDB-217).
    reading = read_sheet(path, accept_incomplete_label=True)
    assert reading_to_dict(reading)["extraction"]["tesseract"] == version

    assert reading.verification.kind is DocumentKind.SAFETY_DATA_SHEET
    assert reading.parser_result is not None
    assert reading.parser_result.sheet.hazard_statements.hazard_codes == ["H315"]


@pytest.mark.spec("SDB-224")
def test_no_tesseract_on_the_machine_is_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neither a program in the path nor its language data."""
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("TESSDATA_PREFIX", str(tmp_path))

    assert "H315" in extract_pdf_text(_scan(tmp_path / "scan.pdf")).text


def _failure(path: Path) -> Message:
    with pytest.raises(ExtractionError) as failure:
        extract_pdf_text(_scan(path / "scan.pdf"))
    return failure.value.message


@pytest.mark.spec("SDB-224")
@pytest.mark.parametrize(
    ("script", "detail"),
    [
        ("import os; os._exit(9)", "exit code 9"),
        (
            "raise RuntimeError('Failed to init API')",
            "RuntimeError: Failed to init API",
        ),
    ],
)
def test_a_crash_in_text_recognition_is_a_reason_the_file_cannot_be_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, script: str, detail: str
) -> None:
    worker = tmp_path / "worker.py"
    worker.write_text(script)
    monkeypatch.setattr(extraction_module, "_OCR_WORKER", worker)

    assert _failure(tmp_path) == Message("ocr-failed", {"detail": detail})


@pytest.mark.spec("SDB-224")
def test_a_page_that_takes_too_long_is_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    worker = tmp_path / "worker.py"
    worker.write_text("import time; time.sleep(60)")
    monkeypatch.setattr(extraction_module, "_OCR_WORKER", worker)
    monkeypatch.setattr(extraction_module, "OCR_PAGE_TIMEOUT_SECONDS", 0.5)

    assert _failure(tmp_path) == Message("ocr-timeout")
