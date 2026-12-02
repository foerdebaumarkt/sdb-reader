"""Sentences from section 16 for codes the label names without one (SDB-222),
and rows of codes that have their sentences elsewhere (SDB-52).

Every text here is invented.
"""

from __future__ import annotations

import re

import pytest

from sdb_reader import (
    normalize_statements,
    sheet_from_dict,
    sheet_to_dict,
    with_section_16,
)
from sdb_reader.extraction import ExtractionResult
from sdb_reader.parser import ParsedSheet, SDSParser
from sdb_reader.statements import codes_without_wording


def _extraction(label: str, section_16: str, classification: str) -> ExtractionResult:
    text = (
        "Sicherheitsdatenblatt\n"
        "ABSCHNITT 1: Bezeichnung des Stoffs bzw. des Gemischs und des Unternehmens\n"
        "1.1 Produktidentifikator\nHandelsname: Musterpaste\n"
        "1.3 Einzelheiten zum Lieferanten, der das Sicherheitsdatenblatt bereitstellt\n"
        "Musterwerk GmbH\nHafenstraße 4\n20457 Hamburg\nTelefon: +49 40 5550123\n"
        "1.4 Notrufnummer\nGiftnotruf Musterstadt: +49 30 5550100\n"
        "ABSCHNITT 2: Mögliche Gefahren\n"
        f"2.1 Einstufung des Stoffs oder Gemischs\n{classification}"
        f"{label}"
        "2.3 Sonstige Gefahren\nKeine bekannt.\n"
        "ABSCHNITT 3: Zusammensetzung/Angaben zu Bestandteilen\nGemisch.\n"
        "ABSCHNITT 16: Sonstige Angaben\n"
        f"{section_16}"
        "Legende:\nADR Europäisches Übereinkommen über die Beförderung\n"
    )
    return ExtractionResult(
        text=text,
        raw_text=text,
        extractor="unit-test",
        pages_sampled=1,
        warnings=[],
        metadata={},
    )


def _parsed(
    label: str,
    section_16: str,
    classification: str = "STOT RE 2, H373\n",
) -> ParsedSheet:
    return SDSParser(language="de").parse(
        _extraction(label, section_16, classification)
    )


CODES_ONLY = (
    "2.2 Kennzeichnungselemente\n"
    "Signalwort: Achtung\n"
    "Gefahrenhinweise: H373 (Blut), EUH210, EUH401\n"
    "Sicherheitshinweise: P102, P314, P405, P501\n"
    "* Wortlaut der H- und P-Sätze siehe Abschnitt 16.\n"
)
WORDED_IN_16 = (
    "Wortlaut der Sätze:\n"
    "H373: Kann die Organe schädigen bei längerer oder wiederholter Exposition.\n"
    "EUH210: Sicherheitsdatenblatt auf Anfrage erhältlich.\n"
    "P102: Darf nicht in die Hände von Kindern gelangen.\n"
    "P314: Bei Unwohlsein ärztlichen Rat einholen/ärztliche Hilfe hinzuziehen.\n"
    "P501: Inhalt/Behälter mit Restanhaftungen gemäß örtlicher Vorschriften der\n"
    "Entsorgung zuführen.\n"
)


@pytest.mark.spec("SDB-222")
def test_codes_without_a_sentence_get_the_one_section_16_prints() -> None:
    label = _parsed(CODES_ONLY, WORDED_IN_16).sheet.hazard_statements
    assert label.section_16_wordings == {
        "EUH210": "Sicherheitsdatenblatt auf Anfrage erhältlich.",
        # "(Blut)" fills the organ the wording leaves open; it is no sentence.
        "H373": "Kann die Organe schädigen bei längerer oder wiederholter Exposition.",
        "P102": "Darf nicht in die Hände von Kindern gelangen.",
        "P314": "Bei Unwohlsein ärztlichen Rat einholen/ärztliche Hilfe hinzuziehen.",
        "P501": (
            "Inhalt/Behälter mit Restanhaftungen gemäß örtlicher Vorschriften der "
            "Entsorgung zuführen."
        ),
    }
    # The statement texts stay as the label prints them.
    assert label.precautionary_text == "P102, P314, P405, P501"


