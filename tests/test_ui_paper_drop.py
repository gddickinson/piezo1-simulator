"""The drop-a-paper panel.

Two things must be true before anything leaves the machine: the reader
can see the text that would be sent, and they have ticked a box saying
they want it sent. The panel also has to warn, in so many words, that a
manuscript under review or a grant application does not belong here —
this is the obvious place to drop one.
"""

from __future__ import annotations

import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from PyQt6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        try:
            app = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return app


class RecordingBackend:
    def __init__(self, reply=""):
        self.reply = reply
        self.calls = []

    def send(self, question, briefing=""):
        self.calls.append((question, briefing))

        class Reply:
            text = self.reply
            ok = True
        return Reply()


GOOD = {
    "title": "Structure of PIEZO1",
    "doi": "10.1038/nature25453",
    "figures": [{"label": "Figure 1a", "shows": "The blade",
                 "pdb_id": "8YEZ", "residues": [2496],
                 "passage": "PIEZO1 adopts a curved trimeric blade."}],
}


@pytest.fixture
def panel(qapp, tmp_path, human_structure):
    from piezo1.papers.library import Library
    from piezo1.ui.panels.paper_drop_panel import PaperDropPanel

    backend = RecordingBackend(json.dumps(GOOD))
    widget = PaperDropPanel(
        library=Library(tmp_path / "lib"),
        backend_for=lambda: backend,
        known_ids=lambda: {"8YEZ"},
        structure_for=lambda pdb: human_structure if pdb == "8YEZ" else None)
    widget.backend = backend
    yield widget
    widget.deleteLater()


def _pdf(tmp_path, text="PIEZO1 adopts a curved trimeric blade."):
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ImportError:
        pytest.skip("reportlab not installed")
    path = tmp_path / "paper.pdf"
    c = canvas.Canvas(str(path), pagesize=letter)
    c.drawString(72, 720, text)
    c.save()
    return path


# ------------------------------------------------- what it says before it acts

def test_the_panel_says_the_text_goes_to_anthropic(panel):
    assert "anthropic" in panel.warning_label.text().lower()


def test_the_panel_warns_about_unpublished_and_confidential_material(panel):
    words = panel.warning_label.text().lower()
    assert "under review" in words
    assert "grant" in words


# ---------------------------------------------------- nothing sent by accident

def test_dropping_a_file_shows_the_text_before_sending_anything(panel,
                                                                tmp_path):
    panel.accept_path(str(_pdf(tmp_path, "A distinctive sentence.")))
    assert "A distinctive sentence." in panel.text_preview.toPlainText()
    assert panel.backend.calls == [], "the drop itself must send nothing"


def test_the_send_button_is_disabled_until_consent_is_given(panel,
                                                            tmp_path):
    panel.accept_path(str(_pdf(tmp_path)))
    assert panel.send_button.isEnabled() is False
    panel.consent_check.setChecked(True)
    assert panel.send_button.isEnabled() is True


def test_consent_alone_does_not_enable_sending_with_no_paper(panel):
    panel.consent_check.setChecked(True)
    assert panel.send_button.isEnabled() is False


def test_send_refuses_while_the_box_is_unticked(panel, tmp_path):
    panel.accept_path(str(_pdf(tmp_path)))
    panel.send()
    panel.wait_for_reply(5.0)
    assert panel.backend.calls == []


def test_a_refused_pdf_shows_its_reason_and_sends_nothing(panel, tmp_path):
    bad = tmp_path / "notes.txt"
    bad.write_text("not a pdf")
    panel.accept_path(str(bad))
    assert "pdf" in panel.status.text().lower()
    assert panel.backend.calls == []


def test_a_refused_pdf_leaves_sending_disabled(panel, tmp_path):
    bad = tmp_path / "notes.txt"
    bad.write_text("not a pdf")
    panel.accept_path(str(bad))
    panel.consent_check.setChecked(True)
    assert panel.send_button.isEnabled() is False


# --------------------------------------------------------------- the library

def test_a_read_paper_appears_in_the_library_list(panel, tmp_path):
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    panel.send()
    panel.wait_for_reply(5.0)
    assert panel.library_list.count() == 1
    assert "PIEZO1" in panel.library_list.item(0).text()


def test_a_dropped_pdf_is_not_copied_into_the_library(panel, tmp_path):
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    panel.send()
    panel.wait_for_reply(5.0)
    assert not list(panel.library.root.glob("*.pdf"))


def test_an_invented_quotation_is_dropped(panel, tmp_path):
    record = json.loads(json.dumps(GOOD))
    record["figures"][0]["passage"] = "The blade opens at 2 mN/m."
    panel.backend.reply = json.dumps(record)
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    panel.send()
    panel.wait_for_reply(5.0)
    assert "not in the text" in panel.dropped_label.text()


def test_a_paper_is_never_read_by_an_agent_allowed_to_edit(panel, tmp_path):
    """The text is somebody else's; permission given for the reader's own
    questions does not extend to it."""
    seen = []
    send = type(panel.backend).send
    type(panel.backend).send = lambda self, q, b="": (
        seen.append(self.allow_edits), send(self, q, b))[1]
    panel.backend.allow_edits = True
    try:
        panel.accept_path(str(_pdf(tmp_path)))
        panel.consent_check.setChecked(True)
        panel.send()
        panel.wait_for_reply(5.0)
    finally:
        type(panel.backend).send = send
    assert seen == [False]
    assert panel.backend.allow_edits is True


