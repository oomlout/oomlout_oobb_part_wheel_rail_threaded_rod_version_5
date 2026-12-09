# Rail generation

Run `python action_make_all.py` from this project directory. This declares all nine straight parts (single rails and paired rails at 60/64 mm spacing, each in lengths 1, 3 and 5), materializes their full taxonomy IDs through OOMP, builds SCAD and STL, draws the sections and mounting plans, verifies the meshes, renders the catalogue using the shared OOBB presentation tooling, and builds enabled native CAD/STEP variants from the same SCAD routines. No AI service is called.

The lengths are `height * 15 - 1`: height 1 is 14 mm, height 3 is 44 mm, and height 5 is 74 mm. Width 1 is 14 mm. The literal user-requested taxonomy prefix is `oopp_part_wheel_rail_threaded_rod`; the sixth segment, `rail_length`, dispatches to `working_scad.get_rail_length`.

Width 4 means a **60 mm groove-centre spacing**, matching the `oobb` corners. There are two 14 mm rails, centred at X = −30 and +30 mm, giving a **74 mm outer width** rather than a 59 mm rectangular plate. The paired parts use IDs `..._rail_length_4_width_{1|3|5}_height`. All lengths have **one connecting beam at the negative-Y end only**, flush with the rail lips. It is 14 mm wide along Y and 3 mm thick, with a 0.25 mm hidden bond into each inner rail wall. Its centre row is Y = −(height − 1) × 15 / 2: 0, −15 or −30 mm. The three beam M6 holes are at X = −15, 0, +15 mm, on the same 15 mm grid as the corners. Paired print files stand upright on the joined end: both rail ends and the beam's end face begin on Z=0. Lengths 3/5 have no far-end beam.

The same width-4 family also has **64 mm `filament_reel` variants** in all three lengths, with rail centres at X = −32 and +32 mm and a **78 mm overall width**. Their full IDs append `filament_reel_64_mm_track_spacing` to the width/height ID, preserving the existing 60 mm IDs. `rail_track_spacing_filament_reel=64` is an editable population default. Only the rail separation and beam span change: beam M6 centres stay on the global 15 mm grid, and side-hole rows, groove profile and print orientation match the 60 mm versions. Renders, SVG plans and catalogue rows label the gauge explicitly.

Every track, including both rails of paired pieces and both tracks of each corner, has the same underside end key. The negative-Y start of a straight rail has a bottom-open female pocket; the positive-Y finish has a tongue projecting **2 mm** beyond the body. Body lengths stay 14/44/74 mm, while overall keyed lengths are **16/46/76 mm**. This adds no gap between the mating body faces and does not move any OOBB hole centres. Corner start faces (Y=0) are female; finish faces (X=0) are male along the outgoing tangent.

Default tongues are **6 mm wide**, start **1 mm above the bottom**, and have a **2 mm high root** tapering to the tip along a **2 mm projection**. The upper slope is 45° at defaults, making a progressive overhang when the corner prints track-face-down; upright straight rails print the tongue at the top. A 2 mm anchor extends into the body. Print sockets are **6.4 mm wide**, **2.2 mm deep**, open underneath, and have their roof at **Z=3.2 mm**: 0.2 mm per-side/top/back clearance. Nominal sockets use zero added clearance. At print dimensions, at least 1.05 mm remains below the longitudinal M6 bore. The corner nut pockets now start 15 mm behind the join face, leaving 12.8 mm after the key socket. All interfaces need a physical fit check.

Population defaults `end_keys`, `key_width`, `key_height`, `key_bottom`, `key_depth`, `key_anchor` and `key_print_clearance` declare the interface; `working_rail.dimensions` validates it. `working_end_key.append_key` constructs the common OOBB polygon/cube geometry for straight and curved ends. Every folder includes `end_key.svg`, showing the tongue and bottom-open socket. Exported mesh probes sample matching tongue/socket volumes at multiple positions, in addition to checking retained socket roofs and corner nut separation.

**Both widths** have transverse M6 side holes on internal rows only. Length 1 has none, length 3 has one at Y = 0, and length 5 has three at Y = −15, 0, +15 mm, per rail. Their axes run along X at Z = 7.5 mm, intersecting each longitudinal rod bore. Both sides open through; there are no added nut pockets. The first and last unit rows remain undrilled. Shared OOBB sizes are Ø6 nominal and Ø6.5 printable. `side_holes`, `rail_track_spacing`, `beam_width` and `beam_depth` are population defaults; more geometry defaults live in `working_rail.dimensions`.

Edit the visible keyword defaults at the top of `working_oomp_populate.main` and rebuild. The defaults in `working_rail.dimensions` support direct recipe use. `working_scad.get_rail_length` constructs the part using OOBB cylinders, a cube, a tangent polygon cutter and mode-specific rotation groups. The rounded base and groove root are cylindrical surfaces, not sampled polygon approximations.

