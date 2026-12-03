"""Whether a stored text still holds, with the text recognition's version (BIB-27)."""

from __future__ import annotations

from typing import Any

import pytest

from sdb_reader import ExtractionError, extraction_holds, extraction_stage
from sdb_reader.messages import Message

# The autouse fixture in conftest.py stands in for tesseract 5.5.4.


def _stored(**changed: Any) -> dict[str, Any]:
    text: dict[str, Any] = {
        "stage": extraction_stage(),
        "text": "Sicherheitsdatenblatt",
        "extractor": "pymupdf",
        "pages_sampled": 1,
        "warnings": [],
    }
    return text | changed


@pytest.mark.spec("BIB-27")
class TestATextOfTheTextLayer:
    def test_holds_at_todays_stage(self) -> None:
        assert extraction_holds(_stored())

    def test_does_not_hold_at_another_stage(self) -> None:
        assert not extraction_holds(_stored(stage="1+pymupdf-1.26.0"))

    def test_does_not_hold_without_a_stage(self) -> None:
        stored = _stored()
        del stored["stage"]

        assert not extraction_holds(stored)

    def test_does_not_ask_tesseract(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A caller that only reads stored texts needs no text recognition."""
        from sdb_reader import extraction

        def missing() -> str:
            raise ExtractionError(Message("ocr-unavailable"))

        monkeypatch.setattr(extraction, "_tesseract_version", missing)

        assert extraction_holds(_stored())


@pytest.mark.spec("BIB-27")
class TestATextOfTheTextRecognition:
    def test_holds_with_the_version_that_read_it(self) -> None:
        assert extraction_holds(_stored(extractor="pymupdf+ocr", tesseract="5.5.4"))

    def test_does_not_hold_with_another_version(self) -> None:
        """5.5.0 read "H318" as "H313", 5.5.5 as "H3138"."""
        assert not extraction_holds(_stored(extractor="pymupdf+ocr", tesseract="5.5.0"))

    def test_does_not_hold_without_its_version(self) -> None:
        assert not extraction_holds(_stored(extractor="pymupdf+ocr"))

    def test_does_not_hold_at_another_stage_whatever_the_version(self) -> None:
        assert not extraction_holds(
            _stored(
                extractor="pymupdf+ocr", tesseract="5.5.4", stage="1+pymupdf-1.26.0"
            )
        )

    def test_fails_where_tesseract_cannot_read(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """As reading the file again would."""
        from sdb_reader import extraction

        def missing() -> str:
            raise ExtractionError(Message("ocr-unavailable"))

        monkeypatch.setattr(extraction, "_tesseract_version", missing)

        with pytest.raises(ExtractionError) as failed:
            extraction_holds(_stored(extractor="pymupdf+ocr", tesseract="5.5.4"))

        assert failed.value.message == Message("ocr-unavailable")


@pytest.mark.spec("BIB-27")
def test_a_text_stored_and_read_back_keeps_what_decides() -> None:
    from sdb_reader import extraction_from_dict, extraction_to_dict

    stored = extraction_to_dict(
        extraction_from_dict(_stored(extractor="pymupdf+ocr", tesseract="5.5.4"))
    )

    assert stored["tesseract"] == "5.5.4"
    assert extraction_holds(stored)
