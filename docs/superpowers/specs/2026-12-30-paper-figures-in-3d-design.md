# Reading a paper in 3-D: figures the viewer recreates, and a labelling kit

**Date:** 2026-12-30
**Status:** awaiting George's approval
**Asked for by:** George, for the lab meeting on 13 January 2027 and for
tutorial and presentation work after it.

## Intent and why

A structure paper's figure is an argument made of coordinates, and the
reader cannot interrogate it: the camera is fixed, the colours are the
authors', and the labels cannot be turned off. The viewer already holds
the same coordinates. If it opens on a view that matches the published
panel, the figure stops being a picture and becomes a starting point —
the reader turns it, zooms in, recolours it, and asks the paper's
question themselves.

The request, in George's words: recreate the structural figures exactly —
same colours, same view, same molecular rendering with labels and text;
overlaid, they should match as closely as possible; the labels toggle;
and the labelling tools we build for this serve tutorials and
presentation images too.

## Goals

1. A catalogued figure opens the viewer at a view that visibly matches the
   published panel: orientation, colours, representation, background.
2. The match is checkable by the reader, by overlaying their own copy of
   the figure on the viewport at adjustable opacity.
3. Labels — text anchored in 3-D, with leader lines and arrows — are a
   first-class, toggleable layer, authored by us and by the user.
4. From the recreated view, every normal viewer control still works:
   rotate, zoom, restyle, recolour, measure. The recreation is a starting
   point, not a mode that traps the reader.
5. A user can label a view of their own and export the image for a talk.
6. A paper nobody has hand-catalogued can be dropped in, read by Claude,
   and walked through in 3-D, accumulating into a library the lab builds
   up over time — with every machine-read claim marked as such and every
   structural reference checked against what the app actually holds.

## Non-goals

- Pixel-identical reproduction. Ray-traced shadows, depth cueing and the
  authors' hand-retouching are out of reach and not worth chasing.
- Recreating non-structural panels: electrophysiology traces, gels,
  schematics. Those stay catalogued as `not_recreatable` with their
  reason, as now.
- A figure-layout tool. Panels, lettering and composition belong in the
  user's own figure software; we produce one labelled view at a time.

## Anti-goals — things that would make this a failure even if it worked

- **Shipping other people's figures.** Saotome 2018 is Nature, all rights
  reserved; this repository is public. A bundled panel would be a
  copyright problem that no feature justifies.
- **A recreation that quietly misleads.** If our view is an approximation
  of the published one — a different deposited entry, a different
  protomer, a guessed orientation — the viewer must say so on screen, not
  present it as the paper's own figure.
- **A library of plausible fabrications.** A machine-read paper that
  yields invented PDB IDs, residue numbers or DOIs is worse than no
  library at all, because it looks like evidence and will be cited as
  such. See piece 5.
- **Sending confidential work to an API by accident.** The drop panel is
  the obvious place to put a manuscript under review or a grant
  application. If it uploads one without the user clearly choosing to,
  the feature has done real harm.
- **A second rendering path.** If "paper view" becomes a separate renderer
  with its own styles, the two drift and every later feature is built
  twice.

## Constraints

- `piezo1-simulator` is a **public** repository. No paper PDFs, no
  published figure images, no unpublished lab constructs.
- Every file under 500 lines; `INTERFACE.md` kept current.
- Figures and claims carry their source. A number the viewer states must
  be recomputed from coordinates or cited, never asserted.
- Tests belong to one tier in `tests/tiers.py`; `ui` runs offscreen,
  `render` needs a real GL context.
- The lab meeting is 13 January 2027. Work that is not finished by then
  should at least leave the catalogued figures no worse than today.

## Approaches considered

**Where the reference image comes from** — decided by George on
2026-12-30: **load-your-own**. The overlay tool opens an image file the
user already has; the repository ships none.

| Option | Why not |
|---|---|
| Bundle the panels | Nature's are all-rights-reserved and the repo is public. |
| Bundle only the CC BY ones (Wu 2026) | Legal, but splits the feature in two and still needs load-your-own for everything else. George chose the single clean mechanism. |
| **Load-your-own (chosen)** | Works for every paper, including ones we have not catalogued, and puts nothing of anyone else's in the repository. Cost: each user supplies their own copy of the figure. |

