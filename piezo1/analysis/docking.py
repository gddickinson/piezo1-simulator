"""Docking, and the machinery for refusing to report one.

AutoDock Vina, RDKit and Meeko are installed; this is the thin, auditable layer
between them and the project. Everything here produces an *input* or parses an
*output*. Nothing here decides that a score means something — that is
:mod:`docking_calibration`'s job, and it is a job this project takes seriously
because a docking score is the easiest number in structural biology to produce
and among the hardest to earn.

Three things the module is shaped around.

**The toolchain may be absent.** :func:`toolchain` reports what is present and
what version, and every entry point refuses with that report rather than
raising something a caller might mistake for a scientific result.

**The ligands come from the project's own fetch.** `python -m piezo1.io.fetch`
downloads a 3-D SDF per curated modulator from PubChem, verified against its
InChIKey. Docking those is reproducible; docking a SMILES string typed into a
module is not, and the string would be a chemistry claim with no provenance.

**A box is a claim about where to look.** :func:`box_for_pocket` derives it
from a cavity's own alpha spheres plus a registered padding, so the search
volume is a property of the detector's output rather than a number chosen by
hand around a hoped-for answer.

What this module cannot do, and says so: there is no PIEZO structure anywhere
with a bound small-molecule modulator, so nothing here can be checked against
an observed pose of a modulator in this protein. See
:mod:`docking_calibration` for what that costs.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

import numpy as np

from ..config import REF_DIR
from ..core.structure import Structure
from ..parameters import PARAMETERS as _P

__all__ = ["DockingBox", "DockingPose", "DockingRun", "Unavailable",
           "toolchain", "toolchain_available", "box_for_pocket",
           "prepare_receptor", "prepare_ligand", "dock", "ligand_sdf",
           "rotatable_bonds", "heavy_atoms", "parse_poses",
           "symmetric_rmsd", "TOOLS"]

#: What a docking run needs. Checked rather than assumed: a missing tool must
#: produce a stated refusal, not a traceback a caller could read as a result.
TOOLS = ("vina", "rdkit", "meeko")


@dataclass(frozen=True)
class Unavailable:
    """A refusal. Returned, never raised, so a caller must look at it."""

    reason: str

    def __bool__(self) -> bool:            # `if result:` reads as "it worked"
        return False


@dataclass(frozen=True)
class DockingBox:
    """Where the search happens, in Angstrom."""

    centre: tuple[float, float, float]
    size: tuple[float, float, float]

    def as_args(self) -> list[str]:
        cx, cy, cz = self.centre
        sx, sy, sz = self.size
        return ["--center_x", f"{cx:.3f}", "--center_y", f"{cy:.3f}",
                "--center_z", f"{cz:.3f}", "--size_x", f"{sx:.2f}",
                "--size_y", f"{sy:.2f}", "--size_z", f"{sz:.2f}"]


@dataclass(frozen=True)
class DockingPose:
    """One pose: its affinity and its heavy-atom coordinates."""

    affinity: float                        # kcal/mol, Vina's own scale
    xyz: np.ndarray                        # (n, 3) heavy atoms only


@dataclass
class DockingRun:
    """Everything one Vina call produced, with how it was produced."""

    poses: list[DockingPose] = field(default_factory=list)
    box: DockingBox | None = None
    exhaustiveness: int = 0
    seed: int = 0
    #: Vina's own stdout, kept so a surprising score can be checked.
    log: str = ""

    @property
    def best(self) -> float | None:
        return self.poses[0].affinity if self.poses else None


# --------------------------------------------------------------------------
# the toolchain
# --------------------------------------------------------------------------

def toolchain() -> dict:
    """What is installed, by name and version. Never raises."""
    found: dict = {}
    binary = shutil.which("vina")
    if binary:
        try:
            out = subprocess.run([binary, "--version"], capture_output=True,
                                 text=True, timeout=30).stdout
            match = re.search(r"v?(\d+\.\d+\.\d+)", out)
            found["vina"] = match.group(1) if match else out.strip()[:40]
        except Exception as exc:                        # pragma: no cover
            found["vina"] = f"present but would not run: {exc}"
    for name in ("rdkit", "meeko"):
        try:
            module = __import__(name)
            found[name] = getattr(module, "__version__", "unknown")
        except Exception:
            pass
    return found


def toolchain_available() -> Unavailable | None:
    """``None`` when docking can run, else the refusal naming what is absent."""
    found = toolchain()
    missing = [t for t in TOOLS if t not in found]
    if missing:
        return Unavailable(
            "docking needs " + ", ".join(missing) + " and this environment "
            "has " + (", ".join(f"{k} {v}" for k, v in sorted(found.items()))
                      or "none of the three"))
    return None


# --------------------------------------------------------------------------
# inputs
# --------------------------------------------------------------------------

def box_for_pocket(pocket, padding: float | None = None) -> DockingBox:
    """The search box around one detected cavity.

    Derived from the cavity's own alpha spheres rather than chosen by hand: a
    box placed by eye around a hoped-for answer is how a docking study decides
    its own result. The padding is registered, and it is not optional — a box
    tight to the spheres cannot hold a ligand bigger than the cavity the
    detector happened to draw, which would make every score a statement about
    the detector's probe radius.
    """
    pad = _P.value("docking.box_padding") if padding is None else padding
    centres = np.asarray(pocket.centers, dtype=float)
    radii = np.asarray(pocket.radii, dtype=float).reshape(-1, 1)
    low = (centres - radii).min(axis=0)
    high = (centres + radii).max(axis=0)
    centre = (low + high) / 2.0
    size = (high - low) + 2.0 * float(pad)
    return DockingBox(tuple(float(c) for c in centre),
                      tuple(float(s) for s in size))


def ligand_sdf(key: str, three_d: bool = True) -> Path | Unavailable:
    """The downloaded PubChem SDF for a curated modulator.

    Not a SMILES string written into this module: the fetch verifies each
    download against the record's InChIKey, so the molecule docked is the
    molecule the registry describes.
    """
    directory = REF_DIR / "ligands"
    suffix = "_3d.sdf" if three_d else "_2d.sdf"
    matches = sorted(directory.glob(f"{key}_CID*{suffix}"))
    if not matches:
        return Unavailable(
            f"no {'3-D' if three_d else '2-D'} SDF for {key} in "
            f"{directory}; run `python -m piezo1.io.fetch`")
    return matches[0]


def _read_sdf(path: Path):
    from rdkit import Chem

    supplier = Chem.SDMolSupplier(str(path), removeHs=False)
    for mol in supplier:
        if mol is not None:
            return mol
    return None


def heavy_atoms(path: Path) -> int | None:
    mol = _read_sdf(path)
    return None if mol is None else int(mol.GetNumHeavyAtoms())


def rotatable_bonds(path: Path) -> int | None:
    """Rotatable bonds, the quantity that decides whether Vina may be believed."""
    from rdkit.Chem import Descriptors

    mol = _read_sdf(path)
    return None if mol is None else int(Descriptors.NumRotatableBonds(mol))


def prepare_ligand(path: Path, out: Path,
                   ceiling: int | None = None) -> Path | Unavailable:
    """SDF -> PDBQT through Meeko, hydrogens added.

    **Refuses a ligand beyond the registered flexibility ceiling.** Vina will
    happily dock a 25-torsion phospholipid and return a confident number that
    reports the search's failure to converge rather than the site; refusing
    here is what stops that number being produced at all. The ceiling is
    resolved at call time so an override takes effect on the next call.
    """
    from meeko import MoleculePreparation, PDBQTWriterLegacy
    from rdkit import Chem

    mol = _read_sdf(path)
    if mol is None:
        return Unavailable(f"RDKit could not read {path.name}")
    limit = int(_P.value("docking.max_rotatable_bonds")
                if ceiling is None else ceiling)
    torsions = rotatable_bonds(path)
    if torsions is not None and torsions > limit:
        return Unavailable(
            f"{path.name} has {torsions} rotatable bonds, beyond the "
            f"flexibility ceiling of {limit}: a docked pose would report the "
            f"search's failure to converge rather than the site")
    mol = Chem.AddHs(mol, addCoords=True)
    setups = MoleculePreparation().prepare(mol)
    if not setups:
        return Unavailable(f"Meeko produced no setup for {path.name}")
    text, ok, err = PDBQTWriterLegacy.write_string(setups[0])
    if not ok:
        return Unavailable(f"Meeko refused {path.name}: {err}")
    out.write_text(text)
    return out


def prepare_receptor(structure: Structure, out_dir: Path,
                     box: DockingBox) -> Path | Unavailable:
    """A rigid receptor PDBQT from the protein atoms of a structure.

    Ligands, waters and every other heteroatom are dropped: a resolved lipid
    sitting in the cavity being searched would occlude it, which is the same
    reason the pocket detector excludes them before detection.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    pdb = out_dir / "receptor.pdb"
    structure.subset(structure.mask_protein(), name="receptor").to_pdb(pdb)
    cx, cy, cz = box.centre
    sx, sy, sz = box.size
    done = subprocess.run(
        ["mk_prepare_receptor.py", "-i", str(pdb), "-o", str(out_dir / "receptor"),
         "-p", "--box_center", f"{cx:.3f}", f"{cy:.3f}", f"{cz:.3f}",
         "--box_size", f"{sx:.2f}", f"{sy:.2f}", f"{sz:.2f}",
         "--allow_bad_res"],
        capture_output=True, text=True)
    target = out_dir / "receptor.pdbqt"
    if not target.exists():
        return Unavailable(
            "receptor preparation produced no PDBQT: "
            + (done.stderr or done.stdout or "no output").strip()[-300:])
    return target


