"""The C-alpha traces every ribbon style is drawn from, and what they depend on.

Split out of ``representations.py`` at the project's 500-line limit, at the
seam a user complaint had just exposed. The cartoon, the tube, the backbone
and the C-alpha lines are built from :class:`ChainTrace`, not from the atom
arrays, so they answer to the component and entity filters **only at the
moment the traces are built**. Setting one of those filters and calling
``rebuild()`` — which is what the entity checkboxes in the Structure panel do
— left the ribbon drawing the whole chain: switching "Channel protomer" off
changed nothing on screen at the default style, while switching "Lipid" off
worked, because lipids are drawn in the ligand pass that ``rebuild`` does
recreate. `TraceMixin.selection_key` is the guard: `rebuild` compares it with
the selection the current traces were built from and rebuilds them first when
the two have drifted apart.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .spline import assign_secondary_structure

__all__ = ["ChainTrace", "TraceMixin"]


@dataclass
class ChainTrace:
    """Per-chain C-alpha data cached so restyling does not re-scan the model."""

    chain: str
    indices: np.ndarray        # atom indices of the CA atoms
    xyz: np.ndarray
    res_seq: np.ndarray
    ss: np.ndarray
    #: Each residue's backbone oxygen, NaN where the file has none. The
    #: cartoon is turned by these: without them a ribbon rolls along the
    #: chain and a sheet comes out as twisted tapes. A C-alpha-only model
    #: has none and falls back to a transported frame.
    o_xyz: np.ndarray | None = None


class TraceMixin:
    """Building the per-chain traces, and knowing when they are stale."""

    def selection_key(self):
        """What the traces depend on: which components, which categories."""
        return (self.visible_residues, frozenset(self.visible_entities))

    def _build_traces(self) -> None:
        st = self.structure
        ca = self._entity_filter(st.mask_ca())
        self.traces = []
        for chain in st.chains:
            m = ca & (st.chain == chain)
            n = int(m.sum())
            if n < 4:
                continue
            idx = np.flatnonzero(m)
            xyz = st.xyz[idx].astype(np.float64)
            seq = st.res_seq[idx]
            # Break the trace where the chain is discontinuous, otherwise the
            # spline draws a straight bar across an unmodelled loop. PIEZO1
            # cryo-EM models are full of these gaps.
            self.traces.append(ChainTrace(chain=chain, indices=idx, xyz=xyz,
                                          res_seq=seq,
                                          ss=assign_secondary_structure(xyz),
                                          o_xyz=self._oxygens(chain, seq)))
        self._trace_key = self.selection_key()

    def _oxygens(self, chain: str, res_seq: np.ndarray) -> np.ndarray:
        """Backbone oxygen per C-alpha of this chain, NaN where there is none.

        Matched by residue number rather than by order: a cryo-EM model is
        full of gaps, and zipping two differently gapped lists silently
        pairs each residue with somebody else's carbonyl, which turns the
        ribbon by the wrong amount everywhere after the first gap.
        """
        st = self.structure
        m = (st.atom_name == "O") & (st.chain == chain) & ~st.hetero
        out = np.full((len(res_seq), 3), np.nan)
        if not m.any():
            return out
        have = st.res_seq[m]
        xyz = st.xyz[m]
        order = np.argsort(have)
        have, xyz = have[order], xyz[order]
        pos = np.searchsorted(have, res_seq)
        pos_clipped = np.clip(pos, 0, len(have) - 1)
        hit = have[pos_clipped] == res_seq
        out[hit] = xyz[pos_clipped][hit]
        return out

    def _segments(self, tr: ChainTrace, max_gap: int = 1):
        """Split a chain trace at unmodelled gaps in residue numbering."""
        breaks = np.flatnonzero(np.diff(tr.res_seq) > max_gap) + 1
        return np.split(np.arange(len(tr.xyz)), breaks)
