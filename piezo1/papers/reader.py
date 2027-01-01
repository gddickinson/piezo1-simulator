"""Read a dropped paper with Claude, and refuse to guess.

The risk this module exists to manage is not failure, it is fabrication.
A model reading a paper can produce a PDB ID, a residue number and a DOI
that are all plausible and none of them real, and a library of those is
worse than no library at all, because it looks like evidence and will be
cited as such.

So nothing here is trusted on the model's word:

* a PDB ID must be one this application actually holds,
* a residue number must exist in that structure (by number; the
  prompt does not ask for a chain, so none is checked),
* a DOI must look like a DOI or it is dropped — never constructed,
* a figure must carry the passage it was read from, and that passage must
  be in the text that was sent,
* and everything that survives is marked ``machine_read``, never
  ``recreated``.

The refusals for an unreadable file all happen *before* the backend is
called, so a file that cannot be used is never uploaded.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

__all__ = ["MachineReadPaper", "PaperReadError", "READER_PROMPT",
           "build_question", "extract_text", "paper_from_reply",
           "parse_reply", "read_paper", "verify"]

#: A DOI as the registry defines it. Used to drop a malformed one, never
#: to repair it: a repaired DOI is an invented citation. Matching this
#: says the string is *shaped* like a DOI, not that it resolves — which
#: is why what survives is stored as ``doi_as_read``, not as ``doi``.
DOI = re.compile(r"^10\.\d{4,9}/[-._;()/:A-Za-z0-9]+$")

#: The only top-level keys kept. Anything else the model volunteers is a
#: value nobody asked for and nobody checked.
RECORD_KEYS = ("title",)

#: Keys a reply must carry to be a record at all.
REQUIRED = ("title", "figures")

#: Keys every figure must carry, and the only ones kept. A whitelist
#: rather than a blacklist: a model that volunteers "pore_diameter_A":
#: 8.4 has volunteered a number no one measured, and stored beside a
#: verified PDB ID and a quoted passage it is indistinguishable from a
#: measurement of ours.
FIGURE_KEYS = ("label", "shows", "pdb_id", "residues", "passage")

#: How much of a paper to send. Long enough for the figure legends and
#: methods of a structure paper, short enough to stay one request.
MAX_CHARS = 60_000

READER_PROMPT = """\
You are cataloguing the structural figures of one paper so a 3-D viewer \
can set itself up for each of them.

Reply with ONE JSON object and nothing else. Its keys:

  title    the paper's title, exactly as printed
  doi      the paper's DOI, or "" if the text does not state one
  figures  a list, one entry per figure panel that shows a STRUCTURE

Each figure entry:

  label     the panel's own label, e.g. "Figure 1a"
  shows     one sentence on what the panel shows
  pdb_id    the PDB entry the panel is built from, or "" if not stated
  residues  residue numbers the panel calls out, as integers; [] if none
  passage   the sentence or legend you read this from, quoted from the text

Rules, which matter more than completeness:

