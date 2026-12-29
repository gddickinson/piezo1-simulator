"""The docking instrument, held to answers known without it.

Docking is the one tool in this project that returns a confident number for any
input at all — an empty box, a box in the solvent, a box inside the protein
core. There is no error condition to notice, so every callable here is checked
against a case whose answer is known independently, and each check has an input
that makes it say no.

The load-bearing tests are the two negatives: that no resolved PIEZO ligand can
serve as a redocking case (with a reason per component, so "none qualify" is a
judgement and not an empty loop), and that `target_is_calibrated` says so. If a
PIEZO structure with a bound modulator is ever deposited and fetched, the second
of those fails and reopens the question, which is the point of deriving it from
the catalogue rather than writing it down.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis import docking, docking_calibration
from piezo1.analysis.docking import (DockingBox, Unavailable, box_for_pocket,
                                     heavy_atoms, ligand_sdf, parse_poses,
                                     prepare_ligand, rotatable_bonds,
                                     symmetric_rmsd, toolchain,
                                     toolchain_available)
from piezo1.analysis.docking_calibration import (ADMISSIBILITY, REDOCK_CASE,
                                                 UNREDOCKABLE, case_path,
                                                 redock, redockable,
                                                 target_is_calibrated)
from piezo1.parameters import PARAMETERS as _P


class _Pocket:
    """A cavity whose extent is known by arithmetic."""

    def __init__(self, centers, radii):
        self.centers = np.asarray(centers, dtype=float)
        self.radii = np.asarray(radii, dtype=float)
        self.index = 0

    @property
    def n_spheres(self):
        return len(self.radii)


# --------------------------------------------------------------------------
# the toolchain, and its refusal
# --------------------------------------------------------------------------

def test_the_toolchain_reports_what_is_installed():
    found = toolchain()
    assert isinstance(found, dict)
    for name, version in found.items():
        assert name in docking.TOOLS
        assert version, f"{name} reported an empty version"


def test_a_missing_tool_is_a_refusal_that_names_it(monkeypatch):
    """The calibration: with a tool planted absent, the refusal must say which.

    A refusal that did not name the tool would send a user looking in the wrong
    place, and `toolchain_available` returning None on a broken environment
    would let `dock` fail somewhere far less legible.
    """
    monkeypatch.setattr(docking, "toolchain", lambda: {"rdkit": "1.0"})
    refusal = toolchain_available()
    assert isinstance(refusal, Unavailable)
    assert "vina" in refusal.reason and "meeko" in refusal.reason
    assert not refusal, "a refusal must be falsy so `if result:` cannot pass"
    # And the null: a complete toolchain must NOT refuse.
    monkeypatch.setattr(docking, "toolchain",
                        lambda: {t: "1.0" for t in docking.TOOLS})
    assert toolchain_available() is None


# --------------------------------------------------------------------------
# the box
# --------------------------------------------------------------------------

def test_the_box_is_the_sphere_extent_plus_twice_the_padding():
    """Known by arithmetic: one sphere of radius 3 at the origin."""
    pad = float(_P.value("docking.box_padding"))
    box = box_for_pocket(_Pocket([[0.0, 0.0, 0.0]], [3.0]))
    assert box.centre == pytest.approx((0.0, 0.0, 0.0), abs=1e-9)
    for side in box.size:
        assert side == pytest.approx(6.0 + 2.0 * pad, abs=1e-9)


def test_the_box_grows_with_the_cavity_and_is_centred_on_it():
    small = box_for_pocket(_Pocket([[0.0, 0.0, 0.0]], [2.0]))
    large = box_for_pocket(_Pocket([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]],
                                   [2.0, 2.0]))
    assert large.size[0] > small.size[0]
    assert large.centre[0] == pytest.approx(5.0, abs=1e-9)
    # The axes are independent: a cavity extended in x must not widen z.
    assert large.size[2] == pytest.approx(small.size[2], abs=1e-9)


def test_the_box_arguments_are_what_vina_expects():
    args = DockingBox((1.0, 2.0, 3.0), (10.0, 11.0, 12.0)).as_args()
    assert args[args.index("--center_y") + 1] == "2.000"
    assert args[args.index("--size_z") + 1] == "12.00"


# --------------------------------------------------------------------------
# parsing and the RMSD
# --------------------------------------------------------------------------

_POSES = """MODEL 1
REMARK VINA RESULT:      -6.04      0.000      0.000
ATOM      1  N   LIG A   1       1.000   2.000   3.000  1.00  0.00     0.000 N
ATOM      2  H   LIG A   1       9.000   9.000   9.000  1.00  0.00     0.000 HD
ENDMDL
MODEL 2
REMARK VINA RESULT:      -5.10      2.606      3.658
ATOM      1  N   LIG A   1       4.000   5.000   6.000  1.00  0.00     0.000 N
ENDMDL
"""


def test_poses_carry_their_affinity_and_drop_hydrogens():
    poses = parse_poses(_POSES)
    assert [p.affinity for p in poses] == [-6.04, -5.10]
    # The HD row must be gone: a deposited entry has no hydrogens to compare
    # with, so an RMSD against one would be over mismatched atom sets.
    assert len(poses[0].xyz) == 1
    assert poses[0].xyz[0] == pytest.approx([1.0, 2.0, 3.0])


def test_rmsd_is_zero_for_identical_and_the_shift_for_a_translation():
    xyz = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    assert symmetric_rmsd(xyz, xyz) == pytest.approx(0.0, abs=1e-9)
    assert symmetric_rmsd(xyz, xyz + np.array([3.0, 4.0, 0.0])) == \
        pytest.approx(5.0, abs=1e-9)


def test_rmsd_is_blind_to_atom_order_and_refuses_a_mismatched_set():
    """The symmetry property, and the refusal.

    The deposited atom order need not match the docked one, and benzamidine's
    amidine nitrogens are interchangeable, so an order-sensitive RMSD would
    report a large error for a perfect pose. And comparing two different-sized
    sets must refuse rather than score whatever they have in common.
    """
    xyz = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    assert symmetric_rmsd(xyz, xyz[::-1]) == pytest.approx(0.0, abs=1e-9)
    assert symmetric_rmsd(xyz, xyz[:2]) is None


# --------------------------------------------------------------------------
# the ligands
# --------------------------------------------------------------------------

def test_an_absent_ligand_refuses_and_names_the_fetch():
    refusal = ligand_sdf("NotAModulator")
    assert isinstance(refusal, Unavailable)
    assert "piezo1.io.fetch" in refusal.reason


@pytest.mark.parametrize("key", ["Yoda1", "Jedi1"])
def test_every_curated_modulator_is_within_the_flexibility_ceiling(key):
    """The modulators are easy docking cases, which is why the lipids are not.

    Measured rather than assumed: if a modulator were beyond the ceiling, the
    refusal `UNREDOCKABLE` applies to the lipids would apply to it too.
    """
    sdf = ligand_sdf(key)
    if isinstance(sdf, Unavailable):
        pytest.skip(f"{sdf.reason}")
    ceiling = int(_P.value("docking.max_rotatable_bonds"))
    torsions = rotatable_bonds(sdf)
    assert torsions is not None and torsions <= ceiling
    assert 10 <= heavy_atoms(sdf) <= 40


def test_a_ligand_beyond_the_flexibility_ceiling_is_refused(tmp_path):
    """The guard that stops a phospholipid producing a confident number.

    Vina will dock a 25-torsion lipid and return a plausible affinity that
    reports the search's failure to converge rather than the site. Driven with
    the ceiling dropped below Yoda1's own torsion count, so the refusal is
    demonstrated rather than assumed -- and with the null beside it, since a
    guard that refused everything would pass the first half alone.
    """
    sdf = ligand_sdf("Yoda1")
    if isinstance(sdf, Unavailable):
        pytest.skip(sdf.reason)
    torsions = rotatable_bonds(sdf)
    refusal = prepare_ligand(sdf, tmp_path / "x.pdbqt", ceiling=torsions - 1)
    assert isinstance(refusal, Unavailable)
    assert str(torsions) in refusal.reason and "ceiling" in refusal.reason
    # The null: at the real ceiling the same ligand must prepare.
    assert not isinstance(prepare_ligand(sdf, tmp_path / "y.pdbqt"), Unavailable)


def test_a_prepared_ligand_declares_its_torsions(tmp_path):
    sdf = ligand_sdf("Yoda1")
    if isinstance(sdf, Unavailable):
        pytest.skip(sdf.reason)
    out = prepare_ligand(sdf, tmp_path / "ligand.pdbqt")
    if isinstance(out, Unavailable):
        pytest.skip(out.reason)
    text = out.read_text()
    assert "ROOT" in text and "TORSDOF" in text
    assert any(line.startswith("ATOM") for line in text.splitlines())


# --------------------------------------------------------------------------
# the two negatives this module exists for
# --------------------------------------------------------------------------

def test_no_resolved_piezo_ligand_can_serve_as_a_redocking_case():
    """Every resolved component refused, each with a stated reason.

    "None qualify" must be a judgement about real components rather than an
    empty loop, so the inventory has to find some, and every one it finds must
    carry a reason — an unrecognised component says explicitly that it was
    not assessed rather than quietly counting as refused.
    """
    verdicts = redockable()
    if not verdicts:
        pytest.skip("no structures with resolved ligands downloaded")
    assert len(verdicts) >= 4, "the catalogue resolves more components than this"
    for verdict in verdicts:
        assert not verdict.redockable
        assert verdict.code in UNREDOCKABLE, \
            f"{verdict.code} has no recorded judgement"
        assert len(verdict.why_not) > 40, \
            f"{verdict.code}'s reason is too short to be one"
        assert verdict.entries, f"{verdict.code} names no entry"
        assert verdict.heavy_atoms_per_copy > 0


def test_the_lipids_are_refused_for_flexibility_and_the_glycan_for_chemistry():
    """The reasons must be the right reasons, not one reason applied to all."""
    reasons = {c: why for c, (_, why) in UNREDOCKABLE.items()}
    for lipid in ("PLX", "PEE", "P5S", "L9Q"):
        assert "ceiling" in reasons[lipid] or "flexibility" in reasons[lipid]
    assert "covalent" in reasons["NAG"]
    assert "featureless" in reasons["D12"] or "pharmacophore" in reasons["D12"]


def test_the_target_is_not_calibrated_and_the_reason_names_what_is_missing():
    calibrated, why = target_is_calibrated()
    assert calibrated is False
    assert "no PIEZO structure anywhere resolves a bound" in why
    assert "redockable non-covalent ligand" in why


def test_admissibility_records_one_condition_met_and_two_not():
    """The verdict is data, so it cannot drift from the conditions."""
    met = [row for row in ADMISSIBILITY if row[1] == "met"]
    unmet = [row for row in ADMISSIBILITY if row[1] == "not met"]
    assert len(met) == 1 and len(unmet) == 2
    assert "0.37" in met[0][2]
    for row in ADMISSIBILITY:
        assert len(row[2]) > 20, f"{row[0]} states no evidence"


# --------------------------------------------------------------------------
# the redock itself
# --------------------------------------------------------------------------

def test_an_absent_validation_case_refuses_rather_than_returning_a_path(
        monkeypatch, tmp_path):
    monkeypatch.setattr(docking_calibration, "REF_DIR", tmp_path)
    refusal = case_path(download=False)
    assert isinstance(refusal, Unavailable)
    assert REDOCK_CASE["entry"] in refusal.reason


def test_the_setup_reproduces_a_deposited_pose():
    """The calibration that lets any docking number here be reported at all.

    Benzamidine is rebuilt from its chemistry and embedded afresh, so the
    search starts from a conformer carrying none of the answer; it must land
    on the deposited pose inside the registered limit. A setup that cannot do
    this on the conventional validation case cannot be believed on PIEZO1.
    """
    if toolchain_available() is not None:
        pytest.skip("docking toolchain not installed")
    if isinstance(case_path(download=False), Unavailable):
        pytest.skip("3PTB not downloaded; see docs/RESULT_DOCKING.md")
    result = redock()
    if isinstance(result, Unavailable):
        pytest.skip(result.reason)
    assert result.n_reference_atoms == result.n_pose_atoms == 9
    assert result.reproduced, result.summary()
    # Pinned: this is the number the documents and the parameter note quote.
    assert result.rmsd < 1.0, result.summary()
    assert result.affinity < -4.0, "an implausibly weak score for a real site"
