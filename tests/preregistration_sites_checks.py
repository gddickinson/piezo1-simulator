"""What the F1715 pre-registration must say — the checks, by subject.

Split from ``test_preregistration_sites.py`` at the 500-line limit and along
the seam ``calibration_register.py`` uses: this is the half a reader audits by
eye — every clause the document is required to contain and why — and the test
module is the mechanism that proves each of them can fail, by running it
against a deliberately weakened copy.

Nothing here is collected by pytest. Each ``check_*`` is a plain function of
the document's text that raises ``AssertionError`` when a clause has gone, and
``CHECKS`` is the list both halves agree on.
"""
from __future__ import annotations

import re
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / "docs" / "PREREGISTRATION_SITES.md"
FROZEN = {"min_flattened_volume_A3": 100.0,
          "max_curved_to_flattened_ratio": 0.5,
          "min_protomers": 2.0,
          "coverage_shell_A": 10.0,
          "control_max_fraction_of_f1715_change": 0.5,
          "control_min_separation_A": 20.0,
          "ambiguous_pairing_rmsd_ratio": 1.25}


def _text() -> str:
    return DOC.read_text()


def _section(text: str, number: int, flat: bool = True) -> str:
    """One numbered section, flattened so neither a line wrap nor a blockquote
    continuation marker can matter.

    The rule in §5 is written as a blockquote, so a wrapped sentence inside it
    is broken by ``"\\n> "`` rather than by whitespace alone. Flattening only
    whitespace left every assertion that spanned such a wrap silently
    unmatchable, which is the same fragility round 3 found in ``rep`` and fixed
    only for plain prose.
    """
    m = re.search(rf"^## {number}\. .*?(?=^## \d+\. |\Z)", text, re.S | re.M)
    assert m, f"section {number} missing"
    body = re.sub(r"^\s*>\s?", "", m.group(0), flags=re.M)
    return " ".join(body.split()) if flat else m.group(0)


def rule_block(text: str) -> dict[str, float]:
    m = re.search(r"```\nRULE\n(.*?)```", text, re.S)
    assert m, "machine-readable RULE block missing"
    return {k: float(v) for k, v in
            re.findall(r"^(\w+) = ([\d.]+)$", m.group(1), re.M)}


def check_confound_first(text: str) -> None:
    """Section 1 is the confound, it precedes the hypothesis, and it names 11ZC."""
    s1 = _section(text, 1)
    assert "confound" in s1[:60].lower()
    assert "11ZC" in s1 and "no side chains" in s1
    assert "7WLU against 7WLT at matched coverage" in s1
    assert "cannot support the hypothesis" in s1
    assert "hypothesis" in _section(text, 2)[:40].lower()
    # order by title, not by number: swapping the titles must be caught
    assert text.index("The confound, stated first") < text.index("## 2. The hypothesis")
    assert text.index("## 1. The confound") < text.index("## 2. The hypothesis")


def check_rule_frozen(text: str) -> None:
    assert rule_block(text) == FROZEN
    s5 = _section(text, 5)
    # prose is checked separately from the block, which also contains "0.5"
    prose = re.sub(r"```.*?```", "", _section(text, 5, flat=False), flags=re.S)
    prose = " ".join(prose.replace("> ", " ").split())
    assert "V(7WLU) ≥ **100 Å³**" in prose
    assert "V(7WLT) ≤ **0.5 × V(7WLU)**" in prose
    assert "at least 2 of the 3 protomers" in prose
    assert "**not** followed by changing the threshold" in s5


def check_operationalised(text: str) -> None:
    """The procedures that make the frozen numbers executable."""
    s1, s4, s5 = _section(text, 1), _section(text, 4), _section(text, 5)
    # matched coverage: a procedure, symmetric, not circular, restricted atoms
    assert "Detection runs on a restricted atom set, not on a masked volume" in s1
    assert "union over 7WLT and 7WLU" in s1
    assert "not taken from 7WLU's detection" in s1
    assert "`Pocket.atom_indices`" in s1
    assert "not evaluable" in s1
    # matched coverage must be in the Supported rule itself, not only in section 1
    assert "at matched coverage (§1.1)" in s5
    # pairing
    assert "match_protomers" in s5 and "Chain labels are not used" in s5
    assert "Ambiguous pairing" in s5 and "under **every** correspondence" in s5
    # control: named, in both numberings, metered
    assert "mouse F2239 (human F2223" in s4
    assert "F1729" in s4 and "inside the shell" in s4
    assert "pre-filter, not the guarantee" in s4
    assert "invalid for P" in s4 and "neither a pass nor a failure" in s4
    assert "**in both entries**" in s4
    assert "`control_min_separation_A` (20 Å" in s4
    assert "`analysis.measure.sasa`" in s4 and "sasa.probe_radius" in s4
    assert "averaged over the three protomers" in s4
    assert "rounded to three decimals" in s4
    assert "nearest in sequence to 1715" in s4
    assert "whether the control residue had any detected pocket at all" in s4
    assert "**uninformative**" in s4 and "not a passed control" in s4
    assert "its own shell, centred on the control residue" in s4
    assert "**absolute** change" in s4 and "|d_control|" in s4
    assert "median over valid, evaluable protomers" in s4
    # a pocket may count for one protomer only
    assert "attributed to one protomer only" in s1
    assert "not counted for the others" in s1
    assert "(0.5)" in s4 and "of F1715's own median" in s4
    # the Supported rule's control clause and the failure list use the same state
    assert "does not **fail**" in s5 and "negative control **fails**" in s5
    assert "uninformative" in s5 and "was **not tested**" in s5


