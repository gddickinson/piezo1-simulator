"""The register of checking instruments and the case that calibrates each.

Split from ``test_calibration.py`` at the 500-line limit and along the seam that
file already had: the tests there are the mechanism — every public callable in a
checking module must appear here, and every named test must exist — and this is
the register itself, which is the part a reader checks by eye.

An instrument that has never been run on a case whose answer is known
independently is worse than none: it manufactures findings. Every entry maps
``module.callable`` to the test that drives it against such a case.
"""

from __future__ import annotations

__all__ = ["CALIBRATED"]

#: instrument -> the test that drives it against a known answer.
CALIBRATED = {
    # --- pocket_calibration: the detector judged against ligands it never saw
    "pocket_calibration.ligand_overlap":
        "test_pocket_calibration.py::test_ligand_overlap_is_exact_on_constructed_cases",
    "pocket_calibration.calibrate_detector":
        "test_pocket_calibration.py::test_absurd_settings_fail_to_recover_the_site",
    "pocket_calibration.settings_scan":
        "test_pocket_calibration.py::test_the_scan_covers_the_whole_grid_and_varies_the_outcome",
    "pocket_calibration.default_grid":
        "test_pocket_calibration.py::test_the_default_scan_follows_the_registered_axes",
    "pocket_calibration.recovering_settings":
        "test_pocket_calibration.py::test_recovering_settings_is_an_intersection",
    "pocket_calibration.chosen_settings":
        "test_pocket_calibration.py::test_chosen_settings_is_the_nearest_to_the_defaults",
    "pocket_calibration.piezo1_pocket_sizes":
        "test_pocket_calibration.py::test_the_true_site_ranks_within_max_rank_in_every_entry",
    "pocket_calibration.band_discrimination":
        "test_pocket_calibration.py::test_the_band_rejects_a_blob_at_the_default_but_not_the_other_pockets",
    # --- f1715_rule / f1715_coverage: the pre-registered test's own arithmetic
    "f1715_rule.load_rule":
        "test_f1715_rule.py::test_a_rule_block_with_a_missing_key_is_refused",
    "f1715_rule.control_outcome":
        "test_f1715_rule.py::test_the_control_states_are_evaluated_fail_then_uninformative_then_pass",
    "f1715_rule.decide":
        "test_f1715_rule.py::test_two_of_three_supports_and_one_of_three_does_not",
    "f1715_rule.weakest":
        "test_f1715_rule.py::test_the_weakest_pairing_decides",
    "f1715_rule.verdict_name":
        "test_f1715_rule.py::test_an_untagged_supported_verdict_does_not_exist",
    "f1715_rule.percolation_control":
        "test_f1715_rule.py::test_the_percolation_control_can_say_no_and_yes_and_nothing",
    "f1715_procedure.load_entry":
        "test_f1715_procedure.py::test_a_true_null_gives_no_difference_and_is_not_supported",
    "f1715_procedure.common_residues":
        "test_f1715_procedure.py::test_a_shell_residue_outside_the_common_set_fails_it",
    "f1715_procedure.restrict":
        "test_f1715_procedure.py::test_the_restricted_structure_is_what_atom_indices_index",
    "f1715_procedure.pairings":
        "test_f1715_procedure.py::test_the_pairing_recovers_a_planted_reordering",
    "f1715_procedure.pocket_contacts":
        "test_f1715_procedure.py::test_permissive_counts_the_backbone_and_strict_does_not",
    "f1715_procedure.slot_volumes":
        "test_f1715_procedure.py::test_a_pocket_touching_two_protomers_is_attributed_once_to_the_larger",
    "f1715_procedure.shell_evaluable":
        "test_f1715_procedure.py::test_the_shell_check_passes_on_a_complete_pair_and_fails_on_a_planted_gap",
    "f1715_procedure.run_f1715":
        "test_f1715_procedure.py::test_a_true_null_gives_no_difference_and_is_not_supported",
    "f1715_procedure.other_entry_report":
        "test_f1715_procedure.py::test_other_entries_are_reported_unpaired_and_never_decide",
    "site_survey.survey_states":
        "test_site_survey.py::test_absent_or_stale_settings_raise_and_never_scan",
    "site_survey.pockets_contacting":
        "test_site_survey.py::test_pockets_contacting_returns_exactly_the_pockets_lined_by_the_residue",
    "site_survey.measured_coverage":
        "test_site_survey.py::test_measured_coverage_separates_a_backbone_only_entry",
    "site_controls.recover_known_sites":
        "test_site_controls.py::test_an_agent_with_no_residue_anchor_reports_no_anchor_not_a_miss",
    "site_controls.random_pocket_null":
        "test_site_controls.py::test_the_registered_min_pool_is_what_decides_acceptance",
    "site_controls.unmatched_drug_band_null":
        "test_site_controls.py::test_a_pool_too_small_for_the_draw_is_refused_not_resampled",
    "site_mechanics.site_mechanics":
        "test_site_mechanics.py::test_a_pocket_on_the_gate_scores_above_a_pocket_on_the_blade_tip",
    "site_mechanics.size_matched_null":
        "test_site_mechanics.py::test_the_size_matched_null_is_harder_for_the_statistic_that_grows_with_size",
    "site_mechanics.mechanics_table":
        "test_site_mechanics.py::test_a_pocket_on_the_gate_scores_above_a_pocket_on_the_blade_tip",
    "site_mechanics.calibration":
        "test_site_mechanics.py::test_calibration_names_its_tests",
    "site_distance_control.rank_residual":
        "test_site_mechanics.py::test_the_control_destroys_a_signal_that_is_only_distance",
    "site_distance_control.controlled_columns":
        "test_site_mechanics.py::test_the_confounder_is_real_on_7wlt_and_removed_by_the_control",
    "site_distance_control.distance_partial":
        "test_site_mechanics.py::test_distance_partial_is_zero_for_pure_distance_and_unity_without_it",
    "f1715_coverage.locate_residue":
        "test_f1715_coverage.py::test_the_control_is_located_through_the_alignment_not_an_offset",
    "f1715_coverage.residue_atoms":
        "test_f1715_coverage.py::test_7wlt_models_the_whole_phenylalanine_and_7wlu_only_to_cb",
    "f1715_coverage.side_chain_complete":
        "test_f1715_coverage.py::test_has_side_chain_is_the_weak_test_cb_satisfies_and_complete_is_not",
    "f1715_coverage.has_side_chain":
        "test_f1715_coverage.py::test_11zc_models_no_side_chain_and_the_tag_would_apply",
    "f1715_coverage.side_chain_centroid":
        "test_f1715_coverage.py::test_the_centroid_is_cb_alone_where_the_ring_is_missing",
    "f1715_coverage.confound_tag":
        "test_f1715_coverage.py::test_the_tag_follows_the_protomers_the_verdict_rests_on",
    # --- druggability: the scorer, its constructed cases, its benchmark check
    "druggability.druggability_score":
        "test_druggability.py::test_an_analytic_enclosed_cavity_scores_high_and_a_surface_patch_does_not",
    "druggability.rank_pockets":
        "test_druggability.py::test_rank_pockets_is_sorted_and_drops_what_it_cannot_score",
    "druggability.detect_and_rank":
        "test_druggability.py::test_detection_settings_travel_with_every_score",
    "druggability.chosen_detection_settings":
        "test_druggability.py::test_a_stale_stored_choice_is_refused_not_used",
    "druggability.precompute_chosen_settings":
        "test_druggability.py::test_chosen_detection_settings_applies_the_calibration_rule",
    "druggability.calibration":
        "test_druggability.py::test_calibration_reports_the_known_cases_and_the_refusals",
    "druggability_cases.analytic_cavity":
        "test_druggability.py::test_wall_coverage_lowers_enclosure_monotonically",
    "druggability_cases.analytic_surface_patch":
        "test_druggability.py::test_enclosure_is_the_term_that_separates_them",
    "druggability_cases.sphere_structure":
        "test_druggability.py::test_the_lining_composition_is_exact_on_a_constructed_wall",
    "druggability_cases.ball_pocket":
        "test_druggability.py::test_wall_coverage_lowers_enclosure_monotonically",
    "druggability_benchmark.site_rank":
        "test_druggability.py::test_site_rank_responds_to_the_order_it_is_given",
    "druggability_benchmark.benchmark_ranking":
        "test_druggability.py::test_the_true_site_ranks_better_than_chance_on_every_benchmark_entry",
    "homology.reviewed_family":
        "test_homology.py::test_nine_are_reviewed_and_the_tenth_is_a_real_paralogue",
    "homology.unreviewed_family":
        "test_homology.py::test_nine_are_reviewed_and_the_tenth_is_a_real_paralogue",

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

    # crosscheck: re-derivations of physics results
    "crosscheck.dome_curvature_by_cap_geometry":
        "test_crosscheck.py::test_the_exact_cap_route_is_also_exact_at_every_slope",
    "crosscheck.dome_curvature_by_parabola":
        "test_crosscheck.py::test_the_parabola_route_degrades_with_slope",
    "crosscheck.gating_overlap_by_distances":
        "test_crosscheck.py::test_distance_route_recovers_a_planted_mode",
    "crosscheck.t50_by_ode_integration":
        "test_crosscheck.py::test_ode_integration_reproduces_the_matrix_exponential",
    "crosscheck.t50_by_steady_state":
        "test_crosscheck.py::test_the_steady_state_is_a_different_quantity",
    "crosscheck.compare": "test_crosscheck.py",

    # docking: Vina returns a plausible affinity for any box, including an
    # empty one, so every public callable here is held to a known answer.
    "docking.toolchain": "test_docking.py (reports what is installed)",
    "docking.toolchain_available":
        "test_docking.py (refusal names the absent tool, with a planted absence)",
    "docking.box_for_pocket":
        "test_docking.py (constructed spheres: extent plus twice the padding)",
    "docking.prepare_receptor": "test_docking.py (3PTB, a PDBQT that vina reads)",
    "docking.prepare_ligand": "test_docking.py (Yoda1 SDF, torsions declared)",
    "docking.dock": "test_docking.py (the 3PTB redock, 0.37 A)",
    "docking.parse_poses":
        "test_docking.py (constructed PDBQT text: affinity read, hydrogens dropped)",
    "docking.symmetric_rmsd":
        "test_docking.py (identical, translated by a known distance, permuted, mismatched)",
    "docking.ligand_sdf": "test_docking.py (absent key refuses, names the fetch)",
    "docking.heavy_atoms": "test_docking.py (Yoda1 counted against RDKit)",
    "docking.rotatable_bonds": "test_docking.py (Yoda1 counted against RDKit)",
    "docking_calibration.case_path":
        "test_docking.py (absent case refuses rather than returning a path)",
    "docking_calibration.redock":
        "test_docking.py (reproduces the deposited BEN pose inside the limit)",
    "docking_calibration.redockable":
        "test_docking.py (every resolved ligand refused, each with a reason)",
    "docking_calibration.target_is_calibrated":
        "test_docking.py (False, and the reason names the missing pose)",

    # crosscheck_methods: re-derivations of algorithms
    "crosscheck_methods.pore_radius_by_random_search":
        "test_crosscheck_methods.py (slab with a known gap)",
    "crosscheck_methods.sasa_by_monte_carlo":
        "test_crosscheck_methods.py (isolated sphere, 4 pi r^2)",
    "crosscheck_methods.conservation_by_kmer_anchoring":
        "test_crosscheck_methods.py (random sequences isolate the bias)",
    "crosscheck_methods.pc1_by_power_iteration":
        "test_crosscheck_methods.py (planted principal component)",
    "crosscheck_methods.check_pore_radius": "test_crosscheck_methods.py",
    "crosscheck_methods.check_sasa": "test_crosscheck_methods.py",
    "crosscheck_methods.check_conservation": "test_crosscheck_methods.py",
    "crosscheck_methods.check_pca": "test_crosscheck_methods.py",

    # model_error
    "model_error.fit_spheroid":
        "test_model_error.py (known semi-axes, incl. the original failure)",
    "model_error.spring_model_error":
        "test_calibration.py::test_spring_model_error_recovers_a_planted_mode",
    "model_error.pore_convention_error": "test_model_error.py (the null's mechanism)",
    "model_error.dome_model_error": "test_model_error.py",
    "model_error.compare_with_sampling": "test_model_error.py",

    # uncertainty
    "uncertainty.bootstrap":
        "test_uncertainty.py::test_bootstrap_recovers_a_known_interval",
    "uncertainty.sensitivity":
        "test_calibration.py::test_sensitivity_range_is_exactly_the_known_extremes",
    "uncertainty.parameter_range":
        "test_uncertainty.py::test_parameter_range_restores_even_when_the_statistic_raises",
    "uncertainty.format_with_interval": "test_uncertainty.py",

    # validation
    "validation.permutation_test":
        "test_calibration.py::test_permutation_p_matches_exhaustive_enumeration",
    "validation.cliffs_delta": "test_validation.py::test_cliffs_delta_extremes",
    "validation.bootstrap_cliffs_delta": "test_validation.py",
    "validation.auroc": "test_validation.py::test_auroc_known_cases",
    "validation.interpret_delta": "test_validation.py::test_delta_interpretation_thresholds",

    # homology: the family, and whether a percentage may be believed
    "homology.align_pair":
        "test_homology.py::test_the_null_is_calibrated_on_two_known_answers",
    "homology.shuffled_null":
        "test_homology.py::test_the_null_can_say_no_when_there_is_no_homology",
    "homology.relationship":
        "test_homology.py::test_at_least_one_pair_has_an_identity_indistinguishable_from_chance",
    "homology.family_matrix": "test_homology.py (36 pairs, each against its null)",
    "homology.family": "test_homology.py::test_the_family_is_ten_and_every_member_is_committed",
    "homology.member": "test_homology.py (family lookup)",
    "homology.group_of": "test_homology.py::test_no_two_members_share_a_length_or_a_helix_count_architecture",

    # assembly: is a trimer built from one protomer a model of anything?
    "assembly.assemble_trimer":
        "test_assembly.py::test_a_protomer_rebuilt_on_its_own_trimer_reproduces_it_exactly",
    "assembly.borrowed_fraction":
        "test_assembly.py::test_most_of_an_assembly_s_shape_is_the_template_s_and_it_says_so",
    "assembly.best_template":
        "test_assembly.py::test_the_template_is_chosen_by_protein_then_by_coverage",
    "clashes.count_clashes":
        "test_assembly.py::test_the_clash_counter_is_near_zero_on_real_trimers",
    "assembly.is_monomer":
        "test_assembly.py::test_a_real_trimer_is_refused_rather_than_replaced_by_a_model_of_itself",

    # homology_structure: is one entry pair a measurement of two proteins?
    "homology_structure.mode_overlap_spread":
        "test_homology_structure.py::test_the_spread_reports_instability_and_piezo2_is_the_positive_control",
    "homology_structure.compare_structures":
        "test_homology_structure.py::test_a_single_entry_pair_is_not_a_measurement_of_the_two_proteins",
    "homology_structure.index_pairing_valid":
        "test_homology_structure.py::test_index_pairing_is_refused_where_the_helix_counts_differ",
    "homology_structure.comparable_entries":
        "test_homology_structure.py::test_comparable_entries_are_best_resolved_first",
    "homology_structure.helix_counts":
        "test_homology.py::test_no_two_members_share_a_length_or_a_helix_count_architecture",

    # alignment_windows: is the alignment in register here?
    "alignment_windows.window_score":
        "test_homology.py::test_the_window_finds_a_planted_block_that_whole_sequence_identity_misses",
    "alignment_windows.window_identity":
        "test_homology.py::test_the_window_is_calibrated_on_a_sequence_against_itself",
    "alignment_windows.alignment_windows":
        "test_homology.py::test_the_window_refuses_a_composition_matched_shuffle",
    "alignment_windows.column_scores":
        "test_homology.py (self-alignment scores above its own null)",
    "alignment_windows.window_null_distribution":
        "test_homology.py::test_window_width_was_chosen_by_a_power_scan_not_by_taste",

    # design
    "design.power_curve":
        "test_design.py::test_null_effect_gives_the_nominal_false_positive_rate",
    "design.minimum_detectable_effect":
        "test_calibration.py::test_minimum_detectable_effect_delivers_its_target_power",
    "design.sample_size_for": "test_design.py",
    "design.shift_for_delta": "test_design.py::test_simulated_effect_matches_the_requested_effect",
    "design.delta_for_shift": "test_design.py",
    "design.benjamini_hochberg": "test_design.py (known p-value sets)",
    "design.leave_one_out": "test_design.py::test_leave_one_out_recovers_a_real_signal",

    # provenance_chain
    "provenance_chain.number_in_document":
        "test_provenance_chain.py::test_it_finds_a_number_written_in_any_reasonable_form",
    "provenance_chain.resolved_keys":
        "test_provenance_chain.py::test_a_registered_parameter_that_nothing_reads_is_detected",
    "provenance_chain.unwired_parameters": "test_provenance_chain.py",
    "provenance_chain.record_sources":
        "test_provenance_chain.py::test_it_records_the_parameters_a_computation_actually_reads",
    "provenance_chain.trace": "test_provenance_chain.py",
    "provenance_chain.walk": "test_provenance_chain.py",
    "provenance_chain.git_state": "test_provenance_chain.py",

    # dead_code
    "dead_code.audit":
        "test_dead_code.py::test_the_detector_is_calibrated",
    "dead_code.calibration":
        "test_dead_code.py::test_the_detector_is_calibrated",
    "dead_code.reference_counts":
        "test_dead_code.py::test_same_file_references_count",

    # fluctuations: the elastic network against the deposited B-factors.
    # A checking instrument in the strict sense — it is the standard test of
    # whether the network describes the molecule — so it is registered here
    # rather than treated as an analysis that happens to produce a number.
    "fluctuations.pearson":
        "test_fluctuations.py::test_the_correlations_return_their_analytic_limits",
    "fluctuations.spearman":
        "test_fluctuations.py::test_ranks_average_ties_rather_than_inventing_an_order",
    "fluctuations.predicted_msf":
        "test_fluctuations.py::"
        "test_the_comparison_recovers_a_planted_fluctuation_and_a_bad_network_does_not",
    "fluctuations.contact_number":
        "test_fluctuations.py::"
        "test_contact_number_is_a_control_and_not_a_copy_of_the_prediction",
    "fluctuations.assess_b_factors":
        "test_fluctuations.py::"
        "test_a_predicted_model_is_refused_and_the_gate_points_the_right_way",
    "fluctuations.observed_b_factors":
        "test_fluctuations.py::"
        "test_observed_b_factors_are_read_per_residue_not_per_atom",
    "fluctuations.compare_fluctuations":
        "test_fluctuations.py::test_a_shuffled_observation_correlates_with_nothing",
    "fluctuations.survey_fluctuations":
        "test_fluctuations.py::test_the_survey_of_every_downloaded_entry",

    # hydropathy: the 4-TM repeat test is a checking instrument — it is the
    # evidence for the nine-unit architecture the whole project is built on,
    # including the distal blade the full-length model grafts.
    "hydropathy.repeat_periodicity":
        "test_hydropathy.py::test_the_repeat_test_finds_a_planted_period "
        "and ::test_the_repeat_test_says_no_to_a_true_null",
    "hydropathy.hydropathy_profile":
        "test_hydropathy.py::test_a_uniform_sequence_gives_its_own_value_everywhere",
    "hydropathy.predict_segments":
        "test_hydropathy.py::"
        "test_a_planted_hydrophobic_block_is_found_where_it_was_planted",
    "hydropathy.compare_with_reference":
        "test_hydropathy.py::"
        "test_the_default_threshold_recovers_few_helices_and_that_is_reported",
    "hydropathy.annotated_hydropathy":
        "test_hydropathy.py::test_piezo1_helices_sit_below_the_conventional_membrane_cut",
    "hydropathy.threshold_scan":
        "test_hydropathy.py::test_the_threshold_scan_trades_recall_for_specificity_monotonically",
    "hydropathy.load_reference":
        "test_hydropathy.py::test_a_missing_reference_names_what_it_looked_for",

    # planarity: Figure 4a's claim as residuals. A checking instrument because
    # it decides whether a published statement about shape holds, and because
    # its first version reported a tautology (points replicated three times)
    # as a control.
    "planarity.fit_plane":
        "test_planarity.py::test_a_known_out_of_plane_displacement_is_recovered",
    "planarity.planarity":
        "test_planarity.py::"
        "test_the_flattened_structure_is_the_control_that_makes_this_mean_something",
    "planarity.blade_dependence":
        "test_planarity.py::test_coverage_decides_the_answer_and_the_module_says_so",
    "planarity.beam_angle":
        "test_planarity.py::"
        "test_the_beam_angle_opens_towards_90_when_the_channel_flattens",

    # architecture: the helix detector, calibrated on analytic helices of
    # known rise, radius and turn before it is used on coordinates.
    "architecture.helical_windows":
        "test_cross_helices.py::test_the_estimator_is_unbiased_on_an_ideal_helix",
    "architecture.helical_segments":
        "test_cross_helices.py::test_the_beam_is_found_as_one_helix_not_two",
    "architecture.cross_helices":
        "test_cross_helices.py::test_the_beam_is_not_reported_as_a_cross_helix",
    "architecture.cross_helix_scan":
        "test_cross_helices.py::"
        "test_the_threshold_is_reported_against_a_scan_not_asserted",
    "architecture.ideal_helix":
        "test_cross_helices.py::test_the_ideal_helix_generator_is_what_it_claims",

    # micelle: the modelled Figure 4b envelope. A measuring instrument rather
    # than a checking one, but it produces a curvature that gets compared with
    # a published number, so it is registered on the same terms as the rest.
    "micelle.distance_field":
        "test_ui_membrane_views.py::"
        "test_the_envelope_of_one_point_is_a_sphere_of_the_offset_radius",
    "micelle.build_micelle":
        "test_ui_membrane_views.py::"
        "test_the_micelle_encloses_the_belt_and_says_it_is_a_model",
    "micelle.belt_atoms":
        "test_ui_membrane_views.py::"
        "test_the_belt_is_apolar_transmembrane_side_chains",

    # --- drug_sites: the joined registry; every helper that decides a value
    "drug_sites.assess":
        "test_drug_sites.py::test_the_order_is_the_detectors_and_there_is_no_composite",
    "drug_sites.distinct_cavities":
        "test_drug_sites.py::test_distinct_cavities_counts_repeats_and_can_say_all_distinct",
    "drug_sites.walk_scored":
        "test_drug_sites.py::test_walk_scored_counts_exactly_the_pockets_it_passed_over",
    "drug_sites.mean_over_scored":
        "test_drug_sites.py::test_mean_over_scored_keeps_zero_distinct_from_unscored",
    "drug_sites.paralogue_conservation":
        "test_drug_sites.py::test_paralogue_conservation_has_a_positive_control_and_can_say_none",
    "drug_sites.state_volume":
        "test_drug_sites.py::test_state_volume_distinguishes_absent_from_unmodelled",
    "drug_sites.not_this_for":
        "test_drug_sites.py::test_not_this_names_what_is_weak_about_this_row",

    # drug_site_selectivity: the lining carried into PIEZO2 through the alignment
    "drug_site_selectivity.map_lining":
        "test_drug_site_selectivity.py::test_the_mapping_goes_through_the_alignment_and_not_the_residue_number",
    "drug_site_selectivity.selectivity_report":
        "test_drug_site_selectivity.py::test_a_candidate_with_too_little_readable_lining_gets_none",

    # lateral_portal / portals: the side openings, calibrated on a tiled
    # sphere with a hole whose radius trigonometry gives.
    "lateral_portal.aperture_through":
        "test_lateral_portal.py::test_a_hole_of_known_radius_is_measured_to_within_the_grid_step",
    "lateral_portal.portal_aperture":
        "test_lateral_portal.py::test_each_path_leaves_through_the_wall_it_was_asked_about",
    "portals.side_portals":
        "test_lateral_portal.py::test_the_side_openings_of_each_entry",
    "portals.band_geometry":
        "test_lateral_portal.py::test_a_band_is_bounded_by_its_residues_and_leaves_room_for_the_mouth",
    "portals.band_heights":
        "test_lateral_portal.py::test_a_band_is_bounded_by_its_residues_and_leaves_room_for_the_mouth",

    # parameter_effect
    "parameter_effect.measure_effect":
        "test_parameter_effect.py::test_a_parameter_with_no_effect_is_reported_as_such",
    "parameter_effect.probe_effects": "test_parameter_effect.py",
}
