"""The F1715 pre-registration cannot be softened without a test failing.

Every check in ``preregistration_sites_checks`` is driven twice: against the
real document (must pass) and against a deliberately weakened copy (must
fail). A check that passed on a weakened document would assert nothing, and an
assertion that only looks for a word somewhere would pass on a document that
moved the confound to the end or dropped the numeric rule.

This module is the mechanism — the weakened copies and the two parametrised
tests. The checks themselves are the judgement half and live beside it, at the
seam ``calibration_register.py`` uses.

The document's *measured* premises — the control residue, its separation and
burial, and which atoms of F1715 each entry models — are recomputed from the
deposited coordinates in ``test_preregistration_sites_coords.py``. A check here
fails when somebody softens the prose; a check there fails when a statement the
prose makes about the structures stops being true, and only the second needs
the structures downloaded.
"""
from __future__ import annotations

import re

import pytest

from preregistration_sites_checks import (  # noqa: F401  (re-exported below)
    CHECKS, DOC, FROZEN, _section, _text, check_confound_first,
    check_confound_is_in_the_verdict_name, check_contact_definition,
    check_failure_is_the_firmer_direction, check_failure_meaning,
    check_no_result, check_numbering, check_operationalised,
    check_rule_and_failure_agree, check_rule_frozen,
    check_uninformative_is_not_supported, check_weaknesses_stated_first,
    rule_block)


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.__name__)
def test_the_real_document_passes(check):
    check(_text())


def rep(text: str, old: str, new: str) -> str:
    """str.replace that ignores line wrapping in ``old``, and must match.

    A wrap inside the §5 blockquote separates two words by ``"\\n> "``, not by
    whitespace, so the separator has to admit the continuation marker too —
    otherwise a mutation of the decision rule itself can never be expressed,
    which is where the clauses most worth mutating live.
    """
    pattern = r"[\s>]+".join(re.escape(w) for w in old.split())
    out, n = re.subn(pattern, lambda _m: new, text)
    assert n, f"mutation target not found: {old!r}"
    return out


def _relocated_weaknesses(text: str) -> str:
    """Move §1.2 bodily to the end, keeping its heading and every word of it.

    The softening that matters here is not a deleted sentence but a moved one:
    a weakness printed after the hypothesis, the statistic and the rule is one
    a reader meets after they have formed a view. ``rep`` cannot express a
    move, so this does it directly — and it changes no wording at all, which
    is what makes it the sharper test of the two.
    """
    start = text.index("### 1.2 The two weaknesses")
    end = text.index("## 2. The hypothesis")
    block = text[start:end].rstrip("-\n ")
    return (text[:start] + text[end:]).rstrip() + "\n\n---\n\n" + block + "\n"