def check_contact_definition(text: str) -> None:
    """The two definitions every distance and every contact is measured by.

    Without these, neither the statistic nor the pocket-level invalidity
    clause can be executed: "lining" and "side-chain centroid" would each have
    two readings, and Task 4 would choose one after seeing the numbers.
    """
    s1, s3, s4 = _section(text, 1), _section(text, 3), _section(text, 4)
    # (a) the side-chain centroid: which atoms, and what 7WLU's actually is
    assert "Definition (side-chain centroid)" in s1
    assert "whose atom name is not N, CA, C or O" in s1
    assert "CB, CG, CD1, CD2, CE1, CE2 and CZ, CB included" in s1
    assert "per protomer and per entry" in s1
    assert "it is the position of CB alone" in s1
    # (b) contact: any heavy atom, which array the indices are in, one definition
    assert "Definition (contact)" in s1
    assert "**any heavy atom** of residue R in chain P" in s1
    assert "no side-chain restriction" in s1
    # the symmetry claim an earlier draft made was false, and is corrected
    assert "It is not symmetric at residue 1715" in s1
    assert "The asymmetry runs **against** H₁" in s1
    assert "not indices into `Structure.xyz`" in s1
    assert "Where this definition is used, and the one place it is not" in s1
    assert "It is **not** used to decide whether the control residue" in s1
    # the statistic must defer to it rather than restate it loosely
    assert "exactly as **§1.1 step 5** defines it" in s3
    # (c) the invalidity clause, in the API's own terms
    assert "contacts** (§1.1 step 5) both residue 1715" in s4
    assert "**not** decided by the one-protomer attribution" in s4
    assert "in **every** protomer P in which it contacts both residues" in s4
    assert "**in either entry** independently" in s4
    assert "the control does not get a pairing of its own" in s4
    assert "read off the **same two runs**" in s4
    # (d) the control's "had a pocket" test uses the strict reading, in order,
    #     with both readings reported — permissive there favours the stronger
    #     verdict, which is the one direction a definitional choice must not take
    assert "evaluated **in that order**" in s4
    assert "different contact definitions on purpose" in s4
    assert "judged on the **permissive** definition" in s4
    assert "judged on a **strict** reading" in s4
    assert "a **side-chain** heavy atom of the control residue" in s4
    assert "**Both readings are reported**" in s4
    assert ("whether the control residue had any detected pocket at all** — "
            "under **both** contact readings") in s4


def check_weaknesses_stated_first(text: str) -> None:
    """Both weaknesses are in section 1, ahead of the hypothesis, unsoftened."""
    s1 = _section(text, 1)
    assert "### 1.2 The two weaknesses, named before any volume is computed" in s1
    assert text.index("### 1.2 The two weaknesses") < text.index("## 2. The hypothesis")
    # (a) the flattened entry does not model the ring — stated as a fact and a bound
    assert "7WLU does not model F1715's own side chain either" in s1
    assert "modelled as N, CA, C, O and CB" in s1
    assert "the defect that disqualifies 11ZC" in s1
    assert "**not evidence that the cavity is conformation-dependent**" in s1
    assert "Considered and rejected: disqualifying 7WLU outright" in s1
    # (b) the control probably will not fire, and that is a limitation
    assert "may well not fire, and probably will not" in s1
    assert "**not selected for any likelihood of bordering one**" in s1
    assert "cannot be chosen without running the detector" in s1
    assert "is a **likely** result here and not an exceptional one" in s1
    assert "**limitation of this design, not a merit of it**" in s1


def check_uninformative_is_not_supported(text: str) -> None:
    """An uninformative control yields a named weaker verdict, not "Supported"."""
    s5 = _section(text, 5)
    assert "**Supported, confounded, specificity untested**" in s5
    assert "weaker verdict than the first and is not corroboration" in s5
    assert 'may not be reported as "Supported" with a footnote' in s5
    # the Supported verdict itself now requires a control that passed
    assert "**and is not uninformative** — that is, it passes" in s5
    # the three verdicts are named and the old denial of a third is gone
    assert "There are exactly three" in s5
    assert "No fourth, no borderline" in s5
    assert "There is no third outcome" not in text
    # and both supported verdicts carry the unmodelled-ring qualifier
    assert "not modelled in 7WLU" in s5


