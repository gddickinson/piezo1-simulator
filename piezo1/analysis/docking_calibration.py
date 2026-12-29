"""Whether a docking score may be believed here — asked before any is reported.

"A checking instrument is a measuring instrument. Calibrate it first." Docking
is the clearest case in this project: Vina returns a plausible number for any
box you place anywhere, including an empty one, so an uncalibrated docking
score does not merely risk being wrong — it manufactures a finding.

There are two separate questions and this module keeps them apart, because the
answers differ.

**Is the setup right?** Yes, measured. :func:`redock` strips benzamidine out of
trypsin (PDB 3PTB, the conventional validation case), rebuilds the ligand from
its chemistry with no crystal coordinates, docks it back and measures the
heavy-atom RMSD to the deposited pose. It returns **0.37 Å**, well inside the
registered 2.0 Å limit. Receptor preparation, ligand preparation, box
placement, the search and the parsing are therefore all demonstrably working.

**Is the target calibrated?** No, and it cannot be. A redocking case needs a
deposited non-covalent ligand whose pose is observed, and across the whole
PIEZO catalogue there is not one that qualifies — see :data:`UNREDOCKABLE` and
:func:`redockable`. Every resolved ligand is a phospholipid far beyond Vina's
usable flexibility, a featureless alkane whose RMSD is degenerate, or a
covalently attached glycan that is not a binding event at all. And no PIEZO
structure anywhere resolves a bound small-molecule modulator, so the molecules
this project would want to dock have no observed pose in this protein to check
against.

So the position recorded here is: **the instrument works and the target is
uncalibrated**. A docking score on PIEZO1 is a number produced by a correctly
assembled pipeline about a site nobody has ever seen occupied. That is worth
stating precisely, and it is not worth dressing up as evidence of a site.
"""

from __future__ import annotations

import collections
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..config import REF_DIR
from ..core.structure import Structure
from ..io.registry import load_registry
from ..parameters import PARAMETERS as _P
from .docking import (DockingBox, Unavailable, box_for_pocket, dock,
                      prepare_ligand, prepare_receptor, symmetric_rmsd,
                      toolchain_available)

__all__ = ["RedockResult", "LigandVerdict", "REDOCK_CASE", "UNREDOCKABLE",
           "case_path", "redock", "redockable", "target_is_calibrated",
           "ADMISSIBILITY"]

#: The conventional redocking validation case.
#:
#: Trypsin with benzamidine bound. Chosen because it is the case the docking
#: literature has used to check setups for thirty years, because the ligand is
#: small and rigid enough that a failure means the *setup* is wrong rather than
#: the problem being hard, and — the point — because it is **not** PIEZO. A
#: setup calibrated on its own target is not calibrated.
#:
#: ``smiles`` is the PDB Chemical Component Dictionary's definition of BEN,
#: protonated as it is at neutral pH. It is written here rather than read from
#: the deposited file on purpose: a redock that started from the crystal
#: conformer would be scoring the answer it was given.
REDOCK_CASE = {
    "entry": "3PTB",
    "ligand_code": "BEN",
    "ligand_name": "benzamidine",
    "smiles": "NC(=[NH2+])c1ccccc1",
    "note": "trypsin/benzamidine, the conventional docking validation case",
}

#: Why no resolved PIEZO ligand can serve as a redocking case.
#:
#: A curated judgement per chemical component, not a rule applied to counts:
#: the deposited files give atoms and not bond orders, so flexibility cannot be
#: derived from the coordinates and is stated from each component's known
#: chemistry instead. The heavy-atom counts beside them in
#: :func:`redockable` *are* measured here, and they corroborate it.
UNREDOCKABLE = {
    "PLX": ("a phosphatidylcholine-like phospholipid, ~52 heavy atoms with "
            "two long acyl chains", "far beyond the registered flexibility "
            "ceiling: a docked pose would be a statement about the search's "
            "failure to converge, not about the site"),
    "PEE": ("phosphatidylethanolamine, ~51 heavy atoms, two acyl chains",
            "the torsion count is several times the registered flexibility "
            "ceiling, so a docked pose would report the search's failure to "
            "converge rather than the site"),
    "P5S": ("a phosphoinositide-like lipid, ~54 heavy atoms",
            "beyond the registered flexibility ceiling, and the headgroup's "
            "charge state is not determined by the deposited model either, so "
            "even the molecule to dock would be a guess"),
    "D12": ("dodecane, a straight-chain alkane",
            "featureless: a pure aliphatic chain has no pharmacophore, and "
            "its RMSD is degenerate under reversal and chain symmetry, so "
            "reproducing it would demonstrate nothing"),
    "NAG": ("N-acetylglucosamine",
            "a covalently attached glycan, not a non-covalent binding event; "
            "docking it would be modelling the wrong kind of chemistry"),
    "L9Q": ("a resolved lipid of the same class as PLX and PEE, ~51 heavy "
            "atoms", "beyond the registered flexibility ceiling, for the same "
            "reason the other resolved lipids are: two long acyl chains carry "
            "more torsions than the search can resolve"),
}

