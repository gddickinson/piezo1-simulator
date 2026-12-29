"""Private tutorial packs: what is read, and what is refused with a reason."""

import json
import subprocess

import pytest

from piezo1.config import PROJECT_ROOT
from piezo1.local_tutorials import all_tutorials, load_pack
from piezo1.tutorials import TUTORIALS


def _write(folder, **changes):
    step = {"key": "s", "title": "1", "body": "<p>b</p>", "model": "m.pdb",
            "numbering": "mouse", "highlight": [100],
            "marks": [{"chains": ["S"], "color": "#ff0000", "label": "tag"}],
            "fact": "10 nm.", "source": "notes"} | changes
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "m.pdb").write_text("END\n")
    path = folder / "tutorial.json"
    path.write_text(json.dumps({"key": folder.name, "title": "T",
                                "steps": [step]}))
    return path


def test_a_pack_is_offered_after_the_built_in_ones(tmp_path, monkeypatch):
    _write(tmp_path / "ours")
    monkeypatch.setenv("PIEZO1_TUTORIALS", str(tmp_path))
    found, problems = all_tutorials()
    assert problems == []
    assert [t.key for t in found] == [t.key for t in TUTORIALS] + ["ours"]
    step = found[-1].steps[0]
    assert step.model_file.endswith("m.pdb") and step.numbering == "mouse"
    assert step.marks[0].color == (1.0, 0.0, 0.0)


def test_a_stated_number_says_it_was_not_measured_here(tmp_path):
    text = load_pack(_write(tmp_path / "ours")).steps[0].report({})
    assert "10 nm." in text and "not measured here" in text and "notes" in text


@pytest.mark.parametrize("change, reason", [
    ({"model": "../../secret.pdb"}, "inside the pack"),
    ({"model": "gone.pdb"}, "no file called gone.pdb"),
    ({"model": ""}, "a model or a structure"),
    ({"source": ""}, "needs a source"),
    ({"numbering": "rat"}, "human or mouse"),
    ({"marks": [{"chains": ["S"], "color": "red"}]}, "not like"),
])
def test_a_bad_pack_is_refused_with_a_reason(tmp_path, monkeypatch, change,
                                             reason):
    _write(tmp_path / "bad", **change)
    monkeypatch.setenv("PIEZO1_TUTORIALS", str(tmp_path))
    found, problems = all_tutorials()
    assert len(found) == len(TUTORIALS)
    assert len(problems) == 1 and reason in problems[0]


def test_broken_json_does_not_stop_the_viewer(tmp_path, monkeypatch):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "tutorial.json").write_text("{not json")
    monkeypatch.setenv("PIEZO1_TUTORIALS", str(tmp_path))
    assert len(all_tutorials()[1]) == 1


def test_git_ignores_the_pack_folder():
    """The whole point: an unpublished construct must not be committable."""
    result = subprocess.run(
        ["git", "check-ignore", "-q", "local_tutorials/ours/tutorial.json"],
        cwd=PROJECT_ROOT)
    if result.returncode == 128:
        pytest.skip("not a git checkout")
    assert result.returncode == 0