def check_confound_is_in_the_verdict_name(text: str) -> None:
    """The label a reader quotes carries the confound, not only the sentence.

    §5.3 makes the qualifying sentence compulsory, which does nothing for a
    reader who quotes "Supported". Both supported verdicts are therefore named
    with the confound, the tag is attached by a condition rather than by fiat,
    and the untagged form is stated to be unavailable on this comparison.
    """
    s5 = _section(text, 5)
    assert "**Supported, confounded (ring unmodelled in 7WLU)**" in s5
    assert "**Supported, confounded, specificity untested**" in s5
    assert "Why the confound is in the name and not only beside it" in s5
    assert "A sentence printed next to a verdict is not what gets quoted" in s5
    # attached by a stated condition, so a future entry could earn the plain name
    assert ("takes `confounded` whenever the flattened entry does not model the "
            "complete side chain of residue 1715") in s5
    assert "That is a coordinate check, not a detection one" in s5
    # and the untagged name is explicitly off the table here
    assert "no untagged \"Supported\"" in s5
    assert "a result reporting one is wrong on its face" in s5
    # the name does not discharge the sentence
    assert "The names do not replace the sentence" in s5
    # nowhere may a bare supported verdict be offered as a name
    assert "> **Supported** " not in text and "1. **Supported**\n" not in text


def check_rule_and_failure_agree(text: str) -> None:
    """Supported-rule clauses and the failure list must cover the same ground."""
    s5 = _section(text, 5)
    # anchored on the clause opener, not on the verdict name: since round 5 the
    # name carries its qualifiers, so no bare "**Supported**" exists in §5.
    sup = s5[s5.index("only if **all** hold"):s5.index("Anything else is")]
    fail = s5[s5.index("The prediction fails if any"):]
    for clause, token in [("matched-coverage", "matched coverage"),
                          ("control", "negative control"),
                          ("pairing", "pairing"),
                          ("evaluable", "evaluable")]:
        assert token in sup or clause == "evaluable", f"rule lacks {clause}"
        assert token in fail, f"failure list lacks {clause}"


def check_failure_meaning(text: str) -> None:
    s6 = _section(text, 6)
    assert "limit of the detector" in s6
    assert "not a refutation of Verkest et al" in s6


def check_failure_is_the_firmer_direction(text: str) -> None:
    """§6 says, before the run, which outcome is the stronger one here.

    It is the reverse of the usual asymmetry, so a reader who is not told will
    under-read a null: 7WLU is missing the six atoms that would otherwise fill
    the space, so the detector was handed a model biased towards finding a
    cavity, and finding none is the result these coordinates can carry.
    """
    s6 = _section(text, 6)
    assert "the failure is the more informative direction of this test" in s6
    assert "it is the opposite of the usual one" in s6
    assert "biased **towards** finding a cavity there" in s6
    assert "even with the ring absent" in s6
    assert "should not read it as the uninformative outcome" in s6
    # without unsaying the non-refutation, which is a different question
    assert "still **not** is a refutation of Verkest et al" in s6
    # the firmness is conditional on *which* route led to Not supported
    assert "That firmness is conditional" in s6
    assert "clause 1 of §5.2 failing because no flattened-state cavity is detected" in s6
    assert "none of those says anything about whether a flattened-state cavity exists" in s6
    assert "is not the firmer direction" in s6


def check_numbering(text: str) -> None:
    s2 = _section(text, 2)
    assert "mouse" in s2 and "human" in s2 and "mouse_to_human" in s2
    assert "F1715" in s2


def check_no_result(text: str) -> None:
    # any heading level, any wording that reports an outcome
    assert not re.search(r"^#+ .*(result|outcome|finding|measured volume)", text,
                         re.I | re.M)
    # no volume stated as a measurement: only the frozen thresholds may be given
    # unit spellings: "Å" (U+00C5) and "Å" (U+212B, angstrom sign) are visually
    # identical but different characters, and both are listed on purpose.
    vols = {float(v) for v in re.findall(
        r"(\d+(?:\.\d+)?)\s*(?:Å|A|Å)\s*\^?\s*(?:³|3)(?!\w)", text)}
    assert vols <= {0.0, 100.0}, f"unexpected volumes {vols - {0.0, 100.0}}"
    assert "committed before detection" in text


CHECKS = [check_confound_first, check_rule_frozen, check_failure_meaning,
          check_numbering, check_no_result, check_operationalised,
          check_rule_and_failure_agree, check_contact_definition,
          check_weaknesses_stated_first, check_uninformative_is_not_supported,
          check_confound_is_in_the_verdict_name,
          check_failure_is_the_firmer_direction]