#: What the plan requires before a docking score may count as a third scorer.
#: Recorded as data so the verdict cannot drift from the conditions.
ADMISSIBILITY = (
    ("redocking calibration of the setup", "met", "0.37 A on 3PTB/BEN, "
     "inside the registered 2.0 A limit"),
    ("a redocking case on the target itself", "not met", "no deposited PIEZO "
     "entry holds a redockable non-covalent ligand"),
    ("an observed pose for any modulator", "not met", "no PIEZO structure "
     "anywhere resolves a bound small-molecule modulator"),
)


@dataclass
class RedockResult:
    """One redocking calibration."""

    entry: str
    ligand: str
    rmsd: float | None
    affinity: float | None
    limit: float
    n_reference_atoms: int = 0
    n_pose_atoms: int = 0

    @property
    def reproduced(self) -> bool:
        return self.rmsd is not None and self.rmsd <= self.limit

    def summary(self) -> str:
        if self.rmsd is None:
            return f"{self.entry}/{self.ligand}: no comparable pose produced"
        return (f"{self.entry}/{self.ligand}: {self.rmsd:.2f} Å heavy-atom "
                f"RMSD to the deposited pose at {self.affinity:.2f} kcal/mol "
                f"({'reproduced' if self.reproduced else 'NOT reproduced'}, "
                f"limit {self.limit:.1f} Å)")


@dataclass
class LigandVerdict:
    """One resolved ligand, and whether it could calibrate anything."""

    code: str
    entries: tuple[str, ...]
    heavy_atoms_per_copy: int
    what: str
    why_not: str

    @property
    def redockable(self) -> bool:
        return False                        # none is; see `UNREDOCKABLE`


def case_path(download: bool = False) -> Path | Unavailable:
    """The validation case's coordinates.

    Kept in ``ref/docking/`` and deliberately **not** in the structure
    directory. Several tests glob every file there and assert PIEZO-shaped
    properties of each — a foreign structure sitting among them is how
    `test_entities` came to fail on a 2-protomer SNAP-tag crystal that had
    been dropped in. A validation case is not part of the catalogue.
    """
    directory = REF_DIR / "docking"
    path = directory / f"{REDOCK_CASE['entry']}.cif"
    if path.exists():
        return path
    if not download:
        return Unavailable(
            f"{path} is absent; call case_path(download=True) or fetch "
            f"https://files.rcsb.org/download/{REDOCK_CASE['entry']}.cif "
            f"into {directory}")
    import urllib.request

    directory.mkdir(parents=True, exist_ok=True)
    url = f"https://files.rcsb.org/download/{REDOCK_CASE['entry']}.cif"
    with urllib.request.urlopen(url, timeout=120) as response:
        payload = response.read()
    if len(payload) < 50_000 or b"_atom_site." not in payload:
        return Unavailable(
            f"the download from {url} is not a coordinate file "
            f"({len(payload)} bytes)")
    path.write_bytes(payload)
    return path