@pytest.mark.spec("SDB-222")
def test_with_section_16_gives_each_code_its_line() -> None:
    label = _parsed(CODES_ONLY, WORDED_IN_16).sheet.hazard_statements
    assert with_section_16(label.precautionary_text, label.section_16_wordings) == (
        "P102: Darf nicht in die Hände von Kindern gelangen.\n"
        "P314: Bei Unwohlsein ärztlichen Rat einholen/ärztliche Hilfe hinzuziehen.\n"
        "P405\n"
        "P501: Inhalt/Behälter mit Restanhaftungen gemäß örtlicher Vorschriften "
        "der Entsorgung zuführen."
    )
    assert with_section_16(label.supplemental_text, label.section_16_wordings) == (
        "EUH210: Sicherheitsdatenblatt auf Anfrage erhältlich.\nEUH401"
    )


@pytest.mark.spec("SDB-222")
def test_a_code_with_its_sentence_on_the_label_is_not_looked_up() -> None:
    label = _parsed(
        "2.2 Kennzeichnungselemente\n"
        "Signalwort: Achtung\n"
        "Gefahrenhinweise:\n"
        "H373 Kann die Organe schädigen bei längerer oder wiederholter Exposition.\n"
        "Sicherheitshinweise:\n"
        "P102 Darf nicht in die Hände von Kindern gelangen.\n",
        WORDED_IN_16,
    ).sheet.hazard_statements
    assert label.section_16_wordings == {}
    assert with_section_16(label.precautionary_text, {"P102": "Anders."}) == (
        label.precautionary_text
    )


@pytest.mark.spec("SDB-222")
def test_a_combination_needs_the_same_combination_in_section_16() -> None:
    label = _parsed(
        "2.2 Kennzeichnungselemente\n"
        "Signalwort: Achtung\n"
        "Gefahrenhinweise: H373\n"
        "Sicherheitshinweise: P102, P305+P351+P338, P333+P313\n",
        "P102: Darf nicht in die Hände von Kindern gelangen.\n"
        "P305+P351+P338: BEI KONTAKT MIT DEN AUGEN: Einige Minuten lang behutsam\n"
        "mit Wasser spülen. Eventuell vorhandene Kontaktlinsen nach Möglichkeit\n"
        "entfernen. Weiter spülen.\n"
        "P333: Bei Hautreizung oder -ausschlag:\n",
    ).sheet.hazard_statements
    assert set(label.section_16_wordings) == {"P102", "P305+P351+P338"}


@pytest.mark.spec("SDB-222")
def test_what_a_table_leaves_under_a_code_is_no_sentence() -> None:
    label = _parsed(
        "2.2 Kennzeichnungselemente\n"
        "Signalwort: Achtung\n"
        "Gefahrenhinweise: H373\n"
        "Sicherheitshinweise: P102\n",
        "H373 Berechnungsverfahren.\n",
    ).sheet.hazard_statements
    assert "H373" not in label.section_16_wordings


@pytest.mark.spec("SDB-222")
def test_without_section_16_a_code_stays_alone() -> None:
    label = _parsed(CODES_ONLY, "").sheet.hazard_statements
    assert label.section_16_wordings == {}
    assert with_section_16("P102, P501", {}) == "P102, P501"


@pytest.mark.spec("SDB-222")
def test_codes_without_wording_counts_a_combination_as_a_sentence() -> None:
    assert codes_without_wording(
        "H302\nH332\nH302+H332: Gesundheitsschädlich bei Verschlucken oder Einatmen.\n"
        "H314-H335\nP102, P501:"
    ) == ["H314", "H335", "P102", "P501"]
    assert codes_without_wording(None) == []


@pytest.mark.spec("SDB-222")
def test_a_stored_reading_keeps_the_section_16_wordings() -> None:
    extraction = _extraction(CODES_ONLY, WORDED_IN_16, "STOT RE 2, H373\n")
    stored = sheet_to_dict(SDSParser(language="de").parse(extraction).sheet, extraction)
    wordings = stored["hazard_statements"]["section_16_wordings"]
    assert wordings["P102"] == "Darf nicht in die Hände von Kindern gelangen."
    assert sheet_from_dict(stored).hazard_statements.section_16_wordings == wordings
    del stored["hazard_statements"]["section_16_wordings"]
    assert sheet_from_dict(stored).hazard_statements.section_16_wordings == {}