# --------------------------------------------------------------------------
# the run
# --------------------------------------------------------------------------

def dock(receptor: Path, ligand: Path, box: DockingBox,
         exhaustiveness: int | None = None, seed: int | None = None,
         timeout: float = 1800.0) -> DockingRun | Unavailable:
    """One Vina run. Returns the poses, or a refusal naming what went wrong."""
    refusal = toolchain_available()
    if refusal is not None:
        return refusal
    ex = int(_P.value("docking.exhaustiveness")
             if exhaustiveness is None else exhaustiveness)
    sd = int(_P.value("docking.seed") if seed is None else seed)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "poses.pdbqt"
        done = subprocess.run(
            ["vina", "--receptor", str(receptor), "--ligand", str(ligand),
             *box.as_args(), "--exhaustiveness", str(ex), "--seed", str(sd),
             "--out", str(out)],
            capture_output=True, text=True, timeout=timeout)
        if not out.exists():
            return Unavailable(
                "vina produced no poses: "
                + (done.stderr or done.stdout or "no output").strip()[-300:])
        poses = parse_poses(out.read_text())
    return DockingRun(poses=poses, box=box, exhaustiveness=ex, seed=sd,
                      log=done.stdout)


def parse_poses(text: str) -> list[DockingPose]:
    """Heavy-atom coordinates and affinity per MODEL of a Vina PDBQT.

    Hydrogens are dropped here rather than by the caller: an RMSD against a
    deposited pose is a heavy-atom RMSD, because deposited entries have no
    hydrogens to compare with.
    """
    poses: list[DockingPose] = []
    affinity: float | None = None
    xyz: list[list[float]] = []
    for line in text.splitlines():
        if line.startswith("MODEL"):
            affinity, xyz = None, []
        elif line.startswith("REMARK VINA RESULT"):
            affinity = float(line.split()[3])
        elif line.startswith(("ATOM", "HETATM")):
            if line[77:79].strip() in ("H", "HD"):
                continue
            xyz.append([float(line[30:38]), float(line[38:46]),
                        float(line[46:54])])
        elif line.startswith("ENDMDL") and affinity is not None:
            poses.append(DockingPose(affinity, np.asarray(xyz, dtype=float)))
    return poses


def symmetric_rmsd(reference: np.ndarray, pose: np.ndarray) -> float | None:
    """Best-assignment heavy-atom RMSD.

    A naive atom-order RMSD overstates the error for any symmetric ligand —
    benzamidine's two amidine nitrogens and its ring two-fold are both
    interchangeable, and the deposited atom order need not match the docked
    one at all. Returns ``None`` when the two are not the same size, rather
    than comparing whatever they have in common.
    """
    from scipy.optimize import linear_sum_assignment

    reference = np.asarray(reference, dtype=float)
    pose = np.asarray(pose, dtype=float)
    if reference.shape != pose.shape or reference.ndim != 2:
        return None
    cost = np.linalg.norm(reference[:, None, :] - pose[None, :, :], axis=-1)
    # The assignment is exact and polynomial; the brute-force permutation it
    # replaces was only tractable because the calibration ligand has nine
    # atoms, and a module that could only handle nine would be a trap.
    rows, cols = linear_sum_assignment(cost ** 2)
    return float(np.sqrt((cost[rows, cols] ** 2).mean()))
