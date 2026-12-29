"""Guard on ``docs/DRUG_SITES.md``: that its pinned verdicts are still there.

**What a green run means, and what it does not.** It means every pinned verdict
phrase and number is still present in the section that owns it, that none of a
short list of overclaim phrases appears un-negated, and that no sentence
contains an un-negated ``is/are a/the (binding) site`` (that exact copula
form, and nothing wider). It does **not** mean the document is honest. This
is a guard against a later editor *softening what is already written*; it
cannot see *added* contradictions or edits to sentences nobody pinned. Known
shapes of the gap, found by mutation and deliberately left open:

* the site check is narrow. It misses "Pocket 3 becomes a binding site.",
  "Pocket 3 forms the binding site." and "Rows 1 and 2 are binding sites."
  (none has the copula form), and its own negator window excuses "This does
  not change that row 3 is a binding site." (a "not" within 40 characters
  before). All four are pinned as known gaps in
  ``test_the_site_check_has_the_gaps_the_docstring_names``;
* "This is not a caveat: these candidates are selective." is NOT caught: the
  ban reads a negator in the 60 characters *before* the phrase, and that
  "not" excuses the claim after the colon (pinned below as a known gap, so it
  flips loudly if the heuristic ever improves);
* edits to unpinned sentences: section 7's "the inference is weak" -> "strong",
  section 5's "never as validation" -> "as validation", section 2.1's "cannot
  separate a site from a patch" -> "can separate".

The ways to add a contradiction to prose are not enumerable, so widening the
lists does not close the gap; the pins are the defence and a reviewer reading
the diff is the rest. Nothing in this module makes a prose claim true.
"""

from __future__ import annotations

import re

import pytest

from piezo1.config import PROJECT_ROOT

DOCS = PROJECT_ROOT / "docs"


def _doc() -> str:
    return (DOCS / "DRUG_SITES.md").read_text()


def _flat(text: str) -> str:
    """Whitespace collapsed and markdown emphasis removed, so a needle is the
    sentence a reader sees rather than the line-wrapping it was written with."""
    return re.sub(r"\s+", " ", text.replace("*", "").replace("`", "")).strip()


def _sections() -> dict[str, str]:
    """Heading number -> that section's own text ("0" is the opening, before
    section 1). A subsection is its own key and is *not* part of its parent's,
    so a claim must be made in the section that owns it."""
    out: dict[str, list[str]] = {"0": []}
    key = "0"
    for line in _doc().splitlines():
        m = re.match(r"#{2,3} (\d+(?:\.\d+)?)[. ]", line)
        if m:
            key = m.group(1)
            out[key] = []
        out[key].append(line)
    return {k: _flat("\n".join(v)) for k, v in out.items()}


def test_the_document_states_the_refusals_and_the_ceiling():
    text = _doc().lower()
    assert "no piezo structure with" in text
    assert "candidate" in text
    assert "docking" in text          # the refusal, stated
    assert "gsmtx4 is not a pocket" in text
    assert "shared node" in text


def test_the_document_leads_with_the_failed_controls():
    """The positive control, then the F1715 percolation failure, both in the
    opening section — before the table a reader would take for the result."""
    sec = _sections()
    assert "does not recover it above chance" in sec["1.1"]
    assert "percolation control FAILED" in sec["1.4"]
    keys = [k for k in sec]
    assert keys.index("1.1") < keys.index("1.4") < keys.index("3"), keys
    assert "2" in keys and keys.index("2") > keys.index("1.4"), (
        "the F1715 failure belongs to the opening section, not a later one")