def test_what_was_dropped_in_verification_is_shown_to_the_reader(panel,
                                                                 tmp_path):
    record = json.loads(json.dumps(GOOD))
    record["figures"][0]["pdb_id"] = "9ZZZ"
    panel.backend.reply = json.dumps(record)
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    panel.send()
    panel.wait_for_reply(5.0)
    assert "9ZZZ" in panel.dropped_label.text()


def test_a_prose_reply_is_reported_and_stores_nothing(panel, tmp_path):
    panel.backend.reply = "I had a look and it is about PIEZO1."
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    panel.send()
    panel.wait_for_reply(5.0)
    assert panel.library.papers() == []
    assert panel.status.text().strip()


def test_consent_resets_for_the_next_paper(panel, tmp_path):
    """Agreement is per paper, not once for the session."""
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    panel.send()
    panel.wait_for_reply(5.0)
    panel.accept_path(str(_pdf(tmp_path)))
    assert panel.consent_check.isChecked() is False


def test_the_feature_registry_lists_the_drop_panel():
    from piezo1.ui.feature_map import feature_by_key
    assert feature_by_key("learn.paper_library") is not None


# ------------------------------------- the helpers the menu entry depends on

@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


def test_known_structure_ids_are_the_entries_the_app_holds(window):
    """The guard against an invented PDB ID is only as good as this list."""
    ids = window._known_structure_ids()
    assert ids
    assert all(isinstance(x, str) for x in ids)
    assert {r.pdb for r in window.registry.available()} <= set(ids)


def test_structure_by_id_returns_none_for_an_entry_not_held(window):
    assert window._structure_by_id("9ZZZ") is None


def test_structure_by_id_loads_an_entry_that_is_held(window):
    available = window.registry.available()
    if not available:
        pytest.skip("no structures downloaded in this checkout")
    structure = window._structure_by_id(available[0].pdb)
    assert structure is not None
    assert len(structure.res_seq) > 0


def test_the_assistant_backend_helper_exists_and_does_not_raise(window):
    window._assistant_backend()


# --------------------------------- a refusal must name what actually failed

def test_a_backend_failure_is_reported_as_itself(panel, tmp_path):
    """Reply is an answer or a failure, never both. Reading .text on a
    failure gives "", so the reader was told Claude returned nothing when
    the truth was no key, a 401, or an unreachable host."""
    class Failing:
        def send(self, question, briefing=""):
            class Reply:
                text = ""
                ok = False
                error = "No API key has been entered."
            return Reply()

    panel._backend_for = lambda: Failing()
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    panel.send()
    panel.wait_for_reply(5.0)
    assert "API key" in panel.status.text()


def test_the_preview_states_how_much_is_actually_sent(panel, tmp_path):
    """Not the whole paper: build_question caps it. Claiming otherwise
    tells the reader a 150,000-character paper went in full."""
    from piezo1.papers.reader import MAX_CHARS
    long_text = "PIEZO1 blade. " * 6000          # ~84,000 characters
    panel.accept_path(str(_pdf(tmp_path, long_text)))
    shown = panel.text_preview.toPlainText()
    assert str(f"{MAX_CHARS:,}") in shown or "60,000" in shown
    assert "cut" in shown.lower() or "not be sent" in shown.lower()


def test_the_warning_names_the_route_that_will_be_used(panel):
    """The CLI route has no API key and runs an agent in the repository;
    the consent text must not describe only the HTTPS one."""
    assert panel.route_label.text().strip()


def test_the_panel_does_not_promise_a_walk_through_it_cannot_give(panel):
    """Nothing turns a MachineReadPaper into a Scene, so the library is a
    list of what Claude read, not something to walk through in 3-D."""
    words = panel.findChildren(type(panel.warning_label))
    text = " ".join(w.text().lower() for w in words)
    assert "walk through in 3-d" not in text


# ----------------------------------------- the UI must not freeze for 180 s

def test_sending_does_not_block_the_ui_thread(panel, tmp_path, qapp):
    """The API timeout is 180 s. Called in the slot, the viewer is frozen
    for as long as Claude takes: no repaint, no cancel, a beachball."""
    import time

    class Slow:
        def send(self, question, briefing=""):
            time.sleep(0.6)

            class Reply:
                text = json.dumps(GOOD)
                ok = True
                error = ""
            return Reply()

    panel._backend_for = lambda: Slow()
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    started = time.monotonic()
    panel.send()
    assert time.monotonic() - started < 0.4, "send() blocked the UI thread"
    panel.wait_for_reply(5.0)
    qapp.processEvents()
    assert panel.library.papers(), "the answer never arrived"


def test_the_button_is_disabled_while_a_read_is_running(panel, tmp_path):
    """Otherwise the reader sends the same paper three times."""
    class Slow:
        def send(self, question, briefing=""):
            import time
            time.sleep(0.4)

            class Reply:
                text = json.dumps(GOOD)
                ok = True
                error = ""
            return Reply()

    panel._backend_for = lambda: Slow()
    panel.accept_path(str(_pdf(tmp_path)))
    panel.consent_check.setChecked(True)
    panel.send()
    assert panel.send_button.isEnabled() is False
    panel.wait_for_reply(5.0)


def test_the_consent_box_names_the_route_it_will_actually_use(panel):
    """Agreeing to "Anthropic's API" while the text goes to a local
    agent is consent to the wrong thing."""
    panel._backend_for = lambda: type("B", (), {"label": "Claude Code"})()
    panel._show_route()
    assert "Claude Code" in panel.consent_check.text()
