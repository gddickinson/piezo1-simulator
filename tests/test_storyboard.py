"""The storyboard's data model and its frame plan, without a display.

Two halves. :mod:`piezo1.io.storyboard` owns the views, their order and the
file; :mod:`piezo1.render.storyboard_movie` turns an order into frames. Both
are pure enough to test without a GL context, which is the point of keeping the
frame plan a function over descriptors rather than a loop inside the renderer —
the ordering, the interpolation flags and the frame count are exactly the
things that go wrong, and none of them needs a pixel.

The rule under test throughout: **a frame built by interpolating between two
views says so on the frame**, and a change of structure is a cut rather than a
move, because nothing lies between two different sets of coordinates.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from piezo1.io.session import Session
from piezo1.io.storyboard import (DEFAULT_HOLD_FRAMES, DEFAULT_MOVE_FRAMES,
                                  Storyboard, StoryboardError, StoryView,
                                  load_storyboard, save_storyboard)
from piezo1.render.storyboard_movie import (INTERPOLATION_LABEL, StoryFrame,
                                            camera_between, caption_frame,
                                            frame_plan, nlerp_quaternion,
                                            title_card_image, write_storyboard)


def _view(caption: str, structure: str = "7WLT", **kwargs) -> StoryView:
    session = Session(structure=structure,
                      camera_rotation=kwargs.pop("rotation",
                                                 [1.0, 0.0, 0.0, 0.0]),
                      camera_pivot=kwargs.pop("pivot", [0.0, 0.0, 0.0]),
                      camera_distance=kwargs.pop("distance", 300.0))
    return StoryView(caption=caption, session=session, **kwargs)


# ------------------------------------------------------------- the ordering

def test_views_are_added_in_order_and_reordered_by_one_step():
    board = Storyboard()
    for name in ("a", "b", "c"):
        board.add(_view(name))
    assert [v.caption for v in board.views] == ["a", "b", "c"]
    assert board.move(2, -1) == 1
    assert [v.caption for v in board.views] == ["a", "c", "b"]
    assert board.move(0, 1) == 1
    assert [v.caption for v in board.views] == ["c", "a", "b"]


def test_moving_past_either_end_clamps_rather_than_wrapping():
    """A view dragged off the top belongs at the top, not at the bottom."""
    board = Storyboard()
    for name in ("a", "b", "c"):
        board.add(_view(name))
    assert board.move(0, -1) == 0
    assert board.move(2, +5) == 2
    assert [v.caption for v in board.views] == ["a", "b", "c"]


def test_removing_returns_what_it_removed_and_an_absent_index_returns_none():
    board = Storyboard()
    board.add(_view("a"))
    assert board.remove(7) is None
    assert board.remove(0).caption == "a"
    assert board.views == []


# ----------------------------------------------------- cuts against moves

def test_the_first_view_is_always_a_cut():
    board = Storyboard(views=[_view("a")])
    assert board.transition_kind(0) == "cut"
    assert frame_plan(board)[0].interpolated is False


def test_two_views_of_one_structure_are_joined_by_an_interpolated_move():
    board = Storyboard(views=[_view("a"), _view("b")])
    assert board.transition_kind(1) == "interpolated"
    plan = frame_plan(board)
    moving = [f for f in plan if f.interpolated]
    assert len(moving) == DEFAULT_MOVE_FRAMES
    assert all(f.moving_from == 0 and f.view == 1 for f in moving)
    assert moving[-1].t == pytest.approx(1.0)


def test_a_change_of_structure_is_a_cut_and_never_interpolated():
    """Nothing lies between two different sets of coordinates."""
    board = Storyboard(views=[_view("a", "7WLT"), _view("b", "8YEZ")])
    assert board.transition_kind(1) == "cut"
    assert not any(f.interpolated for f in frame_plan(board))


def test_a_title_card_makes_its_transition_a_cut():
    board = Storyboard(views=[_view("a"), _view("b", title_card=True)])
    assert board.transition_kind(1) == "cut"
    plan = frame_plan(board)
    cards = [f for f in plan if f.title_card]
    assert len(cards) == 1 and cards[0].view == 1
    assert not any(f.interpolated for f in plan)
    # The card is a frame of the movie, so the promised count includes it.
    assert board.n_frames() == len(plan) == 2 * DEFAULT_HOLD_FRAMES + 1


def test_the_frame_count_the_panel_promises_is_the_frame_count_rendered():
    board = Storyboard(views=[_view("a"), _view("b"), _view("c", "8YEZ")])
    assert board.n_frames() == len(frame_plan(board))
    assert board.n_frames() == 3 * DEFAULT_HOLD_FRAMES + DEFAULT_MOVE_FRAMES
    said = board.summary()
    assert "3 views" in said and "1 interpolated move" in said and "2 cut" in said


def test_every_interpolated_frame_carries_the_label_and_no_other_frame_does():
    board = Storyboard(views=[_view("a"), _view("b")])
    for frame in frame_plan(board):
        assert frame.label() == (INTERPOLATION_LABEL if frame.interpolated
                                 else "")
        assert frame.held is not (frame.interpolated or frame.title_card)


# ------------------------------------------------------- camera arithmetic

def test_the_camera_interpolation_hits_both_ends_exactly():
    a = Session(camera_rotation=[1.0, 0.0, 0.0, 0.0], camera_pivot=[0.0] * 3,
                camera_distance=400.0)
    b = Session(camera_rotation=[0.0, 1.0, 0.0, 0.0],
                camera_pivot=[10.0, 0.0, 0.0], camera_distance=100.0)
    for t, expected in ((0.0, a), (1.0, b)):
        rotation, pivot, distance = camera_between(a, b, t)
        assert np.allclose(np.abs(rotation),
                           np.abs(np.array(expected.camera_rotation)), atol=1e-9)
        assert np.allclose(pivot, expected.camera_pivot)
        assert distance == pytest.approx(expected.camera_distance)


def test_the_distance_ramp_is_geometric_so_a_zoom_reads_evenly():
    """400 to 100 Å halves at the half-way point, not 250 Å."""
    a = Session(camera_distance=400.0)
    b = Session(camera_distance=100.0)
    _rotation, _pivot, distance = camera_between(a, b, 0.5)
    assert distance == pytest.approx(200.0)


def test_an_opposite_sign_quaternion_takes_the_short_way_round():
    """q and -q are one rotation; lerping without the flip spins 180 degrees."""
    q = np.array([0.9, 0.1, 0.2, 0.3])
    q = q / np.linalg.norm(q)
    half = nlerp_quaternion(q, -q, 0.5)
    assert np.allclose(np.abs(half), np.abs(q), atol=1e-9)
    assert np.linalg.norm(half) == pytest.approx(1.0)


# ------------------------------------------------------------ the frames

def test_the_caption_is_burned_into_the_frame_and_the_label_under_it():
    from PIL import Image

    board = Storyboard(views=[_view("a caption"), _view("b")])
    plan = frame_plan(board)
    moving = next(f for f in plan if f.interpolated)
    blank = Image.new("RGB", (320, 240), (0, 0, 0))
    painted = caption_frame(blank.copy(), moving)
    assert np.asarray(painted).sum() > 0, "nothing was drawn on the frame"
    # The label's band sits along the bottom; the caption along the top.
    array = np.asarray(painted)
    assert array[:40].sum() > 0, "no caption at the top of the frame"
    assert array[-30:].sum() > 0, "no interpolation label at the bottom"
    held = caption_frame(blank.copy(), plan[-1])
    assert np.asarray(held)[-30:].sum() == 0, (
        "a held frame must not carry the interpolation band")


def test_a_title_card_is_its_own_image_carrying_the_caption():
    card = title_card_image((320, 240), "A storyboard", "what this shows",
                            "7WLT")
    assert card.size == (320, 240)
    assert np.asarray(card).sum() > 0


def test_the_movie_is_written_as_a_file_with_the_frames_in_it(tmp_path):
    from PIL import Image

    frames = [Image.new("RGB", (64, 48), (i * 20 % 255, 10, 10))
              for i in range(6)]
    path = write_storyboard(frames, tmp_path / "s.gif", fps=10)
    assert path.exists() and path.stat().st_size > 0
    with Image.open(path) as opened:
        assert opened.n_frames == 6
        assert opened.size == (64, 48)


def test_an_empty_storyboard_refuses_to_write_a_movie(tmp_path):
    with pytest.raises(ValueError, match="empty"):
        write_storyboard([], tmp_path / "s.gif")


# --------------------------------------------------------------- the file

def test_a_storyboard_survives_being_written_and_read(tmp_path):
    board = Storyboard(title="Opening the dome",
                       views=[_view("closed", "7WLT"),
                              _view("flattened", "7WLU", title_card=True)],
                       notes="mine, not measured")
    path = save_storyboard(board, tmp_path / "board.json")
    back = load_storyboard(path)
    assert back.title == board.title
    assert [v.caption for v in back.views] == ["closed", "flattened"]
    assert back.views[1].title_card is True
    assert back.views[0].session.structure == "7WLT"
    assert back.notes == "mine, not measured"
    assert back.n_frames() == board.n_frames()
    assert back.saved_at, "the file records when it was written"


def test_a_file_from_a_newer_build_is_refused_with_the_reason(tmp_path):
    path = tmp_path / "future.json"
    path.write_text(json.dumps({"format_version": 99, "views": []}))
    with pytest.raises(StoryboardError, match="newer than this build"):
        load_storyboard(path)


def test_something_that_is_not_a_storyboard_is_refused(tmp_path):
    path = tmp_path / "other.json"
    path.write_text(json.dumps({"structure": "7WLT"}))
    with pytest.raises(StoryboardError, match="not written as a storyboard"):
        load_storyboard(path)

    broken = tmp_path / "broken.json"
    broken.write_text("{not json")
    with pytest.raises(StoryboardError, match="not readable JSON"):
        load_storyboard(broken)


def test_a_view_without_a_session_is_refused_rather_than_defaulted(tmp_path):
    path = tmp_path / "half.json"
    path.write_text(json.dumps({"format_version": 1,
                                "views": [{"caption": "no session here"}]}))
    with pytest.raises(StoryboardError, match="must carry a session"):
        load_storyboard(path)


def test_the_interpolation_band_is_drawn_at_a_size_a_reader_can_read():
    """Pillow's built-in face is 11 px tall and has no em dash.

    A label burned in with it reads "INTERPOLATED CAMERA MOVE [box] not a
    trajectory" at a height that disappears on a 900 px frame — the warning is
    present in the code and absent from the picture.
    """
    from PIL import Image

    from piezo1.render.storyboard_movie import _metrics

    font, line = _metrics(900)
    assert line >= 20, f"the label would be {line} px tall"
    assert font.getlength("—") > 2.0, "the face has no em dash"
    assert font.getlength("Å") > 2.0, "the face has no angstrom sign"

    frame = StoryFrame(index=3, view=1, moving_from=0, t=0.5,
                       interpolated=True, title_card=False, caption="moving")
    img = np.asarray(caption_frame(Image.new("RGB", (900, 700), (10, 10, 12)),
                                   frame, subcaption="7WLT"), dtype=int)
    band = img[-line - 22:, :, :]
    lit = int((band[:, :, 0] > 200).sum())
    assert lit > 200, f"only {lit} lit pixels of text in the warning band"
    assert img[:2 * line, :, 0].max() > 200, "the caption is not on the frame"
