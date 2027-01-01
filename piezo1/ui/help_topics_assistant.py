"""The topic for the Claude panel: what each route is, and what it sends.

Its own module for the reason the other split topics have, plus one of its
own: this is the only panel in the application that sends anything off the
machine or spends the user's money, so what it sends and what it costs has to
be written down somewhere a reader can check it against the code, not only
shown in the panel that does it.
"""

from __future__ import annotations

__all__ = ["ASSISTANT"]

ASSISTANT = """
<h2>Asking Claude</h2>

<p><b>Learn &gt; Ask Claude…</b> (Ctrl+Shift+K) answers questions about
PIEZO1, about what is on screen, and about this viewer. Two routes are
offered. They are different things, so the panel makes you pick rather than
choosing for you.</p>

<h3>Claude Code on this machine</h3>
<p>Runs the <code>claude</code> command you already have, in this project's
folder. No API key: it uses your own Claude account. Because it runs in the
repository, it can read <code>INTERFACE.md</code>, the module it needs and the
tests that hold it. <b>It changes nothing unless you tick Let it change this
project's files</b>, which a request like <i>add a tutorial for the paper I am
reading</i> needs. The box is off each time the viewer starts. If
<code>claude</code> is not found, the panel says where it looked and names the
<code>PIEZO1_CLAUDE_CLI</code> variable you can point at your install — a
viewer started from the Finder inherits a short PATH.</p>

<h3>Anthropic API with your own key</h3>
<p>One HTTPS request per question, with a key you paste in from
console.anthropic.com. It works without Claude Code installed, <b>each question
is billed to that key</b>, and it can see only the text the panel shows you it
is sending — no files, no edits. Three models are offered; the cheaper ones
answer short questions about as well. The key is kept for the session only
unless you tick <b>Remember on this machine</b>, which writes it to the
viewer's settings file in plain text, and it is masked to its last four
characters everywhere it is shown back to you.</p>

<h3>What leaves this machine</h3>
<p><b>What will be sent</b> prints the briefing in full before anything is
sent: which entry is loaded and at what resolution, which numbering it uses,
how it is drawn and coloured, what is selected, which tutorial step is open,
the lists of tutorials and catalogued papers this viewer offers, the standing
instructions, and the last six questions and answers, so that a follow-up makes
sense — <b>New conversation</b> drops those. That is all the viewer sends: no
coordinates, no computed results, no file contents, no identity. Claude Code
can read the project's files for itself. The briefing is
built from the live registries, so it cannot describe a viewer that no longer
exists, and it is read at the moment you press <b>Ask Claude</b> rather than
when the panel opened.</p>

<h3>What an answer is worth</h3>
<p>The same thing any answer from a language model is worth: it is not a
measurement. The numbers this application computes come from the coordinates
on screen and carry their source; a number in an answer here carries whatever
the model remembered. Ask it which panel measures the thing, then read the
number off that panel.</p>
"""