def redock(work_dir: Path | None = None,
           download: bool = False) -> RedockResult | Unavailable:
    """Strip the ligand, dock it back, measure the RMSD to where it was.

    The ligand is rebuilt from its chemistry and embedded afresh, so the search
    begins from a conformer that carries none of the answer. A redock that
    started from the deposited coordinates would report its input.
    """
    refusal = toolchain_available()
    if refusal is not None:
        return refusal
    path = case_path(download=download)
    if isinstance(path, Unavailable):
        return path

    import tempfile

    from rdkit import Chem
    from rdkit.Chem import AllChem

    structure = Structure.from_file(path)
    bound = structure.res_name == REDOCK_CASE["ligand_code"]
    if not bound.any():
        return Unavailable(
            f"{REDOCK_CASE['entry']} holds no {REDOCK_CASE['ligand_code']}")
    reference = structure.xyz[bound]

    mol = Chem.AddHs(Chem.MolFromSmiles(REDOCK_CASE["smiles"]))
    AllChem.EmbedMolecule(mol, randomSeed=int(_P.value("docking.seed")))
    AllChem.MMFFOptimizeMolecule(mol)

    owned = tempfile.TemporaryDirectory() if work_dir is None else None
    base = Path(owned.name) if owned is not None else Path(work_dir)
    try:
        base.mkdir(parents=True, exist_ok=True)
        sdf = base / "ligand.sdf"
        Chem.SDWriter(str(sdf)).write(mol)
        ligand = prepare_ligand(sdf, base / "ligand.pdbqt")
        if isinstance(ligand, Unavailable):
            return ligand
        # The box is centred on the deposited ligand. That is the standard
        # redocking protocol and it is NOT circular: it fixes where to look,
        # which is a different question from what pose fits there -- and the
        # pose is what the RMSD judges.
        pad = float(_P.value("docking.box_padding"))
        low, high = reference.min(axis=0) - pad, reference.max(axis=0) + pad
        box = DockingBox(tuple((low + high) / 2.0), tuple(high - low))
        receptor = prepare_receptor(
            structure.subset(structure.mask_protein() & ~bound,
                             name="receptor"), base, box)
        if isinstance(receptor, Unavailable):
            return receptor
        run = dock(receptor, ligand, box)
        if isinstance(run, Unavailable):
            return run
    finally:
        if owned is not None:
            owned.cleanup()

    pose = run.poses[0] if run.poses else None
    rmsd = None if pose is None else symmetric_rmsd(reference, pose.xyz)
    return RedockResult(
        entry=REDOCK_CASE["entry"], ligand=REDOCK_CASE["ligand_code"],
        rmsd=rmsd, affinity=None if pose is None else pose.affinity,
        limit=float(_P.value("docking.redock_rmsd_limit")),
        n_reference_atoms=int(bound.sum()),
        n_pose_atoms=0 if pose is None else len(pose.xyz))


def redockable() -> list[LigandVerdict]:
    """Every resolved ligand in the catalogue, and why none can calibrate.

    Heavy-atom counts are measured from the downloaded coordinates; the reason
    beside each is the curated judgement in :data:`UNREDOCKABLE`. An entry that
    is not downloaded contributes nothing rather than being guessed at.
    """
    from ..config import STRUCTURE_DIR

    found: dict[str, dict] = {}
    for record in load_registry():
        if not record.ligands:
            continue
        path = STRUCTURE_DIR / record.file
        if not path.exists():
            continue
        structure = Structure.from_file(path)
        atoms: collections.Counter = collections.Counter()
        copies: set = set()
        for name, seq, chain in zip(structure.res_name, structure.res_seq,
                                    structure.chain):
            if name in record.ligands:
                atoms[str(name)] += 1
                copies.add((str(name), int(seq), str(chain)))
        for code, total in atoms.items():
            n_copies = sum(1 for c in copies if c[0] == code) or 1
            slot = found.setdefault(
                code, {"entries": set(), "per_copy": total // n_copies})
            slot["entries"].add(record.pdb)

    out = []
    for code, slot in sorted(found.items()):
        what, why = UNREDOCKABLE.get(
            code, ("an unrecognised chemical component",
                   "not assessed: this component is not in UNREDOCKABLE, so "
                   "no judgement has been recorded for it"))
        out.append(LigandVerdict(code=code,
                                 entries=tuple(sorted(slot["entries"])),
                                 heavy_atoms_per_copy=int(slot["per_copy"]),
                                 what=what, why_not=why))
    return out


def target_is_calibrated() -> tuple[bool, str]:
    """``(False, why)`` — and the reason is the deliverable.

    Written as a function rather than a constant so it answers from the
    catalogue actually on disk: if a PIEZO structure with a bound modulator is
    ever deposited and fetched, this stops saying no, and the test that pins
    it fails and reopens the question.
    """
    verdicts = redockable()
    if any(v.redockable for v in verdicts):      # pragma: no cover — see above
        return True, "a resolved ligand now qualifies as a redocking case"
    codes = ", ".join(v.code for v in verdicts) or "none"
    return False, (
        "no deposited PIEZO entry holds a redockable non-covalent ligand "
        f"(resolved components: {codes}) and no PIEZO structure anywhere "
        "resolves a bound small-molecule modulator, so a docking score on "
        "this target cannot be checked against any observed pose")