| Parameter | Default | Meaning |
| --- | ---: | --- |
| `groove_depth` | 6 | Lip-to-floor depth in mm |
| `groove_radius` | 3.5 | Root radius around the Ø6 O-ring cord |
| `groove_mouth` | 12 | Width between the lips |
| `hole_centre_height` | 7.5 | Bore centre above the bottom |
| `hole_diameter` | 6 | Nominal rod bore |
| `hole_diameter_print` | null | Null uses the shared OOBB M6 diameter allowance; currently +0.5 mm |
| `web` | 3 | Vertical material from bore crown to groove floor |
| `corner_radius` | 7 | Both lower corners; must equal half the body width |

Body height is derived from the actual bore radius, centre elevation, web and groove depth. It is 19.5 mm nominal and 19.75 mm in the default printable model. Raising the printable groove by 0.25 mm preserves the complete 3 mm web above the clearance bore. Set `hole_diameter_print=6` if an exact Ø6 print bore and 19.5 mm printable body are required.

`true.stl` / `true.scad` use assembled axes: width X, length Y, height Z, bottom Z=0. Every straight `3dpr.stl` / `3dpr.scad` rotates 90° about X and translates by half the body length in Z: length runs along Z, with the female negative-Y end on the bed. Print height is body length plus the 2 mm tongue. For paired rails, this is the joined end; the beam rises only through the first 14 mm, leaving no suspended upper beam. Paired metadata declares `beam_layout=single_end`, `beam_end=negative_y`, and `print_orientation=end_on_bed`. Each file is an individual connected part. No support is modelled. Corner print orientation remains track-face-down. Minimum corner radius, wheel retention, printed rod/key fit and loads are not established by these digital files.

The native route publishes `<mode>.solidcraft`, `<mode>.step`, `<mode>_solidcraft.stl`, `<mode>_solidcraft.png` and a manifest in each part folder. `solidcraft/config.json` selects the shared helper and its Python environment. `working_cad.py` and the existing build entry points retain project-base routing.

Native export is disabled for all keyed rails. The native health checker rejected Boolean retries on the keyed foot (tool displacement about 0.000047 mm / rotation 0.000002 radians), including a retry that completed the rail body before joining the tongue. These variants declare `run_solidcraft=False` and `native_export_status=disabled_keyed_foot_boolean_failure`. Their SCAD/STL outputs remain enabled and verified. `native_keyed_rails=True` permits an experimental native retry after backend repairs; complex intersecting-bore variants additionally require `native_intersecting_bores=True`. Earlier native/STEP files that lack the keys were archived under `archive/native_before_end_keys/`, including navigation copies. They are not current deliverables. Previous intersecting-bore failures and pre-side-hole files remain historical under `archive/native_before_side_holes/`.

`working_svg.main` writes `section_true.svg`, `section_3dpr.svg` and `rail_plan.svg` from the same dimensional contract. Sections show the typical profile of one rail away from transverse holes, even for the print variant; plans show both rails, beams, grid holes and hidden side bores. Earlier files under `design/` are discussion history.

`working_action.main` publishes part READMEs, the project README and teal `rail_presentation.png` sheets. It calls the shared base's `presentation/scripts/render_catalogue.py` and sheet compositor, retaining the OOBB palette and layout. Render cache keys include the source STL and renderer hashes. Any explicitly enabled native CAD variant rebuilds every run; keyed variants currently opt out. The supplied scaffold sample was archived under `template/seed_parts/` and is excluded from active population.

## Validation

`python -m unittest discover -s tests -v` checks build routing, population and dimensional invariants. `python -X utf8 -m unittest discover -s webserver/tests -v` checks the inherited local browser application; UTF-8 avoids Windows redirected-console encoding errors in its progress bar.

`working_publish.verify_all()` runs during make-all before native generation. It checks the exported SCAD meshes, not just source values: one closed consistently wound solid, envelope, both groove-centre positions, bore diameter/elevation, unchanged profiles/webs away from side holes, volume bounds, upright print bed position, transverse-to-longitudinal bore intersections, solid skipped end rows, beam holes and retained beam material, plus an open middle/far end on lengths 3/5. Results are written to `build/rail_validation.json`.

`python -c "import working_publish; working_publish.verify_all(include_native=True)"` verifies the 18 SCAD straight meshes and any enabled native straight variants. The current keyed configuration enables no native variants; the corner action separately checks eight SCAD meshes. STEP/native errors on an experimentally enabled part still fail make-all. Digital checks do not establish physical fit.

This project requires the shared OOBB/OOMP Python libraries on the generator Python path, OpenSCAD, Blender, NumPy, Trimesh, Shapely, Pillow and PyYAML. The configured native helper supplies SolidCraft. See `CAD_BUILDING.md` for the inherited backend configuration.
