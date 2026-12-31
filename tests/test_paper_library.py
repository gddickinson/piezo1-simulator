"""Machine-read papers on disk.

They live under DATA_DIR, which is gitignored: this repository must not
accumulate anyone's papers, and the PDFs themselves are never copied in
at all — only what was read out of them, with what was dropped.
"""

from __future__ import annotations

import pytest

from piezo1.papers.library import Library
from piezo1.papers.reader import MachineReadPaper


def _paper(title="Structure of PIEZO1", doi="10.1038/nature25453"):
    return MachineReadPaper(
        title=title, doi_as_read=doi,
        figures=[{"label": "Figure 1a", "shows": "The blade",
                  "pdb_id": "8YEZ", "residues": [2496],
                  "passage": "Figure 1a shows the blade."}],
        dropped=["Figure 2b: names no PDB entry."],
        source_text_chars=4096,
        source_path="/somewhere/outside/the/repo/paper.pdf")


def test_a_paper_round_trips_through_the_library(tmp_path):
    lib = Library(tmp_path)
    key = lib.add(_paper())
    back = lib.get(key)
    assert back.title == "Structure of PIEZO1"
    assert back.figures[0]["pdb_id"] == "8YEZ"


def test_what_was_dropped_survives_the_round_trip(tmp_path):
    """The reader's honesty is worthless if storage throws it away."""
    lib = Library(tmp_path)
    key = lib.add(_paper())
    assert lib.get(key).dropped == ["Figure 2b: names no PDB entry."]


def test_a_machine_read_paper_is_stored_as_machine_read(tmp_path):
    lib = Library(tmp_path)
    key = lib.add(_paper())
    assert lib.get(key).status == "machine_read"


def test_two_papers_keep_separate_entries(tmp_path):
    lib = Library(tmp_path)
    lib.add(_paper("First paper", "10.1038/aaaa1111"))
    lib.add(_paper("Second paper", "10.1038/bbbb2222"))
    assert len(lib.papers()) == 2


def test_two_papers_with_the_same_title_do_not_overwrite(tmp_path):
    lib = Library(tmp_path)
    a = lib.add(_paper("Same", "10.1038/aaaa1111"))
    b = lib.add(_paper("Same", "10.1038/bbbb2222"))
    assert a != b
    assert len(lib.papers()) == 2


def test_removing_a_paper_removes_its_file(tmp_path):
    lib = Library(tmp_path)
    key = lib.add(_paper())
    assert list(tmp_path.glob("*.json"))
    lib.remove(key)
    assert lib.papers() == []
    assert not list(tmp_path.glob("*.json"))


def test_the_library_survives_being_reopened(tmp_path):
    Library(tmp_path).add(_paper())
    assert len(Library(tmp_path).papers()) == 1


def test_a_corrupt_file_is_skipped_not_fatal(tmp_path):
    lib = Library(tmp_path)
    lib.add(_paper())
    (tmp_path / "broken.json").write_text("{not json")
    assert len(lib.papers()) == 1


def test_the_default_root_is_under_the_gitignored_data_dir():
    from piezo1.config import DATA_DIR
    assert DATA_DIR in Library().root.parents or \
        Library().root.parent == DATA_DIR


def test_the_pdf_itself_is_never_copied_in(tmp_path):
    """Only what was read out of it, and where it came from."""
    lib = Library(tmp_path)
    lib.add(_paper())
    assert not list(tmp_path.glob("*.pdf"))


def test_getting_a_key_that_is_not_there_raises(tmp_path):
    with pytest.raises(KeyError):
        Library(tmp_path).get("nope")


def test_the_unverified_doi_survives_the_round_trip(tmp_path):
    lib = Library(tmp_path)
    key = lib.add(_paper())
    back = lib.get(key)
    assert back.doi_as_read == "10.1038/nature25453"
    assert back.doi_verified is False


def test_a_doi_is_never_loaded_back_as_verified(tmp_path):
    """Whatever the file says. Nothing in this application resolves a
    DOI, so nothing may read one back as resolved."""
    import json
    lib = Library(tmp_path)
    key = lib.add(_paper())
    path = tmp_path / f"{key}.json"
    data = json.loads(path.read_text())
    data["doi_verified"] = True
    path.write_text(json.dumps(data))
    assert lib.get(key).doi_verified is False


def test_entries_pair_each_paper_with_its_own_key(tmp_path):
    """papers() skips a corrupt file and keys() does not, so a UI that
    indexes one list by the other's row number deletes the wrong paper."""
    lib = Library(tmp_path)
    lib.add(_paper("Alpha", "10.1038/aaaa1111"))
    lib.add(_paper("Beta", "10.1038/bbbb2222"))
    (tmp_path / "aaa-broken.json").write_text("{not json")
    entries = lib.entries()
    assert [p.title for _k, p in entries] == ["Alpha", "Beta"]
    for key, paper in entries:
        assert lib.get(key).title == paper.title