#: (section that owns the claim, the sentence or number it must carry). Verdict
#: phrases are pinned beside the numbers because a rewrite that reverses the
#: verdict leaves every number in place. Each needle is searched in its own
#: section only, case-sensitively, so a number elsewhere cannot stand in for a
#: claim that has been deleted or reversed.
PINNED = [
    # the opening states the verdict before any detail
    ("0", "did not recover the one proposed site"),
    ("0", "never observed"),
    ("0", 'carries site_evidence = "geometric" and no row may exceed it'),
    ("0", "Nothing below says a pocket is a binding site"),
    # 1 the positive control
    ("1.1", "does not recover it above chance"),
    ("1.1", "proposed site"),
    ("1.1", "score rank 86 of 566"),
    ("1.1", "detector rank 3"),
    ("1.1", "96th percentile"),
    ("1.1", "best-of-nine corrected p ≈ 0.31"),
    ("1.1", "score rank 270"),
    ("1.1", "detector rank 56"),
    ("1.1", "not evidence for the sites it does find"),
    # 2 it loses to the detector
    ("1.2", "loses to the plain detector ordering three times"),
    ("1.2", "4/15, 4/13, 10/32, 7/39"),
    ("1.2", "detector ranks 1, 2, 1, 2"),
    ("1.2", "8, 7, 16.5, 20"),
    ("1.2", "78–298"),
    ("1.2", "is not a claim that the detector's order is validated"),
    # 3 the mechanical axis
    ("1.3", "Three of four statistics fall inside the null"),
    ("1.3", "87.5th to the 65th"),
    ("1.3", "reverses sign"),
    ("1.3", "ρ = −0.444"),
    ("1.3", "−0.566 to −0.293"),
    ("1.3", "n = 150"),
    ("1.3", "No row in the registry reaches the 97.5th controlled null percentile"),
    ("1.3", "did not discriminate"),
    # 4 F1715
    ("1.4", "Supported, confounded (ring unmodelled in 7WLU)"),
    ("1.4", "not a cavity finding"),
    ("1.4", "percolation control FAILED"),
    ("1.4", "21,537 / 23,010 / 23,802 Å³"),
    ("1.4", "3,000 Å³"),
    ("1.4", "176 residues"),
    ("1.4", "a groove running along the flattened dome, not a cavity"),
    # 5 the band and the default
    ("2.1", "blob filter, not a discriminator"),
    ("2.1", "admits every detected pocket"),
    ("2.2", "cluster_distance = 2.0 fails the benchmark"),
    ("2.2", "1.5 and 1.75 recover it"),
    ("2.2", "was not changed"),
    # 9 the count, and the state-dependence that is not shown
    ("3", "Ten rows are five distinct cavities"),
    ("3", "not independent candidates"),
    ("3", "essentially unchanged in the flattened 7WLU"),
    ("3", "not shown to be state-dependent"),
    ("3", "not a near-hit on a real site"),
    ("3", "so they may be open vestibule"),
    ("3", "proposed Yoda1 pocket (not observed)"),
    # 6 selectivity
    ("4", "The mapping is calibrated"),
    ("4", "more than 0.2"),
    ("4", "The pocket-level ordering is not"),
    ("4", "(n = 5)"),
    ("4", "(n = 7)"),
    ("4", "+0.0716"),
    ("4", "p = 0.2917"),
    ("4", "recorded null"),
    ("4", "No claim is made that core pockets are less selective than blade ones"),
    # 7 chemistry
    ("5", "PIEZO2 has no ChEMBL target entry at all"),
    ("5", "All 16 human PIEZO1 EC50 records"),
    ("5", "one chemotype"),
    ("5", "400 nM"),
    ("5", "53-fold"),
    ("5", "500–26,600 nM"),
    ("5", "Only 1 of 6"),
    ("5", "independently confirms"),
    ("5", "26,600 nM"),
    ("5", "26.6 µM"),
    ("5", "It validates a registered number, not a site"),
    ("0", "python scripts/reproduce.py --only sites_settings"),
    ("3", "as little as one shared residue"),
    ("3", "docs/SCIENCE.md section 7b"),
    ("5", "one-off manual query of ChEMBL v34 on 2026-12-29"),
    ("5", "not refreshed by any script and not re-checked by the test suite"),
    ("5", "CHEMBL5169186"),
    ("5", "CHEMBL5143676"),
    # 8 refusals
    ("6", "No docking and no pose"),
    ("6", "No PIEZO structure with a bound small-molecule modulator exists"),
    ("6", "GsMTx4 is not a pocket"),
    ("6", "Jedi has a shared node, not a binding site"),
]


@pytest.mark.parametrize("section, needle", PINNED,
                         ids=[f"{s}:{n[:40]}" for s, n in PINNED])
def test_every_measured_result_and_its_verdict_is_in_its_own_section(
        section, needle):
    """The nine findings are the document's substance. A rewrite that softens,
    reverses or drops one fails here, by name, rather than quietly."""
    sec = _sections()
    assert section in sec, f"section {section} is missing"
    assert needle in sec[section], (
        f"section {section} no longer says {needle!r}")


#: Words whose presence is the overclaim only when they are *not* negated:
#: "not significant" and "no claim that pockets are selective" are correct
#: sentences and must stay writable.
OVERCLAIMS = ["significant", "are selective", "is selective",
              "are less selective", "are more selective",
              "is more selective", "is less selective"]
#: Phrases that are an overclaim however they are framed.
ALWAYS_BANNED = ["recovers it well", "recovered the one site", "did recover",
                 "some rows reach", "at least one row reaches",
                 "validated ranking"]
