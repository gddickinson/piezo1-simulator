"""The feature registry: one list of what the viewer can do.

These tests are the registry's half of the contract. The other half — that
every row resolves to a real control and every control appears in a row — needs
a window, and lives in ``test_ui_feature_map.py``.
"""

from __future__ import annotations

from pathlib import Path

from piezo1.ui.feature_map import (FAMILIES, FEATURES, GROUPS, HOUSEKEEPING,
                                   feature_by_path, features_in)


def test_the_six_groups_are_named_in_order():
    assert GROUPS == ("Structure", "Annotate", "Measure", "Compare",
                      "Tags & ligands", "Learn")


def test_every_feature_belongs_to_a_named_group():
    for feature in FEATURES:
        assert feature.group in GROUPS, feature.key


def test_every_group_holds_at_least_one_feature():
    for group in GROUPS:
        assert features_in(group), group


def test_feature_keys_are_unique():
    keys = [f.key for f in FEATURES]
    assert len(keys) == len(set(keys))


def test_feature_paths_are_unique():
    """Two rows with one path would make a marker ambiguous."""
    paths = [f.path for f in FEATURES]
    assert len(paths) == len(set(paths))


def test_a_feature_is_found_by_its_path():
    assert feature_by_path("Measure ▸ Pore profile") is not None
    assert feature_by_path("Measure ▸ Nothing of the kind") is None


def test_every_feature_says_what_it_is_for():
    for feature in FEATURES:
        assert len(feature.summary) > 20, feature.key


def test_every_feature_knows_where_it_lives():
    for feature in FEATURES:
        assert feature.where in ("panel", "menu", "submenu", "window"), feature.key


def test_the_registry_imports_no_qt():
    """The quick tier must be able to test it, so it stays Qt-free."""
    import piezo1.ui.feature_map as module
    source = Path(module.__file__).read_text()
    assert "PyQt6" not in source


def test_every_family_names_what_its_members_come_from():
    for family in FAMILIES:
        assert family.source, family.key
        assert family.group in GROUPS, family.key


def test_housekeeping_is_a_short_named_list():
    """A long exemption list hides the mistakes this registry exists to find."""
    assert 0 < len(HOUSEKEEPING) <= 8


def test_the_sequence_viewer_is_registered_under_annotate():
    """The control whose absence from the interface started this work."""
    feature = feature_by_path("Annotate ▸ Sequences")
    assert feature is not None
    assert feature.group == "Annotate"
    assert feature.shortcut == "Ctrl+Shift+S"


def test_the_tag_group_holds_the_labs_own_work():
    labels = {f.label for f in features_in("Tags & ligands")}
    assert {"HaloTag geometry", "HaloTag labelling", "Modulators",
            "Candidate drug sites", "Interactions"} <= labels
