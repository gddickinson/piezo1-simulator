"""A figure's view, stored with the figure.

Scene could say what to draw but not where the camera stands, so every
catalogued figure opened at the default view and the match with the
published panel was left to the reader's imagination.
"""

from __future__ import annotations

import re

import numpy as np
import pytest

from piezo1.papers.base import PaperFigure, Scene
from piezo1.render.camera import Camera

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def test_a_scene_with_no_orientation_has_no_camera():
    assert Scene(structure="8YEZ").camera() is None


def test_a_scenes_orientation_round_trips_to_a_camera():
    cam = Camera()
    cam.orbit(0.4, -0.1)
    scene = Scene(structure="8YEZ", orientation=cam.to_dict())
    restored = scene.camera()
    for a, b in zip(cam.matrices(), restored.matrices(), strict=True):
        assert np.allclose(a, b)


def test_a_figure_claiming_the_published_view_must_say_how_faithful_it_is():
    """Silence about an approximation is what makes it misleading."""
    with pytest.raises(ValueError):
        PaperFigure(key="k", label="1a", title="t", shows="s",
                    status="recreated",
                    scene=Scene(structure="8YEZ",
                                orientation=Camera().to_dict(),
                                fidelity=""))


def test_a_figure_that_stores_no_camera_needs_no_fidelity_note():
    """It sets the viewer up for the topic; it claims no match."""
    PaperFigure(key="k", label="1a", title="t", shows="s",
                status="recreated", scene=Scene(structure="8YEZ"))


def test_a_recreated_figure_with_a_fidelity_note_is_accepted():
    PaperFigure(key="k", label="1a", title="t", shows="s",
                status="recreated",
                scene=Scene(structure="8YEZ",
                            orientation=Camera().to_dict(),
                            fidelity="8YEZ, not the paper's own entry."))


def test_an_orientation_authored_against_another_structure_stays_outside_it():
    """A view stored on a small entry must not put the camera inside a
    bigger one when the figure is opened on that."""
    cam = Camera()
    cam.distance = 50.0
    scene = Scene(structure="8YEZ", orientation=cam.to_dict())
    assert scene.camera(scene_radius=400.0).distance >= 400.0


def test_a_scene_radius_smaller_than_the_stored_distance_changes_nothing():
    cam = Camera()
    cam.distance = 500.0
    scene = Scene(structure="8YEZ", orientation=cam.to_dict())
    assert scene.camera(scene_radius=100.0).distance == 500.0


def test_colours_are_hex_strings_this_project_can_parse():
    scene = Scene(structure="8YEZ",
                  colours=(("blade", "#4C78A8"), ("cap", "#59A14F")))
    for _selector, value in scene.colours:
        assert HEX.match(value)


def test_a_scene_carries_labels():
    from piezo1.ui.labels import Label, ResidueAnchor
    scene = Scene(structure="8YEZ",
                  labels=(Label("gate", ResidueAnchor(2496)),))
    assert scene.labels[0].text == "gate"


def test_a_scene_can_set_its_own_background():
    scene = Scene(structure="8YEZ", background=(1.0, 1.0, 1.0, 1.0))
    assert scene.background == (1.0, 1.0, 1.0, 1.0)


def test_the_defaults_leave_every_existing_figure_untouched():
    scene = Scene(structure="8YEZ")
    assert scene.orientation == {}
    assert scene.colours == ()
    assert scene.labels == ()
    assert scene.background is None
    assert scene.fidelity == ""


def test_every_catalogued_figure_still_builds():
    from piezo1.papers import PAPERS
    seen = 0
    for paper in PAPERS:
        for figure in paper.figures:
            assert figure.key
            seen += 1
    assert seen > 0


def test_any_figure_that_stores_a_camera_must_say_how_faithful_it_is():
    """Not only a `recreated` one: an `analogue` with a stored camera
    claims the published view just as loudly."""
    from piezo1.papers.base import PaperFigure, Scene
    from piezo1.render.viewpoints import axis_view

    with pytest.raises(ValueError, match="fidelity"):
        PaperFigure(
            key="x", label="Figure X", title="t", shows="s",
            status="analogue",
            scene=Scene(structure="8YEZ", style="cartoon",
                        orientation=axis_view("side")))


def test_a_catalogued_figure_with_a_camera_names_its_view():
    """Every orientation this project authors comes from the canonical
    frame, so each one can say which view it is rather than offering a
    quaternion as if it had been measured by hand."""
    from piezo1.papers import PAPERS
    from piezo1.render.viewpoints import CANONICAL_VIEWS

    seen = 0
    for paper in PAPERS:
        for figure in paper.figures:
            orientation = getattr(figure.scene, "orientation", None) or {}
            if orientation:
                seen += 1
                assert orientation.get("view") in CANONICAL_VIEWS, (
                    f"{figure.label} stores a camera with no named view")
                assert figure.scene.fidelity
    assert seen, "no catalogued figure carries an orientation"


# ------------------- a figure that states a direction and not a distance

def test_a_scene_with_no_stored_distance_keeps_the_cameras_own(tmp_path):
    """A close-up panel names the direction; what framed the shot keeps
    the distance. Building a fresh camera would put a default distance
    where the paper gave none, and on a close-up that is the difference
    between two residues and an empty middle."""
    from piezo1.papers.base import Scene
    from piezo1.render.viewpoints import axis_view

    scene = Scene(structure="6B3R",
                  orientation=axis_view("extracellular", distance=None),
                  fidelity="direction only")
    cam = scene.camera(scene_radius=0.0, current={"distance": 42.0,
                                                  "pivot": [1.0, 2.0, 3.0]})
    assert cam.distance == 42.0
    assert list(cam.pivot) == [1.0, 2.0, 3.0]


def test_a_stored_distance_still_wins_over_the_current_one():
    from piezo1.papers.base import Scene
    from piezo1.render.viewpoints import axis_view

    scene = Scene(structure="6B3R",
                  orientation=axis_view("side", distance=300.0),
                  fidelity="named in the paper")
    cam = scene.camera(scene_radius=0.0, current={"distance": 42.0})
    assert cam.distance == 300.0