* Do not guess and do not invent. If the text does not state a PDB ID, a \
residue number or a DOI, leave it empty rather than supplying a likely one.
* Quote the passage verbatim. An entry whose passage you cannot quote \
should be left out.
* Panels that are not structures — gels, traces, bar charts, schematics — \
are left out entirely.
"""


class PaperReadError(Exception):
    """The paper, or the reply about it, cannot be used — and why."""


@dataclass
class MachineReadPaper:
    """One paper as a model read it, with everything unverifiable removed."""

    title: str
    #: The DOI exactly as the model read it, shaped like a DOI but not
    #: resolved against Crossref or PubMed. Never presented as the
    #: paper's confirmed DOI; see :attr:`doi_verified`.
    doi_as_read: str = ""
    #: False until something checks the DOI against a registry. Nothing
    #: in this application does yet, so it is always False.
    doi_verified: bool = False
    figures: list = field(default_factory=list)
    #: What was removed in verification, and why. Shown to the reader.
    dropped: list = field(default_factory=list)
    source_text_chars: int = 0
    source_path: str = ""
    #: Never "recreated". This was read by a model, not checked by a person.
    status: str = "machine_read"


# --------------------------------------------------------------- extraction

def extract_text(path: str) -> str:
    """The PDF's text layer.

    Raises :class:`PaperReadError`, with the reason, for a file that is
    not a PDF, one that is encrypted, or one that is a scan with no text
    in it. Every one of those checks runs before anything is sent
    anywhere.
    """
    from pathlib import Path

    from pypdf import PdfReader
    from pypdf.errors import PdfReadError as _PdfReadError

    file = Path(path)
    if not file.exists():
        raise PaperReadError(f"There is no file at {path}.")
    if file.suffix.lower() != ".pdf":
        raise PaperReadError(
            f"{file.name} is not a PDF. This reads PDFs; export the paper "
            f"as one first.")
    try:
        reader = PdfReader(str(file))
    except _PdfReadError as exc:
        raise PaperReadError(
            f"{file.name} is not a readable PDF: {exc}") from exc
    except Exception as exc:                            # pragma: no cover
        raise PaperReadError(
            f"{file.name} could not be opened: {exc}") from exc

    if getattr(reader, "is_encrypted", False):
        try:
            if reader.decrypt("") == 0:
                raise PaperReadError(
                    f"{file.name} is encrypted and needs a password. Save "
                    f"an unlocked copy first.")
        except PaperReadError:
            raise
        except Exception as exc:
            raise PaperReadError(
                f"{file.name} is encrypted and cannot be opened "
                f"here.") from exc

    try:
        text = "\n".join((page.extract_text() or "")
                         for page in reader.pages)
    except Exception as exc:                            # pragma: no cover
        raise PaperReadError(f"{file.name}: its text could not be read: "
                             f"{exc}") from exc
    if not text.strip():
        raise PaperReadError(
            f"{file.name} has no text layer — it looks like a scan. Run it "
            f"through OCR first, or use a publisher's PDF.")
    return text


def build_question(text: str) -> str:
    """The prompt plus the paper, trimmed to one request's worth."""
    body = text[:MAX_CHARS]
    return f"{READER_PROMPT}\n\n--- the paper ---\n{body}"


# ------------------------------------------------------------------ parsing

def parse_reply(reply_text: str) -> dict:
    """The JSON object in a reply, or a refusal naming what was wrong.

    A model often introduces itself before the JSON; that is not a
    failure, so the outermost braces are taken rather than the whole
    string. What *is* a failure is prose with no object in it, an object
    that does not parse, and one missing a key the record needs — each
    of which is one refusal, never a half-filled record.
    """
    text = (reply_text or "").strip()
    if not text:
        raise PaperReadError("Claude returned nothing.")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise PaperReadError(
            "Claude replied in prose, not the JSON object this needs. "
            "Nothing was catalogued.")
    try:
        record = json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise PaperReadError(
            f"Claude's reply is not valid JSON ({exc.msg} at character "
            f"{exc.pos}); it may have been cut short. Nothing was "
            f"catalogued.") from exc
    if not isinstance(record, dict):
        raise PaperReadError("Claude's reply is not a JSON object.")
    missing = [key for key in REQUIRED if key not in record]
    if missing:
        raise PaperReadError(
            f"Claude's reply is missing {', '.join(missing)}. Nothing was "
            f"catalogued.")
    if not isinstance(record.get("figures"), list):
        raise PaperReadError("Claude's reply has a 'figures' that is not a "
                             "list. Nothing was catalogued.")
    return record


# ------------------------------------------------------- the honesty guards

def _squash(text: str) -> str:
    """Letters and digits only, lower case.

    A PDF's text layer breaks lines, hyphenates and spaces words in ways a
    quotation does not copy, so only what survives all of that is compared.
    """
    return re.sub(r"[\W_]+", "", text).lower()


def _quoted_from(passage: str, squashed: str) -> bool:
    """Whether every part of a quotation, split at its ellipses, is there."""
    parts = [_squash(p) for p in re.split(r"\.\.\.|…", passage)]
    return any(parts) and all(p in squashed for p in parts)


