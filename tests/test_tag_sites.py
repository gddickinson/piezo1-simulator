"""The tag planner, held to answers the coordinates give independently.

A planner that returns a plausible envelope for any residue is worth nothing:
the numbers have to be the ones the structure already contains. So every
geometric quantity here is re-derived from the coordinates by a different
route and the two are required to agree, and every verdict is driven to both
of its answers — a site with room and a site without, a residue the entry
models and one it does not.

The two known answers the geometry is pinned to:

* **Distance to the pore axis** must equal ``hypot(x, y)`` in the canonical
  frame, which puts the three-fold axis on z through the origin by
  construction. The planner reaches it through ``detect_c3_axis`` instead, so
  the two agreeing is a real check of both.
* **The mid-plane sign** must put the extracellular cap above the plane and
  the cytosolic C-terminal domain below it. Human 2210 comes out +30 A and
  human 2456 −33 A on 7WLT; R2456 sits in the CTD on the inner-leaflet side
  of the pore, which is where this project's own documents place it. Flipping
  the orientation — the trap the detected axis sign sets, documented in
  ``structure.fusion`` — fails this.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis.f1715_coverage import locate_residue
from piezo1.analysis.tag_sites import (PLACEMENT_IS_A_MODEL, SiteInState,
                                       SitePlan, TagBody, available_states,
                                       framed_entry, plan_tag_site,
                                       site_in_state, tag_body)
from piezo1.parameters import PARAMETERS as _P
from piezo1.structure.protomers import well_resolved_chains

#: Human numbers used throughout. 2456 is the variant the project's documents
#: are written about and sits in the cytosolic CTD; 2210 is in the
#: extracellular cap; 1300 is on the blade surface, 81 A off the axis.
CYTOSOLIC, CAP, BLADE = 2456, 2210, 1300


def _entry(name: str = "7WLT"):
    if name not in available_states([name]):
        pytest.skip(f"{name}.cif not downloaded — run python -m piezo1.io.fetch")
    return framed_entry(name)


@pytest.fixture(scope="module")
def curved():
    return _entry("7WLT")


@pytest.fixture(scope="module")
def cytosolic_site():
    _entry("7WLT")
    return site_in_state("7WLT", CYTOSOLIC)


# ----------------------------------------------------- the geometry, pinned


def test_the_distance_to_the_axis_is_the_radius_in_the_canonical_frame(
        curved, cytosolic_site):
    """Re-derived from the frame, not from the axis detector the planner used."""
    chain = well_resolved_chains(curved)[0]
    number = locate_residue(curved, CYTOSOLIC)
    mask = (curved.mask_ca() & ~curved.hetero & (curved.chain == chain)
            & (curved.res_seq == number))
    x, y, _ = curved.xyz[mask][0]
    assert cytosolic_site.distance_to_axis == pytest.approx(
        float(np.hypot(x, y)), abs=0.5)


def test_the_midplane_sign_puts_the_cap_above_and_the_ctd_below():
    """Extracellular is positive. A flipped normal makes both signs wrong."""
    _entry("7WLT")
    cap = site_in_state("7WLT", CAP)
    ctd = site_in_state("7WLT", CYTOSOLIC)
    assert cap.resolved and ctd.resolved
    assert cap.distance_to_midplane > 0.0, cap.summary()
    assert ctd.distance_to_midplane < 0.0, ctd.summary()
    # Neither is inside the bilayer: the cap is 30 A above the plane and the
    # CTD 33 A below it, against a half-bilayer of 18 A.
    assert not cap.in_the_bilayer and not ctd.in_the_bilayer
    assert ctd.bilayer_half_thickness == pytest.approx(
        0.5 * _P.value("membrane.thickness") * 10.0)


def test_the_accessibility_is_lower_in_the_trimer_than_for_the_residue_alone(
        curved, cytosolic_site):
    """A residue measured alone has nothing to bury it; the assembled trimer
    does. The planner measures the trimer, which is what a tag at a protomer
    interface needs, and this is the direction that proves it."""
    from piezo1.analysis.features import MAX_ASA
    from piezo1.analysis.measure import sasa

    chain = well_resolved_chains(curved)[0]
    number = locate_residue(curved, CYTOSOLIC)
    alone = (curved.mask_protein() & ~curved.hetero
             & (curved.chain == chain) & (curved.res_seq == number))
    result = sasa(curved, mask=alone)
    name = str(curved.res_name[alone][0])
    isolated = float(result.residue.sum()) / MAX_ASA[name]
    assert isolated > cytosolic_site.relative_sasa
    assert 0.0 <= cytosolic_site.relative_sasa <= 1.2


# ------------------------------------------------- room, and the lack of it


def test_a_blade_surface_site_has_far_more_room_than_a_buried_cytosolic_one(
        cytosolic_site):
    _entry("7WLT")
    blade = site_in_state("7WLT", BLADE)
    assert blade.accessible_positions > cytosolic_site.accessible_positions
    assert blade.accessible_volume > cytosolic_site.accessible_volume
    assert blade.distance_to_axis > cytosolic_site.distance_to_axis


def test_a_larger_tag_has_less_room_at_the_same_site():
    """Monotone by construction, and the check that the radius is used at all."""
    _entry("7WLT")
    small = site_in_state("7WLT", CYTOSOLIC,
                          tag=TagBody(radius_of_gyration=5.0,
                                      anchor_to_centre=19.93))
    large = site_in_state("7WLT", CYTOSOLIC,
                          tag=TagBody(radius_of_gyration=30.0,
                                      anchor_to_centre=19.93))
    assert small.accessible_positions > large.accessible_positions


def test_a_buried_site_can_still_show_an_envelope_and_the_summary_says_so():
    """The limitation stated rather than hidden: only the tag body is
    clash-tested, not the tether's path out of the protein. Human 2210 is 1 %
    exposed on 7WLT and still has thousands of positions, because the tether
    reaches 55 A. The summary has to name that."""
    _entry("7WLT")
    cap = site_in_state("7WLT", CAP)
    assert not cap.exposed
    assert cap.accessible_positions > 0
    assert "BURIED" in cap.summary()


def test_a_short_linker_leaves_the_tag_no_position_at_all():
    """The verdict can say no. With no linker the tag's own centre has to sit
    19.9 A from the C-alpha and inside the protein, and nothing fits."""
    _entry("7WLT")
    state = site_in_state("7WLT", CYTOSOLIC, linker_residues=0)
    assert state.resolved
    assert state.accessible_positions == 0
    assert not state.has_room


# ------------------------------------------------- resolved, or in a gap


def test_a_residue_before_the_modelled_region_is_named_as_such(curved):
    state = site_in_state("7WLT", 782)
    assert not state.resolved
    assert "before the first modelled residue" in state.gap_kind
    assert np.isnan(state.relative_sasa)
    assert "NOT MODELLED" in state.summary()


def test_a_residue_inside_an_internal_gap_reports_the_gap_and_its_length(curved):
    """Found from the coordinates rather than hard-coded, so the test does not
    depend on which stretches one entry happens to leave out."""
    from piezo1.core.sequence import mouse_to_human

    chain = well_resolved_chains(curved)[0]
    modelled = np.unique(curved.res_seq[
        curved.mask_ca() & ~curved.hetero & (curved.chain == chain)])
    inside = None
    for low, high in zip(modelled[:-1], modelled[1:]):
        if high - low < 2:
            continue
        human = mouse_to_human(int(low) + 1)
        if human is not None:
            inside = (int(low), int(high), int(human))
            break
    if inside is None:
        pytest.skip("this entry has no internal gap with a human equivalent")
    low, high, human = inside
    state = site_in_state("7WLT", human)
    assert not state.resolved
    assert state.gap_before == low and state.gap_after == high
    assert state.gap_length == high - low - 1
    assert "inside a gap" in state.gap_kind


# --------------------------------------------------------- the whole plan


def test_the_plan_covers_every_downloaded_state_and_names_each_one():
    plan = plan_tag_site(CYTOSOLIC)
    entries = [s.entry for s in plan.states]
    assert entries == available_states()
    assert len(entries) >= 2, "fewer than two states downloaded; nothing to compare"
    assert {s.state for s in plan.states} >= {"curved", "flattened"}
    for state in plan.measured:
        assert state.numbering in ("human", "mouse")


def test_the_plan_reports_a_range_across_states_and_says_placement_is_a_model():
    plan = plan_tag_site(CYTOSOLIC)
    low, high = plan.volume_range()
    assert 0.0 <= low <= high
    assert "PLACEMENT IS A MODEL" in plan.summary()
    assert "PLACEMENT IS A MODEL" in plan.meta["note"]
    assert plan.linker_residues == int(_P.value("fusion.linker_residues"))


def test_surviving_gating_needs_room_in_every_state_and_is_not_a_default():
    """Pure logic, driven to all three answers: room everywhere, room nowhere,
    and nothing measured. An unanswered question must not read as a pass."""
    room = SiteInState(entry="A", state="curved", resolved=True,
                       accessible_positions=10)
    none = SiteInState(entry="B", state="flattened", resolved=True,
                       accessible_positions=0)
    gap = SiteInState(entry="C", state="intermediate", resolved=False)
    assert SitePlan(residue=1, states=[room, room]).survives_gating() is True
    assert SitePlan(residue=1, states=[room, none]).survives_gating() is False
    assert SitePlan(residue=1, states=[gap]).survives_gating() is False
    assert SitePlan(residue=1, states=[]).survives_gating() is False


def test_the_default_tag_is_the_one_measured_from_6u32():
    """The registry default and the coordinates must not disagree: both are
    the same measurement of the same fold."""
    body = tag_body()
    assert body.radius_of_gyration == pytest.approx(
        _P.value("tagplan.tag_radius_of_gyration"), abs=0.05)
    assert body.anchor_to_centre == pytest.approx(
        _P.value("tagplan.tag_anchor_to_centre"), abs=0.05)
    assert "radius of gyration" in body.summary()


def test_the_row_carries_every_number_the_report_quotes(cytosolic_site):
    row = cytosolic_site.row()
    for key in ("relative_sasa", "distance_to_midplane_A",
                "distance_to_pore_axis_A", "accessible_volume_nm3",
                "occluded_fraction", "room_for_the_tag", "not_modelled_because"):
        assert key in row
    assert row["entry"] == "7WLT" and row["state"] == "curved"


def test_the_model_caveat_names_the_untested_tether_path():
    assert "tether" in PLACEMENT_IS_A_MODEL
    assert "BURIED" in PLACEMENT_IS_A_MODEL