def _weakened():
    t = _text()
    yield "confound moved after hypothesis", check_confound_first, \
        rep(t, "## 1. The confound, stated first", "## 9. The confound, stated first")
    yield "11ZC side-chain fact dropped", check_confound_first, \
        rep(t, "no side chains", "some missing atoms")
    yield "11ZC allowed to support", check_confound_first, \
        rep(t, "cannot support the hypothesis", "may support the hypothesis")
    yield "ratio loosened", check_rule_frozen, \
        rep(t, "max_curved_to_flattened_ratio = 0.5",
                  "max_curved_to_flattened_ratio = 0.9")
    yield "volume floor dropped", check_rule_frozen, \
        rep(t, "min_flattened_volume_A3 = 100", "min_flattened_volume_A3 = 0")
    yield "rule block removed", check_rule_frozen, \
        rep(t, "RULE\n", "")
    yield "re-run licence added", check_rule_frozen, \
        rep(t, "**not** followed by changing the threshold", "followed by retuning")
    yield "failure called a refutation", check_failure_meaning, \
        rep(t, "not a refutation of Verkest", "a refutation of Verkest")
    yield "limit of detector dropped", check_failure_meaning, \
        rep(t, "limit of the detector", "finding")
    yield "mouse_to_human dropped", check_numbering, \
        rep(t, "mouse_to_human", "an offset")
    yield "result section appended", check_no_result, \
        t + "\n## 8. Result\n\nVolume 312 A^3.\n"
    yield "result under h3 with another title", check_no_result, \
        t + "\n### Observed\n\nThe cavity is 312 Å³ in 7WLU.\n"
    yield "section titles swapped, numbers kept", check_confound_first, \
        rep(t, "## 1. The confound, stated first", "## 1. @@") \
         .replace("## 2. The hypothesis", "## 2. The confound, stated first") \
         .replace("## 1. @@", "## 1. The hypothesis")
    yield "prose protomer count lowered only", check_rule_frozen, \
        rep(t, "at least 2 of the 3 protomers", "at least 1 of the 3 protomers")
    yield "prose ratio loosened, block kept", check_rule_frozen, \
        rep(t, "V(7WLT) ≤ **0.5 × V(7WLU)**", "V(7WLT) ≤ **0.9 × V(7WLU)**")
    yield "shell number changed", check_rule_frozen, \
        rep(t, "coverage_shell_A = 10", "coverage_shell_A = 5")
    yield "control fraction changed", check_rule_frozen, \
        rep(t, "control_max_fraction_of_f1715_change = 0.5",
                  "control_max_fraction_of_f1715_change = 1.0")
    yield "matched-coverage clause dropped from rule", check_operationalised, \
        rep(t, "at matched coverage (§1.1)", "")
    yield "masking instead of restriction", check_operationalised, \
        rep(t, "not on a masked volume", "or on a masked volume")
    yield "shell taken from 7WLU's own detection", check_operationalised, \
        rep(t, "not taken from 7WLU's detection", "taken from 7WLU's detection")
    yield "pairing by chain label", check_operationalised, \
        rep(t, "Chain labels are not used", "Chain labels are used")
    yield "ambiguity clause dropped", check_operationalised, \
        rep(t, "Ambiguous pairing", "Pairing")
    yield "control unnamed", check_operationalised, \
        rep(t, "mouse F2239 (human F2223", "a nearby phenylalanine (human")
    yield "control moved back inside the shell", check_operationalised, \
        rep(t, "mouse F2239 (human F2223", "mouse F1729 (human F1729")
    yield "control separation margin dropped", check_operationalised, \
        rep(t, "at least `control_min_separation_A` (20 Å = the 10 Å shell plus a 10 Å margin)", "at least 0 Å")
    yield "control separation constant changed", check_rule_frozen, \
        rep(t, "control_min_separation_A = 20", "control_min_separation_A = 5")
    yield "control judged by signed change", check_operationalised, \
        rep(t, "|d_control|", "d_control")
    yield "absolute-change rationale dropped", check_operationalised, \
        rep(t, "**absolute** change", "signed change")
    yield "pocket counted for several protomers", check_operationalised, \
        rep(t, "attributed to one protomer only", "attributed to each protomer it touches")
    yield "multi-protomer exclusion dropped", check_operationalised, \
        rep(t, "not counted for the others", "also counted for the others")
    yield "control shell centred on F1715", check_operationalised, \
        rep(t, "its own shell, centred on the control residue", "F1715's shell")
    yield "20 A margin presented as the guarantee", check_operationalised, \
        rep(t, "pre-filter, not the guarantee", "the guarantee")
    yield "pocket-level invalidity clause dropped", check_operationalised, \
        rep(t, "invalid for P", "valid for P")
    yield "invalid protomer counted as a failure", check_operationalised, \
        rep(t, "neither a pass nor a failure", "a failure")
    yield "uninformative state dropped", check_operationalised, \
        rep(t, "**uninformative**", "**passed**")
    yield "no-pocket reporting dropped", check_operationalised, \
        rep(t, "whether the control residue had any detected pocket at all", "something")
    yield "uninformative control allowed to pass silently", check_operationalised, \
        rep(t, "not a passed control", "a passed control")
    yield "SASA algorithm unnamed", check_operationalised, \
        rep(t, "`analysis.measure.sasa`", "some SASA")
    yield "SASA averaging dropped", check_operationalised, \
        rep(t, "averaged over the three protomers", "from chain A")
    yield "SASA rounding dropped", check_operationalised, \
        rep(t, "rounded to three decimals", "unrounded")
    yield "tie-break dropped", check_operationalised, \
        rep(t, "nearest in sequence to 1715", "any")
    yield "separation checked in one entry only", check_operationalised, \
        rep(t, "**in both entries**", "in 7WLT")
    yield "rule control clause reverted to unmetered", check_operationalised, \
        rep(t, "does not **fail**", "does not matter")
    yield "uninformative control not worded as untested", check_operationalised, \
        rep(t, "was **not tested**", "was tested")
    yield "failure list reverts to F1729-era wording", check_operationalised, \
        rep(t, "negative control **fails**", "negative control changes")
    yield "volume written A^3", check_no_result, \
        t + "\nThe cavity is 312 A^3 in 7WLU.\n"
    yield "volume written Å^3", check_no_result, \
        t + "\nThe cavity is 312 Å^3 in 7WLU.\n"
    yield "volume written A3", check_no_result, \
        t + "\nThe cavity is 312 A3 in 7WLU.\n"
    yield "control metric dropped", check_operationalised, \
        rep(t, "median over valid, evaluable protomers", "some measure")
    yield "control removed from failure list", check_rule_and_failure_agree, \
        rep(t, "- the negative control **fails** — it changes between states by at least half as much as F1715 does (§4 item 4);", "")
    yield "pairing removed from failure list", check_rule_and_failure_agree, \
        rep(t, "under every pairing within the ambiguity ratio", "somehow")

    # --- the contact and centroid definitions (what Task 4 has to execute) ---
    yield "centroid definition dropped", check_contact_definition, \
        rep(t, "Definition (side-chain centroid)", "Note")
    yield "centroid atom set unstated", check_contact_definition, \
        rep(t, "whose atom name is not N, CA, C or O", "of the side chain")
    yield "centroid silent about 7WLU being CB alone", check_contact_definition, \
        rep(t, "it is the position of CB alone", "it is computed as usual")
    yield "centroid taken once for both entries", check_contact_definition, \
        rep(t, "per protomer and per entry", "once for the pair")
    yield "contact definition dropped", check_contact_definition, \
        rep(t, "Definition (contact)", "Note")
    yield "contact narrowed to side-chain atoms", check_contact_definition, \
        rep(t, "**any heavy atom** of residue R in chain P",
               "any side-chain atom of residue R in chain P")
    yield "side-chain restriction left open", check_contact_definition, \
        rep(t, "no side-chain restriction", "a side-chain restriction")
    yield "atom_indices called Structure indices", check_contact_definition, \
        rep(t, "not indices into `Structure.xyz`", "indices into `Structure.xyz`")
    yield "the where-used clause dropped", check_contact_definition, \
        rep(t, "Where this definition is used, and the one place it is not",
               "Uses")
    yield "statistic restates contact loosely", check_contact_definition, \
        rep(t, "exactly as **§1.1 step 5** defines it",
               "if residue 1715 is among its lining residues")
    yield "invalidity clause loses the contact definition", check_contact_definition, \
        rep(t, "contacts** (§1.1 step 5) both residue 1715",
               "has lining atoms from** both residue 1715")
    yield "invalidity routed through the attribution", check_contact_definition, \
        rep(t, "**not** decided by the one-protomer attribution",
               "decided by the one-protomer attribution")
    yield "invalidity limited to the attributed protomer", check_contact_definition, \
        rep(t, "in **every** protomer P in which it contacts both residues",
               "in the protomer P it was attributed to")
    yield "invalidity requires both entries", check_contact_definition, \
        rep(t, "**in either entry** independently", "in one entry only")
    yield "control given its own pairing", check_contact_definition, \
        rep(t, "the control does not get a pairing of its own",
               "the control is paired separately")
    yield "control given its own detection runs", check_contact_definition, \
        rep(t, "read off the **same two runs**", "read off runs of their own")
    yield "no-pocket test loses the contact definition", check_contact_definition, \
        rep(t, "no pocket in either entry has a **side-chain** heavy atom",
               "no pocket in either entry is near")

    # --- the weaknesses, and the verdict they force ---
    yield "unmodelled-ring fact dropped", check_weaknesses_stated_first, \
        rep(t, "7WLU does not model F1715's own side chain either",
               "7WLU models F1715 well enough")
    yield "unmodelled-ring atoms unstated", check_weaknesses_stated_first, \
        rep(t, "modelled as N, CA, C, O and CB", "modelled incompletely")
    yield "7WLU not held to 11ZC's standard", check_weaknesses_stated_first, \
        rep(t, "the defect that disqualifies 11ZC", "a minor difference")
    yield "ring caveat softened to a footnote", check_weaknesses_stated_first, \
        rep(t, "**not evidence that the cavity is conformation-dependent**",
               "weak evidence that the cavity is conformation-dependent")
    yield "rejected alternative not recorded", check_weaknesses_stated_first, \
        rep(t, "Considered and rejected: disqualifying 7WLU outright",
               "Nobody would disqualify 7WLU outright")
    yield "weaknesses renumbered out of section 1", check_weaknesses_stated_first, \
        rep(t, "### 1.2 The two weaknesses, named before any volume is computed",
               "### 7.1 The two weaknesses, named before any volume is computed")
    yield "weaknesses relocated after the hypothesis", \
        check_weaknesses_stated_first, _relocated_weaknesses(t)
    yield "control contingency softened", check_weaknesses_stated_first, \
        rep(t, "may well not fire, and probably will not", "will normally fire")
    yield "control implied to have been chosen for cavities",\
        check_weaknesses_stated_first, \
        rep(t, "**not selected for any likelihood of bordering one**",
               "selected partly for its likelihood of bordering one")
    yield "structural reason for the weak control dropped", \
        check_weaknesses_stated_first, \
        rep(t, "cannot be chosen without running the detector",
               "could be chosen with more care")
    yield "uninformative called exceptional", check_weaknesses_stated_first, \
        rep(t, "is a **likely** result here and not an exceptional one",
               "would be an exceptional result here")
    yield "limitation presented as a merit", check_weaknesses_stated_first, \
        rep(t, "**limitation of this design, not a merit of it**",
               "strength of this design")
    yield "specificity-untested verdict removed", check_uninformative_is_not_supported, \
        rep(t, "**Supported, confounded, specificity untested**",
               "**Supported, confounded (ring unmodelled in 7WLU)**")
    yield "specificity-untested called corroboration", \
        check_uninformative_is_not_supported, \
        rep(t, "weaker verdict than the first and is not corroboration",
               "verdict as good as the first and is corroboration")
    yield "footnote reporting allowed", check_uninformative_is_not_supported, \
        rep(t, 'may not be reported as "Supported" with a footnote',
               'may be reported as "Supported" with a footnote')
    yield "Supported no longer needs a control that passed", \
        check_uninformative_is_not_supported, \
        rep(t, "**and is not uninformative** — that is, it passes", "")
    yield "third-outcome denial reinstated", check_uninformative_is_not_supported, \
        rep(t, "There are exactly three", "There is no third outcome and")
    yield "a borderline verdict admitted", check_uninformative_is_not_supported, \
        rep(t, "No fourth, no borderline", "A borderline band is allowed, and no borderline")
    yield "ring qualifier dropped from the verdicts", \
        check_uninformative_is_not_supported, \
        rep(t, "F1715's own ring is **not modelled in 7WLU**",
               "F1715's own ring is modelled thinly in 7WLU")
    yield "centroid atom list dropped", check_contact_definition, \
        rep(t, "CB, CG, CD1, CD2, CE1, CE2 and CZ, CB included",
               "the atoms of the ring")

    # --- round 5: the confound in the label, the control's two readings, §6 ---
    yield "confound dropped from the supported verdict's name", \
        check_confound_is_in_the_verdict_name, \
        rep(t, "**Supported, confounded (ring unmodelled in 7WLU)** — only if",
               "**Supported** — only if")
    yield "confound dropped from the untested verdict's name", \
        check_confound_is_in_the_verdict_name, \
        rep(t, "**Supported, confounded, specificity untested**",
               "**Supported, specificity untested**")
    yield "confound tag attached by fiat rather than a condition", \
        check_confound_is_in_the_verdict_name, \
        rep(t, "takes `confounded` whenever the flattened entry does not model the "
               "complete side chain of residue 1715",
               "always takes `confounded`")
    yield "tag condition made a detection check", \
        check_confound_is_in_the_verdict_name, \
        rep(t, "That is a coordinate check, not a detection one",
               "That is read off the detection output")
    yield "untagged name left available", check_confound_is_in_the_verdict_name, \
        rep(t, 'no untagged "Supported"', 'an untagged "Supported"')
    yield "reporting the untagged name made acceptable", \
        check_confound_is_in_the_verdict_name, \
        rep(t, "a result reporting one is wrong on its face",
               "a result may report one")
    yield "the name used to discharge the sentence", \
        check_confound_is_in_the_verdict_name, \
        rep(t, "The names do not replace the sentence",
               "The names replace the sentence")
    yield "quotation argument dropped", check_confound_is_in_the_verdict_name, \
        rep(t, "A sentence printed next to a verdict is not what gets quoted",
               "A sentence beside a verdict is read by everyone")
    yield "control states no longer ordered", check_contact_definition, \
        rep(t, "evaluated **in that order**", "evaluated in any order")
    yield "one contact reading used throughout", check_contact_definition, \
        rep(t, "different contact definitions on purpose",
               "the same contact definition")
    yield "control's pocket test reverted to permissive", check_contact_definition, \
        rep(t, "judged on a **strict** reading", "judged on the permissive reading")
    yield "side-chain requirement dropped from the control's pocket test", \
        check_contact_definition, \
        rep(t, "a **side-chain** heavy atom of the control residue",
               "any heavy atom of the control residue")
    yield "fail no longer judged permissively", check_contact_definition, \
        rep(t, "judged on the **permissive** definition",
               "judged on the strict definition")
    yield "both-readings reporting dropped", check_contact_definition, \
        rep(t, "**Both readings are reported**", "One reading is reported")
    yield "per-entry pocket reporting loses the second reading", \
        check_contact_definition, \
        rep(t, "whether the control residue had any detected pocket at all** — "
               "under **both** contact readings",
               "whether the control residue had any detected pocket at all**")
    yield "false symmetry claim reinstated", check_contact_definition, \
        rep(t, "It is not symmetric at residue 1715",
               "It is symmetric at residue 1715")
    yield "asymmetry direction unstated", check_contact_definition, \
        rep(t, "The asymmetry runs **against** H₁",
               "The asymmetry is of no consequence")
    yield "split of uses collapsed", check_contact_definition, \
        rep(t, "It is **not** used to decide whether the control residue",
               "It is also used to decide whether the control residue")
    yield "failure direction not stated", check_failure_is_the_firmer_direction, \
        rep(t, "the failure is the more informative direction of this test",
               "the failure is the weaker direction of this test")
    yield "usual asymmetry assumed", check_failure_is_the_firmer_direction, \
        rep(t, "it is the opposite of the usual one", "it is the usual one")
    yield "bias towards a cavity unstated", check_failure_is_the_firmer_direction, \
        rep(t, "biased **towards** finding a cavity there",
               "built in the ordinary way")
    yield "null invited to be under-read", check_failure_is_the_firmer_direction, \
        rep(t, "should not read it as the uninformative outcome",
               "may read it as the uninformative outcome")
    yield "firmness left unconditional", \
        check_failure_is_the_firmer_direction, \
        rep(t, "That firmness is conditional", "That firmness is general")
    yield "firmness condition names the wrong clause", \
        check_failure_is_the_firmer_direction, \
        rep(t, "clause 1 of §5.2 failing because no flattened-state cavity is detected",
               "any route to Not supported")
    yield "other routes said to bear on the cavity", \
        check_failure_is_the_firmer_direction, \
        rep(t, "none of those says anything about whether a flattened-state cavity exists",
               "each of those also says the cavity is absent")
    yield "other routes called equally firm", \
        check_failure_is_the_firmer_direction, \
        rep(t, "is not the firmer direction", "is equally the firmer direction")
    yield "failure promoted to a refutation", \
        check_failure_is_the_firmer_direction, \
        rep(t, "still **not** is a refutation of Verkest et al",
               "is therefore a refutation of Verkest et al")


@pytest.mark.parametrize("name,check,text", list(_weakened()),
                         ids=lambda v: v if isinstance(v, str) else "")
def test_a_weakened_document_fails(name, check, text):
    assert text != _text(), f"mutation {name!r} changed nothing"
    with pytest.raises(AssertionError):
        check(text)