@pytest.mark.spec("SDB-52")
def test_a_row_from_2_1_goes_where_a_combination_carries_its_code() -> None:
    label = _parsed(
        "2.2 Kennzeichnungselemente\n"
        "Signalwort: Gefahr\n"
        "Gefahrenhinweise:\n"
        "H314 - Verursacht schwere Verätzungen der Haut und schwere Augenschäden.\n"
        "H302+H332 - Gesundheitsschädlich bei Verschlucken oder Einatmen.\n",
        "",
        classification=(
            "Akute Toxizität (oral), Kategorie 4\nH302\n"
            "Verätzung/Reizung der Haut, Kategorie 1A\nH314\n"
            "Schwere Augenschädigung, Kategorie 1\nH318\n"
        ),
    ).sheet.hazard_statements
    assert label.hazard_text == (
        "H314 - Verursacht schwere Verätzungen der Haut und schwere Augenschäden.\n"
        "H302+H332 - Gesundheitsschädlich bei Verschlucken oder Einatmen."
    )
    assert label.section_16_wordings == {}


@pytest.mark.spec("SDB-222")
def test_h360_and_h361_take_the_sentence_of_their_own_effect() -> None:
    label = _parsed(
        "2.2 Kennzeichnungselemente\n"
        "Signalwort: Gefahr\n"
        "Gefahrenhinweise: H361d, H373.\n",
        "H361f Kann vermutlich die Fruchtbarkeit beeinträchtigen.\n"
        "H361d Kann vermutlich das Kind im Mutterleib schädigen.\n"
        "H373 Kann die Organe schädigen bei längerer oder wiederholter Exposition.\n",
        classification="Repr. 2, H361d\nSTOT RE 2, H373\n",
    ).sheet.hazard_statements
    assert label.section_16_wordings["H361d"] == (
        "Kann vermutlich das Kind im Mutterleib schädigen."
    )
    assert "H373" in label.section_16_wordings


@pytest.mark.spec("SDB-222")
@pytest.mark.parametrize(
    "row",
    [
        "P102, P314, P405, P501.",
        "P102 / P314 / P405 / P501",
        "P102, P314, P405 und P501",
        "H361d, H373",
        "H314-H335:",
    ],
)
def test_every_form_of_a_row_is_without_a_sentence(row: str) -> None:
    assert codes_without_wording(row) == [
        code for code in re.findall(r"[HP]\d{3}d?", row)
    ]


@pytest.mark.spec("SDB-222")
def test_text_behind_a_code_counts_as_its_sentence() -> None:
    assert codes_without_wording("H319 Augenreizung") == []
    assert codes_without_wording("H319 (Augen)") == []


@pytest.mark.spec("SDB-222")
def test_a_parenthesis_that_fills_a_hole_is_no_sentence() -> None:
    """ "H373 (Blut)" names the organ the regulation leaves open (#74)."""
    assert codes_without_wording("H373 (Blut)") == ["H373"]
    assert codes_without_wording("H360FD (oral)") == ["H360FD"]
    # With its sentence elsewhere in the text, it has one.
    assert codes_without_wording("H373 (Blut)\nH373: Kann die Organe schädigen.") == []
    label = _parsed(CODES_ONLY, WORDED_IN_16).sheet.hazard_statements
    assert label.hazard_text == "H373 (Blut)"
    assert with_section_16(label.hazard_text, label.section_16_wordings) == (
        "H373 (Blut): Kann die Organe schädigen bei längerer oder wiederholter "
        "Exposition."
    )


@pytest.mark.spec("SDB-222")
def test_a_code_with_its_sentence_elsewhere_leaves_the_row() -> None:
    assert with_section_16(
        "P102, P501\nP501: Inhalt/Behälter einer Entsorgung zuführen.",
        {"P102": "Darf nicht in die Hände von Kindern gelangen."},
    ) == (
        "P102: Darf nicht in die Hände von Kindern gelangen.\n"
        "P501: Inhalt/Behälter einer Entsorgung zuführen."
    )


@pytest.mark.spec("SDB-52")
def test_a_single_code_left_of_a_row_goes_where_it_has_its_sentence() -> None:
    label = _parsed(
        "2.2 Kennzeichnungselemente\n"
        "Signalwort: Gefahr\n"
        "Gefahrenhinweise:\n"
        "H314 - Verursacht schwere Verätzungen der Haut und schwere Augenschäden.\n",
        "",
        classification=(
            "Verätzung/Reizung der Haut, Kategorie 1A\nH314\n"
            "Schwere Augenschädigung, Kategorie 1\nH318\n"
        ),
    ).sheet.hazard_statements
    assert label.hazard_text == (
        "H314 - Verursacht schwere Verätzungen der Haut und schwere Augenschäden."
    )


