# Rebuilding the wheel rail

Start with the [editable declarations](../../config/part_details/oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs/working.yaml) and the [environment notes](../../presentation/BUILDING.md).
Run `python action_make_all.py --slice` at the repository root for the complete catalogue, then `python working_review.py` to check delivery.
For an individual print project, use `python working_3mf.py --filter oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs --slice` after the source meshes exist.

`working_oomp_populate.py` resolves the declarations and writes source metadata. `working_oomp.py` materialises the taxonomy folders.
The SCAD and SVG stages produce the geometry and drawings. `working_mesh.py` checks both recipe and output hashes.
The action stage verifies the meshes, builds printer projects, checks toolpaths and renders the guide and catalogue.

`working_track.py` packs eight length-5 straights and one tabbed corner. Preserve existing piece numbers when editing the kit.
`working_cut.py` checks rod engagement against the corner manifest before publishing the cut list.
Regenerate the complete catalogue after changing any component used by the kit.
