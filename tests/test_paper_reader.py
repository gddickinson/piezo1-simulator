"""Reading a dropped paper, and refusing to guess.

The risk here is not failure, it is fabrication. A model reading a paper
can produce a PDB ID, a residue number and a DOI that are all plausible
and none of them real, and a library of those is worse than no library
because it looks like evidence. Every test below is a guard against
that, or against sending something that should never have been sent.
"""

from __future__ import annotations

import json

import pytest

pytest.importorskip("pypdf", reason="install the 'papers' extra")

from piezo1.papers.reader import (
    PaperReadError,
    build_question,
    extract_text,
    parse_reply,
    read_paper,
    verify,
)


class RecordingBackend:
    """A stand-in for the assistant: records calls, returns canned text."""

    def __init__(self, reply: str = "") -> None:
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def send(self, question: str, briefing: str = ""):
        self.calls.append((question, briefing))

        class Reply:
            text = self.reply
            ok = True
        return Reply()


def _pdf(path, text="The PIEZO1 channel adopts a curved, trimeric blade."):
    """A real one-page PDF carrying a text layer."""
    from pypdf import PdfWriter
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ImportError:
        pytest.skip("reportlab not installed; cannot build a text-layer PDF")
    c = canvas.Canvas(str(path), pagesize=letter)
    c.drawString(72, 720, text)
    c.save()
    assert PdfWriter  # imported to prove pypdf is present
    return path


GOOD = {
    "title": "Structure of the mechanically activated ion channel PIEZO1",
    "doi": "10.1038/nature25453",
    "figures": [
        {"label": "Figure 1a", "shows": "The trimeric blade",
         "pdb_id": "8YEZ", "residues": [2496],
         "passage": "Figure 1a shows the trimeric blade of PIEZO1."},
    ],
}


def _structure_for(human_structure):
    def load(pdb):
        return human_structure if pdb == "8YEZ" else None
    return load


# ------------------------------------------- refusing before anything is sent

def test_a_file_that_is_not_a_pdf_is_refused_with_the_reason(tmp_path):
    bad = tmp_path / "notes.txt"
    bad.write_text("not a pdf at all")
    with pytest.raises(PaperReadError) as exc:
        extract_text(str(bad))
    assert "pdf" in str(exc.value).lower()


def test_a_missing_file_is_refused_with_the_reason(tmp_path):
    with pytest.raises(PaperReadError):
        extract_text(str(tmp_path / "nope.pdf"))


def test_a_pdf_with_no_text_layer_is_refused_as_scanned(tmp_path):
    from pypdf import PdfWriter
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    path = tmp_path / "scan.pdf"
    with open(path, "wb") as fh:
        writer.write(fh)
    with pytest.raises(PaperReadError) as exc:
        extract_text(str(path))
    assert "scan" in str(exc.value).lower() or "text" in str(exc.value).lower()


def test_an_encrypted_pdf_is_refused_with_the_reason(tmp_path):
    from pypdf import PdfWriter
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt("secret")
    path = tmp_path / "locked.pdf"
    with open(path, "wb") as fh:
        writer.write(fh)
    with pytest.raises(PaperReadError) as exc:
        extract_text(str(path))
    assert "encrypt" in str(exc.value).lower() or \
        "password" in str(exc.value).lower()


def test_nothing_is_sent_to_the_backend_when_extraction_fails(tmp_path,
                                                              human_structure):
    bad = tmp_path / "notes.txt"
    bad.write_text("not a pdf")
    backend = RecordingBackend(json.dumps(GOOD))
    with pytest.raises(PaperReadError):
        read_paper(str(bad), backend, {"8YEZ"},
                   _structure_for(human_structure))
    assert backend.calls == [], "a refused file must not be uploaded"


# -------------------------------------------- a bad reply is one refusal only

def test_prose_instead_of_json_is_refused():
    with pytest.raises(PaperReadError):
        parse_reply("I had a look at this paper and it is about PIEZO1.")


def test_truncated_json_is_refused():
    with pytest.raises(PaperReadError):
        parse_reply('{"title": "Structure of PIEZO1", "figures": [')


def test_json_missing_a_required_key_is_refused():
    with pytest.raises(PaperReadError) as exc:
        parse_reply(json.dumps({"title": "x"}))
    assert "figures" in str(exc.value)


def test_a_refusal_names_what_was_wrong():
    with pytest.raises(PaperReadError) as exc:
        parse_reply("not json")
    assert str(exc.value).strip()


def test_json_wrapped_in_prose_is_still_read():
    """Models like to introduce themselves; that is not a failure."""
    text = "Here is the result:\n" + json.dumps(GOOD) + "\nHope that helps."
    assert parse_reply(text)["title"] == GOOD["title"]


# ----------------------------------- the guards against a plausible invention

def test_a_pdb_id_the_app_does_not_hold_is_dropped_with_its_reason(
        human_structure):
    record = json.loads(json.dumps(GOOD))
    record["figures"][0]["pdb_id"] = "9ZZZ"
    clean, dropped = verify(record, {"8YEZ"}, _structure_for(human_structure))
    assert clean["figures"] == []
    assert any("9ZZZ" in d for d in dropped)


def test_a_residue_absent_from_that_structure_is_dropped_with_its_reason(
        human_structure):
    record = json.loads(json.dumps(GOOD))
    record["figures"][0]["residues"] = [2496, 999999]
    clean, dropped = verify(record, {"8YEZ"}, _structure_for(human_structure))
    assert clean["figures"][0]["residues"] == [2496]
    assert any("999999" in d for d in dropped)


