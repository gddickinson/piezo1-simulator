"""Naming the residues at a contact, as the paper's contact panels do.

Saotome 2018 Figure 4b, c and e each draw an interface as sticks and
write the residue beside every one: E2537, Y1412, R1353. A drawn
contact with no names says two things touch; the names say which two,
and that is the whole content of an interdomain-contact panel.

The lines themselves are already drawn by `InteractionController`, and
labels are already drawn by `LabelStore`. This connects them.
"""

from __future__ import annotations

import pytest

from piezo1.ui.interaction_controller import NAME_LIMIT, SET_NAME, contact_labels
from piezo1.ui.labels import Label, ResidueAnchor


class _Contact:
    def __init__(self, res_i, res_j, chain_i="A", chain_j="B",
                 name_i="GLU", name_j="ARG", kind="salt_bridge"):
        self.res_i, self.res_j = res_i, res_j
        self.chain_i, self.chain_j = chain_i, chain_j
        self.name_i, self.name_j = name_i, name_j
        self.kind = kind
        self.distance = 3.1
        self.atom_i = self.atom_j = 0
        self.atom_name_i = self.atom_name_j = "CA"


def test_one_contact_names_both_of_its_residues():
    labels = contact_labels([_Contact(2537, 1412)])  # GLU and ARG
    assert {lab.text for lab in labels} == {"E2537", "R1412"}


def test_the_label_uses_the_one_letter_code_as_the_paper_does():
    """E2537, not GLU2537: the figures have no room for three letters."""
    labels = contact_labels([_Contact(2537, 1412, name_i="GLU",
                                      name_j="TYR")])
    assert {lab.text for lab in labels} == {"E2537", "Y1412"}


def test_an_unknown_residue_name_keeps_the_number():
    """Better a bare number than a label that silently vanishes."""
    labels = contact_labels([_Contact(99, 100, name_i="XYZ", name_j="UNK")])
    assert {lab.text for lab in labels} == {"99", "100"}


def test_each_residue_is_named_once_however_many_contacts_it_makes():
    """A hub residue in six contacts must not get six stacked labels."""
    contacts = [_Contact(2537, n) for n in (1411, 1412, 1414, 1415)]
    labels = contact_labels(contacts)
    assert sum(lab.text == "E2537" for lab in labels) == 1
    assert len(labels) == 5


def test_the_same_number_in_two_chains_is_two_labels():
    """Chain A's E2537 and chain B's E2537 are different atoms."""
    labels = contact_labels([_Contact(2537, 2537, chain_i="A",
                                      chain_j="B")])
    assert len(labels) == 2


def test_every_label_is_anchored_to_its_residue_and_chain():
    labels = contact_labels([_Contact(2537, 1412)])
    for lab in labels:
        assert isinstance(lab, Label)
        assert isinstance(lab.anchor, ResidueAnchor)
        assert lab.anchor.chain in ("A", "B")


def test_no_contacts_gives_no_labels():
    assert contact_labels([]) == []


def test_the_set_has_a_name_of_its_own():
    """So turning the contact names off does not take the user's own
    labels with them."""
    assert SET_NAME and SET_NAME != "My labels"


# ------------------------------------------------ which contacts get named

from piezo1.ui.interaction_controller import contacts_to_name  # noqa: E402

MANY = [_Contact(n, n + 1000) for n in range(1, 200)]


def test_with_a_selection_only_contacts_touching_it_are_named():
    """A contact panel is a close-up of one interface, not of a model."""
    contacts = [_Contact(2537, 1412), _Contact(800, 900)]
    kept = contacts_to_name(contacts, selected={2537})
    assert kept == [contacts[0]]


def test_either_side_of_a_contact_counts_as_touching_the_selection():
    contacts = [_Contact(2537, 1412)]
    assert contacts_to_name(contacts, selected={1412}) == contacts


def test_with_no_selection_the_number_named_is_capped():
    """Naming 323 residues across a whole model buries the picture.

    Without a selection there is no interface to centre on, so the cap
    keeps it legible and the caller reports what was left out.
    """
    kept = contacts_to_name(MANY, selected=set())
    assert len(kept) < len(MANY)
    assert len(kept) == NAME_LIMIT


def test_a_selection_is_not_capped():
    """The user named the interface; drawing part of it would lie."""
    selected = {c.res_i for c in MANY}
    assert len(contacts_to_name(MANY, selected=selected)) == len(MANY)


def test_a_small_model_under_the_cap_is_named_whole():
    contacts = [_Contact(2537, 1412)]
    assert contacts_to_name(contacts, selected=set()) == contacts
