"""What a drawing toggle says and does when it draws nothing.

Two failures this answers, both found by driving the running window.

**A stale status line.** Turning a display off left the sentence that
described it on the status bar, so "contacts drawn: 412 …" stayed up over a
model with no contacts on it. Every drawing toggle now says what it turned
off, after the controller has had its say.

**A tick with nothing behind it.** The density mesh without a map, the
allosteric path without modes, the nanodomain on a closed channel and the ion
flux on a non-conducting pore each refused in the status bar and left the menu
entry ticked — the menu asserting a display the viewport does not hold.
:func:`refuse` puts the tick back.
"""

from __future__ import annotations

__all__ = ["OFF_MESSAGES", "install_off_messages", "refuse"]

#: Drawing toggles, and what to say when each is turned off. The label is the
#: menu entry's text without its mnemonic, as ``index_actions`` stores it.
OFF_MESSAGES = {
    "Contacts": "contacts off — none are drawn",
    "Colour by evolutionary constraint": "constraint colouring off",
    "Colour by electrostatics": "electrostatic colouring off",
    "Colour by my own table": "your table's colouring is off — the table "
                              "itself is still loaded",
    "Micelle density (modelled)": "micelle off",
    "Planar membrane (one protomer)": "planar membrane off",
    "Dome surface": "dome surface off",
    "Pore surface": "pore surface off",
    "Pockets": "pockets off — none are drawn",
    "Candidate drug sites": "candidate sites off — none are drawn",
    "Allosteric path": "allosteric path off",
    "Calcium nanodomain": "nanodomain off",
    "Ion flux animation": "ion flux off",
    "Full-length model": "full-length model off — deposited coordinates only",
    "Show density as wire mesh": "density mesh off",
    "Show modelled tags": "modelled tags off",
    "Show tag structure": "tag structure off",
    "Name the residues at each contact": "contact labels off",
}


def install_off_messages(window) -> None:
    """Make every drawing toggle report what it turned off.

    Connected after the controller's own slot, so a controller that says
    something specific on the way down is not overwritten — only a toggle
    that went quiet gets this sentence.
    """
    for label, message in OFF_MESSAGES.items():
        action = window.actions_by_label.get(label)
        if action is None or not action.isCheckable():
            continue
        action.toggled.connect(
            lambda on, w=window, m=message, a=action: _off(w, m, a) if not on
            else None)


def _off(window, message: str, action) -> None:
    if not action.isChecked():
        window._set_status(message)


def refuse(window, label: str, message: str) -> None:
    """Say why nothing was drawn, and put the toggle back."""
    window._set_status(message)
    untick(window, label)


def untick(window, label: str) -> None:
    """Clear a toggle without running what it is connected to."""
    action = getattr(window, "actions_by_label", {}).get(label)
    if action is not None and action.isChecked():
        action.blockSignals(True)
        action.setChecked(False)
        action.blockSignals(False)
