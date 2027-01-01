"""The family subsystem's calibrations, split out of ``calibration_register``.

That file passed the project's 500-line limit when the dye-to-dye distance
instrument was registered, and this is the seam it already had: every entry
here belongs to the Round 93 block that joins an **external project's** census
results to this one's coordinates. ``CHECKING_MODULES`` in
``test_calibration.py`` groups the same modules under the same heading.

Two of them earn the register outright: ``constraint_mechanics`` reports a
correlation, which is the easiest thing in science to manufacture, and
``core_periphery`` reports a ratio whose denominator can be anything.
"""

from __future__ import annotations

__all__ = ["FAMILY_CALIBRATED"]

#: instrument -> the test that drives it against a known answer.
FAMILY_CALIBRATED = {
    # --- family_constraint: replication on boundaries the census did not choose
    "family_constraint.domain_constraint":
        "test_family_constraint.py::test_the_pore_machinery_is_the_most_constrained_on_our_boundaries",
    "family_constraint.paralogue_asymmetry":
        "test_family_constraint.py::test_our_identities_reproduce_the_census_where_it_matters",
    "family_constraint.blade_gradient":
        "test_family_constraint.py::test_the_distal_blade_finding_is_a_property_of_the_bands_not_the_blades",
    "family_constraint.constraint_on_structure":
        "test_family_constraint.py::test_the_track_is_refused_on_an_entry_it_cannot_be_read_on",
    "family_constraint.compare_with_own_conservation":
        "test_family_constraint.py::test_our_own_conservation_and_the_census_agree",
    "family_constraint.census_domain_constraint": "test_family_findings.py",
    "family_constraint.selection_track": "test_family_findings.py",

    # --- constraint_mechanics: a correlation, with the null that makes it one
    "constraint_mechanics.circular_shift_null":
        "test_constraint_mechanics.py::test_the_shift_null_is_centred_on_zero_for_an_unrelated_feature",
    "constraint_mechanics.partial_spearman":
        "test_constraint_mechanics.py::test_the_partial_correlation_removes_a_correlation_that_is_only_burial",
    "constraint_mechanics.couple":
        "test_constraint_mechanics.py::test_the_verdict_says_no_when_nothing_survives",
    "constraint_mechanics.align_track_to_features":
        "test_constraint_mechanics.py::test_the_track_lines_up_with_the_feature_table_through_the_alignment",

    # --- core_periphery: a ratio, with the case where its denominator fails
    "core_periphery.compare":
        "test_family_structure.py::test_a_pair_whose_pore_modules_do_not_superpose_is_refused_a_splay_ratio",
    "core_periphery.core_residues":
        "test_family_structure.py::test_the_core_and_periphery_sets_do_not_overlap",
    "core_periphery.periphery_residues":
        "test_family_structure.py::test_the_core_and_periphery_sets_do_not_overlap",
    "core_periphery.correspondence":
        "test_family_structure.py::test_an_entry_against_itself_gives_a_zero_core_and_no_splay",
    # The fit with its transform kept. Calibrated on a known answer the
    # instrument cannot fake: the same pair must fit the same either way
    # round, because a rigid fit on one residue set is symmetric — and it did
    # not, until the core stopped being selected in whichever numbering the
    # mobile happened to be in.
    "core_periphery.core_fit":
        "test_family_structure.py::test_the_same_pair_fits_the_same_either_way_round",

    # --- equivalent_positions: the register, not the distance
    "equivalent_positions.locate":
        "test_family_structure.py::test_the_control_shows_the_whole_core_superposes_not_just_these_two",
    "equivalent_positions.alignment_agrees":
        "test_family_structure.py::test_this_projects_own_alignment_pairs_the_same_residues_as_the_census",
    "equivalent_positions.map_position":
        "test_family_structure.py::test_the_claimed_pairs_land_within_one_residue_after_a_core_fit",

    # --- disease_geography: a Fisher test, against a hand-computable table
    "disease_geography.fisher_exact_greater":
        "test_family_constraint.py::test_fisher_exact_matches_a_table_computed_by_hand",
    "disease_geography.pore_module_enrichment":
        "test_family_constraint.py::test_the_partition_difference_follows_the_disputed_band",
    "disease_geography.both_partitions":
        "test_family_constraint.py::test_the_partition_difference_follows_the_disputed_band",
    "disease_geography.boundary_disagreement":
        "test_family_constraint.py::test_the_two_partitions_now_agree_element_by_element",
    "disease_geography.constraint_classifier":
        "test_family_constraint.py::test_the_constraint_score_still_classifies_against_a_different_negative_set",
    "disease_geography.pathogenic_positions":
        "test_family_constraint.py::test_pathogenic_positions_exclude_truncating_variants",
    "disease_geography.pore_module_residues":
        "test_family_constraint.py::test_the_partition_difference_follows_the_disputed_band",
    "disease_geography.population_positions": "test_family_constraint.py",
    "disease_geography.census_comparison": "test_family_findings.py",

    # --- family_motifs: an absence, with a positive control beside it
    "family_motifs.motif_scan":
        "test_family_findings.py::test_the_absent_motif_search_has_a_control_that_finds_something",
    "family_motifs.control_motif":
        "test_family_findings.py::test_the_absent_motif_search_has_a_control_that_finds_something",
    "family_motifs.deep_windows":
        "test_family_findings.py::test_what_is_conserved_to_family_depth_is_the_pore_machinery",

    # --- piezo3: a paralogue with no experiment behind it
    "piezo3.census_to_model":
        "test_family_structure.py::test_the_two_piezo3_records_are_mapped_by_alignment_not_by_an_offset",
    "piezo3.model_to_census":
        "test_family_structure.py::test_the_two_piezo3_records_are_mapped_by_alignment_not_by_an_offset",
    "piezo3.kept_positions":
        "test_family_structure.py::test_piezo3_keeps_the_human_residue_at_all_nine_pore_positions",
    "piezo3.fold_comparison":
        "test_family_structure.py::test_the_piezo3_fold_agrees_with_piezo1_at_the_core_and_not_the_blades",
    "piezo3.template_survey":
        "test_family_structure.py::test_the_worm_template_is_measurably_worse_than_a_paralogue_one",
    "piezo3.best_paralogue_template":
        "test_family_structure.py::test_the_worm_template_is_measurably_worse_than_a_paralogue_one",
    "piezo3.load_model": "test_family_structure.py",
    "piezo3_channel.build_channel":
        "test_family_structure.py::test_the_assembled_channel_says_how_much_of_itself_it_borrowed",
    "piezo3_channel.measure_channel":
        "test_family_structure.py::test_the_comparison_entry_reproduces_this_projects_own_dome_number",
}