**How a figure's view is specified.** Three ways were considered:

| Option | Trade-off |
|---|---|
| Code per figure — a function that drives the viewer | Most flexible, least inspectable; every figure is a new place for a bug, and nothing can be validated in bulk. |
| **Data on the existing `Scene` (chosen)** | `piezo1/papers/base.py` already has a `Scene` per figure in the same vocabulary as `TourStep`. Adding fields keeps figures declarative, lets one test check every figure at once, and a figure stays convertible into a tutorial step without translation. Cost: the fields must cover what figures need, and an unusual panel may not fit. |
| A separate figure-description file format | More general than needed, and a second place for the same facts. |

**How labels are drawn.** The viewport already paints world-anchored text
through `_LabelOverlay` in `piezo1/ui/gl_widget.py`, and as of this week
it also paints dashed world-anchored segments for measurements. A label
with a leader line is those two things together. The alternative —
geometry in the GL scene — would give labels that occlude correctly but
needs text rendering in GL and would not match the HUD's look. **Chosen:
extend the existing QPainter overlay.**

## What gets built

Four pieces, in this order. Each is usable on its own, so the lab meeting
benefits even if the last one is not finished.

### 1. A labelling kit (`piezo1/ui/labels.py` + overlay painting)

A `Label` record — anchor (a world point, or an atom/residue selector that
resolves to one), text, an optional leader line to an offset position, a
style (plain, boxed, arrow) and a colour. Labels live in a `LabelSet` the
viewport paints, grouped so a whole set toggles with one control.

The anchor resolving from a residue or atom selector, rather than only raw
coordinates, is what makes a label survive a change of structure — the
same label follows residue 2496 into the flattened entry.

Built first, not last, because the paper figures are its first consumer
rather than a special case, and because it is the piece George wants for
tutorials and presentation images regardless of the paper work.

UI: a "Labels" group in the **Annotate** task panel — add a label on the
selected residue, edit its text, drag it to place, toggle the set, and
clear. Keyboard: a label on the current selection without leaving the
viewport.

### 2. `Scene` gains what a figure needs

New fields on `piezo1.papers.base.Scene`, all defaulted so existing
figures are untouched:

- `orientation` — the camera as data. `Camera` is already a dataclass of
  `pivot`, `distance`, `rotation` (quaternion), `fov`, `orthographic` and
  `pan`, so this is a `to_dict`/`from_dict` pair on `Camera` plus a field
  here. Without it every figure currently opens at the default view.
- `colours` — explicit per-selection colours, so a panel's own palette
  (Saotome's blade colouring, Wu's THU colours) is reproduced rather than
  approximated by a named scheme.
- `labels` — a `LabelSet` from piece 1.
- `background` — the scene already has a background setting; papers are
  white-on-white and the viewer is dark.
- `fidelity` — how close the recreation is, in our own words, shown on
  screen: which deposited entry, which protomer, and what differs. This
  is the anti-goal about quietly misleading, made into a field.

A test that walks every catalogued figure and asserts a `recreated`
figure carries an orientation and a fidelity note.

### 3. Paper view

One control that applies a figure's `Scene` wholesale, and one that puts
the viewer back. Not a mode and not a second renderer: it sets the
existing style, colour, camera and background controls to the figure's
values, so every control afterwards behaves exactly as it always does.
The status line names the figure and its fidelity note.

### 4. Reference overlay (`piezo1/ui/reference_overlay.py`)

Open an image from disk — PNG, JPEG, or a page of a PDF the user already
has — and draw it over the viewport at adjustable opacity, with move,
scale and flip. The reader nudges the camera until the two register.

It is deliberately dumb: no automatic registration, no feature matching.
The reader's eye is better at this than anything we would write, and an
automatic fit that is subtly wrong is worse than none.

Nothing it opens is copied into the repository or into the project's own
storage; the path is remembered, the pixels are not.