def verify(record: dict, known_ids, structure_for,
           text: str | None = None) -> tuple[dict, list]:
    """Strip everything the application cannot confirm, and say what went.

    ``known_ids`` are the entries this application holds; ``structure_for``
    loads one by id, returning ``None`` when it is not available. ``text`` is
    what was sent; given it, a passage that is not in it is not a quotation.
    """
    dropped: list[str] = []
    clean = {key: record.get(key, "") for key in RECORD_KEYS}
    extra = [k for k in record
             if k not in RECORD_KEYS and k not in ("doi", "figures")]
    if extra:
        dropped.append(
            f"Keys nobody asked for were not stored: {', '.join(extra)}. "
            f"Only what the prompt requested and this application can "
            f"check is kept.")

    doi = str(record.get("doi") or "").strip()
    if doi and not DOI.match(doi):
        dropped.append(f"DOI {doi!r} is not a well-formed DOI, so it was "
                       f"left out rather than repaired.")
        doi = ""
    # Shape is not resolution. Until something checks it against a
    # registry it is what the model read, and is stored under a name that
    # says so.
    clean["doi_as_read"] = doi
    clean["doi_verified"] = False

    squashed = None if text is None else _squash(text)
    figures = []
    for figure in record.get("figures") or []:
        if not isinstance(figure, dict):
            dropped.append("A figure entry was not an object.")
            continue
        label = str(figure.get("label") or "?")
        missing = [k for k in FIGURE_KEYS if k not in figure]
        if missing:
            dropped.append(f"{label}: missing {', '.join(missing)}, so it "
                           f"is a half-filled record and was not stored.")
            continue
        unasked = [k for k in figure if k not in FIGURE_KEYS]
        if unasked:
            dropped.append(
                f"{label}: keys nobody asked for were not stored: "
                f"{', '.join(unasked)}.")
        if not str(figure.get("passage") or "").strip():
            dropped.append(f"{label}: no passage was quoted for it, so it "
                           f"cannot be checked against the paper.")
            continue
        if squashed is not None and not _quoted_from(
                str(figure["passage"]), squashed):
            dropped.append(f"{label}: the passage quoted for it is not in the "
                           f"text that was sent.")
            continue
        pdb = str(figure.get("pdb_id") or "").strip().upper()
        if not pdb:
            dropped.append(f"{label}: names no PDB entry.")
            continue
        if pdb not in {str(x).upper() for x in known_ids}:
            dropped.append(f"{label}: PDB {pdb} is not an entry this "
                           f"application holds.")
            continue
        structure = structure_for(pdb)
        if structure is None:
            dropped.append(f"{label}: {pdb} is catalogued but not "
                           f"downloaded, so its residues cannot be checked.")
            continue
        kept, lost = _check_residues(figure.get("residues"), structure)
        for number in lost:
            dropped.append(f"{label}: residue {number} is not in {pdb}.")
        entry = {k: figure[k] for k in FIGURE_KEYS}
        entry["pdb_id"] = pdb
        entry["residues"] = kept
        figures.append(entry)
    clean["figures"] = figures
    return clean, dropped


def _check_residues(residues, structure) -> tuple[list, list]:
    """Split claimed residue numbers into those the structure has and not."""
    kept, lost = [], []
    for value in residues or []:
        try:
            number = int(value)
        except (TypeError, ValueError):
            lost.append(value)
            continue
        if bool((structure.res_seq == number).any()):
            kept.append(number)
        else:
            lost.append(number)
    return kept, lost


# ------------------------------------------------------------- the whole job

def paper_from_reply(reply, text: str, path: str, known_ids,
                     structure_for) -> MachineReadPaper:
    """Everything after the backend answers. Split out so the caller can
    run the one slow step — the backend — off the UI thread."""
    # A Reply is an answer or a failure, never both: on a failure its
    # text is empty, so parsing it would report "Claude returned nothing"
    # when the truth was an unset key, a 401, or an unreachable host.
    if not getattr(reply, "ok", True):
        raise PaperReadError(str(getattr(reply, "error", "")
                                 or "Claude could not be reached."))
    record, dropped = verify(parse_reply(getattr(reply, "text", "")),
                             known_ids, structure_for, text[:MAX_CHARS])
    return MachineReadPaper(
        title=str(record.get("title") or "").strip() or "Untitled",
        doi_as_read=record.get("doi_as_read", ""),
        doi_verified=bool(record.get("doi_verified", False)),
        figures=record.get("figures", []),
        dropped=dropped,
        source_text_chars=len(text),
        source_path=str(path))


def read_paper(path: str, backend, known_ids, structure_for
               ) -> MachineReadPaper:
    """Extract, ask, parse, verify. Any step may refuse, and says why.

    Blocking. The UI uses :func:`extract_text`, then the backend on a
    thread, then :func:`paper_from_reply`; this is for scripts and tests.
    """
    text = extract_text(path)                 # before the backend, always
    reply = backend.send(build_question(text), "")
    return paper_from_reply(reply, text, path, known_ids, structure_for)
