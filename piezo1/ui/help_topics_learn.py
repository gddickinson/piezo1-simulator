"""The Learn topic: everything in this application that teaches rather than
measures, and which surface answers which question.

Split from ``help_content.py`` at the length limit. It is its own file for the
same reason the physics topic is: the Learn menu grew from five tutorials to
thirteen tutorials, three guided investigations, a glossary, a lesson builder
and four doors, and a reader arriving at that menu needs to be told which of
them is theirs before anything else.
"""

from __future__ import annotations

__all__ = ["LEARN"]

LEARN = """
<h2>Learn: thirteen tutorials, three worksheets, a glossary and a lesson
builder</h2>

<p>Everything that teaches rather than measures is in one menu. Each entry
below opens with what it is for, because they overlap: every tutorial and
both paper walk-throughs move the same camera and run the same analyses.</p>

<h3>Where to start — Learn &rarr; Where do I start?</h3>
<p>Four doors: meet the protein, learn the controls, bring your own data, or
go straight to the measurements. Each opens the part of this application that
answers it, so nobody has to guess which of the menus above is theirs.</p>

<h3>Guided investigations — Learn &rarr; Guided investigations</h3>
<p>A question, the steps in this viewer that answer it, and a worksheet
carrying your answer beside the one the application measured. A row stays
empty until you have run that measurement <b>on the entry the row is about</b>,
so a sheet comparing two structures cannot hold one structure twice. Every
sheet keeps at least one line the application will not answer at all. Saves as
Markdown to print, or CSV with the usual provenance header.</p>

<h3>Build a lesson — Learn &rarr; Build a lesson</h3>
<p>Your own order over the tutorials, their chapters, the investigations and
the glossary, each part with your note and your estimate in minutes. It runs
part by part in this window, prints as a handout and saves as one small file.
The file holds <b>references, not content</b>: a lesson taught next year
teaches next year's numbers, and one naming something a build does not have is
refused whole rather than opened with gaps.</p>

<h3>Glossary — Learn &rarr; Glossary</h3>
<p>Every term this application uses in one list, each with a plain sentence,
its source, and a button that shows you the thing on the model. Hovering a
glossary word in any prose here does the same.</p>

<h3>Tutorials — Learn &rarr; Tutorials (F2 starts the chosen one)</h3>
<p>Step-by-step packs, each a sequence of camera positions and measurements
with the number printed under the step. They are data, not code: a pack is a
<b>tutorial.json</b> folder under the tutorials directory, so a lab can write
its own and it appears in this menu beside the shipped ones. A pack that names
a control the viewer does not have still reads as prose, and the panel says
which name was wrong.</p>

<h3>Read a paper in 3-D — Learn &rarr; Read a paper in 3-D (Ctrl+Shift+P)</h3>
<p>A catalogued paper's figures, each with what it shows, whether this
application can rebuild it from deposited coordinates, and the reason where it
cannot. Of Saotome 2018's 24 catalogued panels, 10 are rebuilt and 8 need the
cryo-EM map this application does not read.</p>

<h3>The two figure replications — Learn &rarr; Liu 2025 / Guo &amp; MacKinnon 2017</h3>
<p>The same thing run to completion for one paper each, with the count of
panels reproduced printed in the menu tooltip rather than claimed here.</p>

<h3>Ask Claude — Learn &rarr; Ask Claude</h3>
<p>An assistant told which structure is loaded, how it is drawn and what the
viewer can do. It is not sent computed numbers or coordinates, and it cannot
change what is on screen. What is sent can be read before it is sent.</p>
"""