def test_a_doi_that_does_not_look_like_one_is_left_out_not_invented(
        human_structure):
    record = json.loads(json.dumps(GOOD))
    record["doi"] = "probably 10.1038/something"
    clean, dropped = verify(record, {"8YEZ"}, _structure_for(human_structure))
    assert clean["doi_as_read"] == ""
    assert any("doi" in d.lower() for d in dropped)


def test_a_well_formed_doi_is_kept_but_only_as_read(human_structure):
    """Kept, because the shape is right; not promoted to a confirmed
    DOI, because nothing has resolved it."""
    clean, _dropped = verify(json.loads(json.dumps(GOOD)), {"8YEZ"},
                             _structure_for(human_structure))
    assert clean["doi_as_read"] == "10.1038/nature25453"
    assert "doi" not in clean


def test_a_verified_record_keeps_the_passage_it_came_from(human_structure):
    clean, _dropped = verify(json.loads(json.dumps(GOOD)), {"8YEZ"},
                             _structure_for(human_structure))
    assert "Figure 1a" in clean["figures"][0]["passage"]


def test_a_figure_with_no_passage_is_dropped(human_structure):
    record = json.loads(json.dumps(GOOD))
    record["figures"][0]["passage"] = ""
    clean, dropped = verify(record, {"8YEZ"}, _structure_for(human_structure))
    assert clean["figures"] == []
    assert any("passage" in d.lower() for d in dropped)


def test_a_structure_the_loader_cannot_open_drops_the_figure(human_structure):
    """Known to the catalogue but not downloaded: we cannot check its
    residues, so we do not assert them."""
    def missing(_pdb):
        return None
    clean, dropped = verify(json.loads(json.dumps(GOOD)), {"8YEZ"}, missing)
    assert clean["figures"] == []
    assert dropped


# ------------------------------------------------------------- the whole read

def test_the_status_is_machine_read_never_recreated(tmp_path,
                                                    human_structure):
    backend = RecordingBackend(json.dumps(GOOD))
    paper = read_paper(str(_pdf(tmp_path / "p.pdf")), backend, {"8YEZ"},
                       _structure_for(human_structure))
    assert paper.status == "machine_read"


def test_the_whole_read_reports_what_it_dropped(tmp_path, human_structure):
    record = json.loads(json.dumps(GOOD))
    record["figures"][0]["pdb_id"] = "9ZZZ"
    backend = RecordingBackend(json.dumps(record))
    paper = read_paper(str(_pdf(tmp_path / "p.pdf")), backend, {"8YEZ"},
                       _structure_for(human_structure))
    assert paper.dropped


def test_the_question_carries_the_papers_text(tmp_path, human_structure):
    backend = RecordingBackend(json.dumps(GOOD))
    read_paper(str(_pdf(tmp_path / "p.pdf", "A distinctive sentence here.")),
               backend, {"8YEZ"}, _structure_for(human_structure))
    assert "A distinctive sentence here." in backend.calls[0][0]


def test_the_prompt_asks_for_json_and_forbids_guessing():
    question = build_question("some paper text")
    lowered = question.lower()
    assert "json" in lowered
    assert "guess" in lowered or "invent" in lowered


def test_the_paper_records_how_much_text_was_sent(tmp_path, human_structure):
    backend = RecordingBackend(json.dumps(GOOD))
    paper = read_paper(str(_pdf(tmp_path / "p.pdf")), backend, {"8YEZ"},
                       _structure_for(human_structure))
    assert paper.source_text_chars > 0


# ------------------------------- nothing unverified may masquerade as fact

def test_a_key_nobody_asked_for_is_not_stored(human_structure):
    """A model volunteering a pore diameter is volunteering a number no
    one checked. Stored beside a verified PDB ID and a quoted passage it
    is indistinguishable from a measurement, and will be cited as one."""
    record = json.loads(json.dumps(GOOD))
    record["figures"][0]["pore_diameter_A"] = 8.4
    record["figures"][0]["resolution"] = "2.9 A"
    clean, _dropped = verify(record, {"8YEZ"},
                             _structure_for(human_structure))
    assert "pore_diameter_A" not in clean["figures"][0]
    assert "resolution" not in clean["figures"][0]


def test_a_top_level_key_nobody_asked_for_is_not_stored(human_structure):
    record = json.loads(json.dumps(GOOD))
    record["impact_factor"] = 49.9
    clean, _dropped = verify(record, {"8YEZ"},
                             _structure_for(human_structure))
    assert "impact_factor" not in clean


def test_a_figure_missing_a_required_key_is_dropped(human_structure):
    """FIGURE_KEYS exists to stop a half-filled figure being stored."""
    record = json.loads(json.dumps(GOOD))
    del record["figures"][0]["shows"]
    clean, dropped = verify(record, {"8YEZ"},
                            _structure_for(human_structure))
    assert clean["figures"] == []
    assert any("shows" in d for d in dropped)


def test_a_doi_is_marked_unverified_not_asserted(human_structure):
    """The shape of a DOI is not evidence that it resolves. Until it is
    checked against Crossref it is what the model read, and is stored
    and shown as that."""
    clean, _dropped = verify(json.loads(json.dumps(GOOD)), {"8YEZ"},
                             _structure_for(human_structure))
    assert clean["doi_as_read"] == "10.1038/nature25453"
    assert clean.get("doi_verified") is False


def test_the_paper_exposes_the_doi_as_unverified(tmp_path, human_structure):
    backend = RecordingBackend(json.dumps(GOOD))
    paper = read_paper(str(_pdf(tmp_path / "p.pdf")), backend, {"8YEZ"},
                       _structure_for(human_structure))
    assert paper.doi_as_read == "10.1038/nature25453"
    assert paper.doi_verified is False
