"""**What the viewer is showing, as plain values a check can be marked on.**

A check-yourself question is marked against the application's own state, never
against a copy of it: the colouring it reads is the one the renderer is using,
the bottleneck it reads is the one the pore analysis produced. This is the one
place that knows how to get at each of those, so a question is a
:class:`piezo1.learn_checks.Check` over a dict and can be marked with no
display at all.

``camera_pose`` is returned rather than "has the camera moved", because moved
*since when* is the caller's question: :class:`piezo1.ui.step_check.StepCheck`
records the pose when a step arrives and compares.
"""

from __future__ import annotations

__all__ = ["read_state"]


def _camera_pose(window) -> tuple:
    scene = getattr(getattr(window, "viewport", None), "scene", None)
    camera = getattr(scene, "camera", None)
    if camera is None:
        return ()
    return (tuple(round(float(v), 4) for v in camera.rotation.ravel()),
            round(float(camera.distance), 4),
            tuple(round(float(v), 4) for v in camera.pan.ravel()))


def read_state(window) -> dict:
    """Everything a check can be marked against, read from the live window."""
    view = getattr(window, "view", None)
    analysis = getattr(window, "analysis", None)
    pore = getattr(analysis, "pore", None)
    overlay = getattr(getattr(window, "overlay", None), "result", None)
    store = getattr(window, "label_store", None)
    record = getattr(window, "record", None)
    measurements = getattr(getattr(window, "measure_panel", None), "set", None)
    return {
        "camera_pose": _camera_pose(window),
        "selected_residues": list(getattr(window, "selected_residues", ())),
        "color_by": getattr(getattr(view, "color_by", None), "value", ""),
        "style": getattr(getattr(view, "style", None), "value", ""),
        # The rendering preset, which figure mode sets to "paper".
        "preset": window.render_preset_key(),
        "n_measurements": len(getattr(measurements, "measurements", ()) or ()),
        "pore_bottleneck": (None if pore is None
                            else float(pore.bottleneck_radius)),
        "overlay_rmsd": None if overlay is None else float(overlay.rmsd),
        "n_labels": 0 if store is None else sum(
            len(group.labels) for group in store.sets()),
        # A file the reader opened, as against a catalogued entry: `record` is
        # not None for an opened file — it carries the measured numbering — so
        # `from_file` is what tells the two apart.
        "own_file": bool(record is not None
                         and getattr(record, "from_file", False)),
        "glossary_open": bool(getattr(window, "_glossary_window", None)
                              is not None
                              and window._glossary_window.isVisible()),
    }