### 5. Drop a paper in, and get a library

A panel that accepts a dropped PDF, has Claude read it, and turns what it
reads into catalogued figures of the same kind as pieces 2 and 3 — so a
paper nobody has hand-catalogued can still be walked through in 3-D. The
results accumulate into a library the lab builds up over time.

This reuses the assistant already in the viewer: `piezo1/assistant`'s
`Backend.send(question, briefing)`, with its existing key handling and
masking. No second path to Anthropic, and the backend's own promise
holds — it sees only what the panel shows you it is sending.

**The central risk is fabrication, not failure.** A model reading a paper
can produce a PDB ID, a residue number, an orientation and a DOI that are
all plausible and none of them real, and a library of those is worse than
no library: it looks like evidence. The design is therefore
honest-by-construction, and these are requirements, not polish:

- A generated record is `machine_read`, never `recreated`. It is a
  different status, shown differently, and it never claims the authority
  of a hand-checked figure.
- **Every PDB ID is checked against the entries the app actually holds.**
  An ID that does not resolve is a refusal with its reason, not a guess.
- **Every residue number is checked to exist in that structure**, in the
  chain claimed. One that does not is dropped and said to be dropped.
- **Numbers the paper states are attributed to the paper, as read by
  Claude, and are never presented as ours.** Anything load-bearing is
  recomputed from coordinates through the existing `measure` machinery,
  which is the only thing allowed to assert a value as this project's.
- **A DOI is verified against Crossref or PubMed, or it is left out.**
  Never invented, never copied from the model's reading unchecked.
- Every generated record keeps the passage it came from, so a reader can
  see what the claim was built on.

**Two things the panel must say plainly before it sends anything**, each
needing the user's agreement for that paper:

1. The paper's text goes to Anthropic's API. That is the whole point of
   the feature, and it is still an upload of someone else's copyrighted
   work to a third party, so it is the user's decision per paper, not a
   default.
2. **Unpublished and confidential material does not belong here.** A
   manuscript under review, a grant application, a collaborator's draft:
   dropping one sends it. The warning names those cases, because the lab
   has confidential material and this panel is the obvious place to put a
   PDF.

The library lives in the user's own storage, never in this repository:
the repo must not accumulate anyone's papers. The dropped PDF is read,
not copied in; the path is remembered, the file is left where it is.

Two ways of extracting the text were considered. Sending the PDF to the
API as a document is fewer moving parts but puts the whole file across
the wire and does not let the panel show the user what is being sent.
**Chosen: extract the text locally and show it**, which keeps the
backend's existing promise literally true and lets the user see and trim
what leaves the machine. Cost: a PDF text-extraction dependency, and
scanned papers without a text layer are refused with that reason.

Because `Backend.send` returns free text, the structured record comes
from asking for JSON and validating it hard on the way in — an invalid
or partial reply is a refusal with its reason, never a half-filled
record.

## What is left to the builder

- Where exactly the Labels group sits in the Annotate panel, and the
  wording of its controls.
- Whether a label's leader line is drawn under or over the dashed
  measurement lines (both are in `_LabelOverlay`).
- The on-disk form of a saved label set — likely alongside the existing
  session/preferences storage rather than a new file type.
- The prompt and JSON schema piece 5 asks Claude for, and how much of a
  long paper is sent (whole text, or the figure legends and methods).
- Whether the library is one file per paper or a single store, and
  whether a lab can share one by exchanging files.
- Which of the catalogued Saotome and Wu figures get orientations in the
  first pass. Suggest the ones the existing tutorials already walk
  through, since those are the ones the lab meeting shows.
- PDF page rendering in piece 4: whether to depend on a PDF library or
  ask the user to export a page as an image first. The second is less
  code and no new dependency; the first is friendlier.

## Open question for George

None blocking. The overlay source is decided; the rest are builder calls
above.

One thing to be aware of rather than decide: piece 5 means the viewer
can send a dropped paper to Anthropic's API. The panel will say so and
ask per paper, and will warn against unpublished or confidential
material. `R21_grant/` and anything else unpublished must never go
through it.