@pytest.mark.spec("SDB-52")
def test_a_row_goes_where_its_code_has_text_behind_it() -> None:
    label = _parsed(
        "2.2 Kennzeichnungselemente\n"
        "Signalwort: Achtung\n"
        "Gefahrenhinweise:\n"
        "H373 (Blut)\n",
        "",
        classification="Spezifische Zielorgan-Toxizität, Kategorie 2\nH373\n",
    ).sheet.hazard_statements
    assert label.hazard_text == "H373 (Blut)"


@pytest.mark.spec("SDB-222")
def test_a_bare_code_at_the_end_of_a_statement_s_line_is_without_a_sentence() -> None:
    """ "H319" behind H315's sentence was glued to it and not looked up (#70)."""
    text = "H315: Verursacht Hautreizungen. H319"
    assert codes_without_wording(text) == ["H319"]
    assert with_section_16(text, {"H319": "Verursacht schwere Augenreizung."}) == (
        "H315: Verursacht Hautreizungen.\nH319: Verursacht schwere Augenreizung."
    )
    # Without a sentence for it, the line stays as it is.
    assert with_section_16(text, {"H335": "Kann die Atemwege reizen."}) == text


RUN_INTO_2_3 = (
    "2.2 Kennzeichnungselemente\n"
    "Signalwort: Achtung\n"
    "Gefahrenhinweise: H319 Verursacht schwere Augenreizung.\n"
    "Sicherheitshinweise: P102, P501: Andere Gefahren, die zu keiner Einstufung "
    "führen: keine bekannt\n"
)
WORDED_P_IN_16 = (
    "P102: Darf nicht in die Hände von Kindern gelangen.\n"
    "P501: Inhalt/Behälter der Entsorgung zuführen.\n"
)


@pytest.mark.spec("SDB-222", "SDB-30")
def test_text_behind_a_list_that_is_none_of_its_sentences_is_not_theirs() -> None:
    """The start of 2.3 run into the line of the P codes (#69)."""
    label = _parsed(
        RUN_INTO_2_3, WORDED_P_IN_16, "Eye Irrit. 2, H319\n"
    ).sheet.hazard_statements
    # The text stays as printed (SDB-169) ...
    assert label.precautionary_text == (
        "P102, P501: Andere Gefahren, die zu keiner Einstufung führen: keine bekannt"
    )
    # ... but the codes count as codes without a sentence.
    assert codes_without_wording(label.precautionary_text) == ["P102", "P501"]
    assert label.section_16_wordings == {
        "P102": "Darf nicht in die Hände von Kindern gelangen.",
        "P501": "Inhalt/Behälter der Entsorgung zuführen.",
    }
    assert with_section_16(label.precautionary_text, label.section_16_wordings) == (
        "P102: Darf nicht in die Hände von Kindern gelangen.\n"
        "P501: Inhalt/Behälter der Entsorgung zuführen."
    )


@pytest.mark.spec("SDB-222", "SDB-30")
def test_text_behind_a_list_that_holds_a_wording_is_its_sentence() -> None:
    """ "P280, P501: Schutzhandschuhe tragen. …" is the sheet's own statement."""
    text = "P280, P501: Schutzhandschuhe tragen. Inhalt/Behälter … zuführen."
    assert codes_without_wording(text) == []
    assert with_section_16(text, {"P280": "Anders.", "P501": "Anders."}) == text


@pytest.mark.spec("SDB-52")
def test_a_row_stays_beside_a_list_whose_text_is_none_of_its_sentences() -> None:
    """A row of codes from 2.1 goes only where each code has its sentence; the
    start of 2.3 behind a list is none."""
    label = _parsed(
        "2.2 Kennzeichnungselemente\n"
        "Signalwort: Achtung\n"
        "Gefahrenhinweise:\n"
        "H315\n"
        "H315, H319: Andere Gefahren, die zu keiner Einstufung führen: Keine.\n",
        "",
        "Skin Irrit. 2, H315\nEye Irrit. 2, H319\n",
    ).sheet.hazard_statements
    assert "H315\n" in f"{label.hazard_text}\n"