NEGATORS = re.compile(
    r"\b(no|not|never|nor|none|neither|nothing|cannot|without)\b|n't\b")


def unnegated(text: str, phrase: str, window: int = 60) -> list[str]:
    """Occurrences of ``phrase`` with no negator in the ``window`` characters
    before them, as context strings. Phrase-aware, not a bare substring match.

    A negator is a word (no, not, never, nor, none, neither, nothing, cannot,
    without) or a contraction ending in n't. A phrase glued to a negating
    prefix ("insignificant", "non-significant") is not an occurrence of it.
    """
    low, hits = text.lower(), []
    for m in re.finditer(re.escape(phrase), low):
        head = low[:m.start()]
        if phrase == "significant" and head.endswith(("in", "non-", "non ")):
            continue
        before = low[max(0, m.start() - window):m.start()]
        if not NEGATORS.search(before):
            hits.append(low[max(0, m.start() - 40):m.end() + 20])
    return hits


def test_the_negation_aware_ban_catches_the_claim_and_spares_its_denial():
    """Calibration, which must be able to fail: the ban fires on the plain
    claim and stays silent on correct sentences using the same words, including
    the n't contraction branch and the none/neither forms."""
    fires = [("These candidates are selective.", "are selective"),
             ("Core pockets are less selective than blade ones.",
              "are less selective"),
             ("The result is significant.", "significant")]
    for text, phrase in fires:
        assert unnegated(text, phrase), (text, phrase)
    silent = [("The difference is not significant.", "significant"),
              ("The difference is insignificant.", "significant"),
              ("The difference is non-significant.", "significant"),
              ("It isn't clear that this is significant.", "significant"),
              ("Row 3 doesn't show that the cavity is selective.",
               "is selective"),
              ("None of these pockets is selective.", "is selective"),
              ("Neither of rows 1 and 2 is selective.", "is selective"),
              ("Candidates are not selective.", "are selective"),
              ("No claim is made that core pockets are less selective than "
               "blade ones.", "are less selective")]
    for text, phrase in silent:
        assert not unnegated(text, phrase), (text, phrase)
    # a KNOWN GAP, pinned so it cannot be forgotten or silently closed: a
    # negator earlier in the window excuses a claim made after it.
    assert not unnegated("This is not a caveat: these candidates are "
                         "selective.", "are selective")
    # the contraction branch is live: remove it and the isn't case must fail
    assert NEGATORS.search("isn't") and not re.search(r"\bn't\b", "isn't")


@pytest.mark.parametrize("phrase", ALWAYS_BANNED)
def test_the_document_carries_no_overclaim_phrase(phrase):
    """The reversals a careless edit would make."""
    assert phrase not in _flat(_doc()).lower(), phrase


@pytest.mark.parametrize("phrase", OVERCLAIMS)
def test_the_document_makes_no_unnegated_selectivity_or_significance_claim(
        phrase):
    assert not unnegated(_flat(_doc()), phrase), phrase


def site_claims(text: str) -> list[str]:
    """Lines containing an un-negated ``is/are a/the (binding) site``.

    This is the whole of the check, and it is narrow: only that copula form,
    with a negator ("not", "never", "no ") anywhere in the 40 characters before
    it excusing the match. Other constructions are not seen (see the module
    docstring and ``test_the_site_check_has_the_gaps_the_docstring_names``).
    """
    hits = []
    for line in text.splitlines():
        low = line.lower()
        for m in re.finditer(r"\b(is|are) (a|the) (binding )?site", low):
            window = low[max(0, m.start() - 40):m.end() + 5]
            if not ("not" in window or "never" in window or "no " in window):
                hits.append(line)
    return hits


def test_the_document_never_calls_a_pocket_a_site():
    """'is a binding site' may appear only negated (the narrow form above)."""
    assert not site_claims(_doc())


def test_the_site_check_has_the_gaps_the_docstring_names():
    """Calibration and known gaps. The check must fire on its one form, and the
    shapes it cannot see are pinned as *not* firing, so that tightening the
    check flips this test and the docstring has to be rewritten with it."""
    assert site_claims("Pocket 3 is a binding site.")           # it can fail
    assert not site_claims("Pocket 3 is not a binding site.")   # spares denial
    # KNOWN GAPS: each is an overclaim the check does not see.
    assert not site_claims("Pocket 3 becomes a binding site.")
    assert not site_claims("Pocket 3 forms the binding site.")
    assert not site_claims("Rows 1 and 2 are binding sites.")
    assert not site_claims("This does not change that row 3 is a binding "
                           "site.")                              # negator excuse
