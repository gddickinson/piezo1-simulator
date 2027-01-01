# The wetting score, as Rao et al. 2019 define it

**Written on 2027-01-01, before any PIEZO entry was scored this way.** The result is adopted whatever
it says about PIEZO. The commit that adds this file holds no new score.

## Why it changed

The score was read off 1 Å slices. Each residue took the radius and hydrophobicity of whichever slice
touched it first, so shifting the slices by under 1 Å moved the score on wild-type 8ZU8 from 0.73 to
1.35. Comparing the code with the published scorer (CHAP, MIT licence) showed four differences.

| Step | Before | Published, and now |
|---|---|---|
| Where a residue is read | the first slice that touches it | the residue's own position along the pore |
| Which residues count | any residue touching a slice's sphere | pore-facing: within a margin of the pore surface, and nearer the axis than its own Cα |
| Copies | each residue number once | every subunit's copy |
| Smoothing width | 0.35 nm, CHAP's general default | 0.45 nm, the width Rao et al. used |

## The definition

1. Take each residue's centre of geometry, and its height `z` and distance `rho` from the symmetry axis.
2. Find `R(z)`, the widest sphere at exactly that height. No slice is involved.
3. Keep the residue if `rho < R(z) + 5.5 Å`, its centre is nearer the axis than its Cα, and `R(z) < 7 Å`.
   5.5 Å is the margin in CHAP's instructions for this score.
4. Smooth the kept residues' hydrophobicity along `z` with a 0.45 nm Gaussian.
5. Look up each copy's water free energy at its hydrophobicity and radius. Above 2.6 kJ/mol it is flagged.
6. The score is the sum, over every flagged copy, of the distance to the 2.6 kJ/mol line. Above 0.55
   the pore is called closed.

The cutoff was calibrated on sums over every copy. Rao et al. report 12 flagged points and a score of
1.4 for the tetramer TRPV3 (6MHS): 3 residues in 4 copies. CHAP's own output for 6MHS, put through this
project's contour, gives 12 points and 1.44. Counting each residue once gives 0.36, below the cutoff.

## Which residues are counted on the lateral route

Added on 2027-01-01, after the route scores were known. On the lateral route the
sum runs over the residues of that route only. Each keeps the hydrophobicity it
has in the complete lining. Rao et al. score "the pore-lining residues of a given
channel" and do not say how to treat a side opening, so their cutoff is applied
here to a case they do not describe. The highest route score is 0.16, so on this
route the score refuses nothing.

## What is not copied from CHAP

- `rho` is measured from the symmetry axis, not from a curved centre line.
- `R(z)` comes from this project's search, with the probe held near the axis.
- CHAP's two zero-valued points beyond the ends of the protein are left out.

## Checks fixed in advance

- 6MHS, scored from its coordinates, flags the same residues as CHAP and scores within 0.3 of 1.4.
- Shifting the slices changes no score by more than 0.001.

## Sources

Rao S, et al. PNAS 2019;116:13989-13995, PMID 31235590. Klesse G, et al. J Mol Biol 2019;431:3353-3365,
PMID 31220459. Code and example: github.com/channotation/chap, `scripts/heuristic` and
`examples/example-03`.