@pytest.mark.spec("SDB-222")
def test_section_16_may_print_its_sentence_without_a_full_stop() -> None:
    """The organ in place of "die Organe", and no full stop (#74)."""
    label = _parsed(
        CODES_ONLY,
        "H373: Kann das Blut schädigen bei längerer oder wiederholter "
        "(oraler) Exposition\n"
        "H400: Sehr giftig für Wasserorganismen\n",
    ).sheet.hazard_statements
    assert label.section_16_wordings["H373"] == (
        "Kann das Blut schädigen bei längerer oder wiederholter (oraler) Exposition"
    )
    shown = with_section_16(label.hazard_text, label.section_16_wordings)
    assert shown == (
        "H373 (Blut): Kann das Blut schädigen bei längerer oder wiederholter "
        "(oraler) Exposition"
    )
    # The parenthesis stays where the sheet prints it.
    assert normalize_statements(shown or "", ("H", "EUH")) == shown


@pytest.mark.spec("SDB-222")
@pytest.mark.parametrize(
    "line",
    [
        "H373, H302, H315, H319, H411",
        "H373 H302 H315 H319 H411",
        "H373 STOT RE 2 Blut Leber",
    ],
)
def test_without_a_full_stop_only_a_sentence_of_the_wording_counts(line: str) -> None:
    """A row of codes or a table's leftovers is no sentence, stop or not."""
    label = _parsed(CODES_ONLY, f"{line}\nH400: Sehr giftig.\n").sheet.hazard_statements
    assert "H373" not in label.section_16_wordings


@pytest.mark.spec("SDB-222")
def test_a_bare_code_gives_way_to_its_filled_hole() -> None:
    assert with_section_16("H373\nH373 (Blut)", {"H373": "Kann …"}) == (
        "H373 (Blut): Kann …"
    )


SMALL_PACKAGE = (
    "2.2 Kennzeichnungselemente\n"
    "Signalwort: Achtung\n"
    "Gefahrenhinweise: H319 Verursacht schwere Augenreizung.\n"
    "Sicherheitshinweise: P280 Schutzhandschuhe tragen.\n"
    "Kennzeichnung von Verpackungen bei einem Inhalt von nicht mehr als 125 ml\n"
    "Signalwort: Achtung\n"
    "Gefahrenhinweise: H319\n"
    "Sicherheitshinweise: P102, P280, P501\n"
)


@pytest.mark.spec("SDB-222", "SDB-188")
def test_a_small_package_s_label_takes_sentences_from_section_16_too() -> None:
    """Its own sentence, then the label's, then section 16's (#71)."""
    label = _parsed(
        SMALL_PACKAGE,
        WORDED_P_IN_16 + "P280: Schutzkleidung tragen.\n",
        "Eye Irrit. 2, H319\n",
    ).sheet.hazard_statements
    small = label.further_labels[0].label
    # The label's own sentences (SDB-188) ...
    assert small.hazard_text == "H319 Verursacht schwere Augenreizung."
    assert small.precautionary_text == "P102\nP280 Schutzhandschuhe tragen.\nP501"
    # ... and section 16's for what neither prints with one.
    assert small.section_16_wordings == {
        "P102": "Darf nicht in die Hände von Kindern gelangen.",
        "P501": "Inhalt/Behälter der Entsorgung zuführen.",
    }
    assert label.section_16_wordings == {}
    assert with_section_16(small.precautionary_text, small.section_16_wordings) == (
        "P102: Darf nicht in die Hände von Kindern gelangen.\n"
        "P280 Schutzhandschuhe tragen.\n"
        "P501: Inhalt/Behälter der Entsorgung zuführen."
    )
    # A stored reading keeps them.
    extraction = _extraction(SMALL_PACKAGE, WORDED_P_IN_16, "Eye Irrit. 2, H319\n")
    sheet = SDSParser(language="de").parse(extraction).sheet
    stored = sheet_from_dict(sheet_to_dict(sheet, extraction))
    assert stored.hazard_statements.further_labels[0].label.section_16_wordings == (
        small.section_16_wordings
    )


@pytest.mark.spec("SDB-222", "SDB-17")
def test_a_filled_hole_survives_normalising_first() -> None:
    """The importer normalises each line before with_section_16."""
    wordings = {"H373": "Kann das Blut schädigen."}
    for printed in ("H373 (Blut)", "H373: (Blut)"):
        line = normalize_statements(printed, ("H", "EUH"))
        assert codes_without_wording(line) == ["H373"]
        assert (
            with_section_16(line, wordings) == "H373 (Blut): Kann das Blut schädigen."
        )
    assert normalize_statements("H373 (Blut)", ("H", "EUH")) == "H373 (Blut)"
    assert normalize_statements("H302 (oral)", ("H", "EUH")) == "H302: (oral)"
