"""The rest of the calibration register, split at the 500-line limit.

One register in two files, joined in ``calibration_register.py``: the guard in
``test_calibration.py`` reads the joined mapping, so an instrument is no less
required to have a calibration for living here.
"""

CALIBRATED_MORE = {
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
