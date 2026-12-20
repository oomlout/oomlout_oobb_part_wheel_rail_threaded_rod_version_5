# Cross-path relief for inverted troughs: design and verification notes

Recorded 2026-12-12 for Martin McDoozle, in `oomlout_oobb_part_wheel_rail_threaded_rod_version_5`.

**Current conclusion:** longitudinal saw teeth alone did not justify a claim of better printing. The revised corner uses transverse ribs and stepped recesses. Actual Bambu Studio extrusion paths change in the intended direction, but improved surface finish and rolling remain physically untested.

**2026-12-15 catalogue revision:** the interlock is now an R7 rounded-foot tongue with 3.5 mm projection and a matching full-width open notch (3.7 mm printable depth with clearance). Taller rails preserve the raised, groove-aligned interface but their notch opens to both sides. Lengths 10 and 15 bring the catalogue to 37 designs. The 25-design counts and unchanged-mesh statement below describe the original 2026-12-12 relief experiment. The trough relief itself is unchanged. See [current rail dimensions](RAIL_BUILDING.md).

This is a reusable engineering record. Its dimensions and measured results belong to this project; they are starting points for another project, not universal printer settings.

## Problem and agreed constraints

The R90 corners print track-face-down. Their rail lips and lip-level mounting material sit on the bed, while the concave running trough closes above it. The user reported poor printing near the trough root and requested geometry similar in purpose to the OOBB nut overhang feature.

The requested relief is **permanent**, not breakaway support. Retain the original running envelope on lands, protect joins and nut pockets, and regenerate through populate → working_oomp → working_scad → make-all.

| Existing dimension | Value |
| --- | --- |
| Rail body width | 14 mm |
| Groove depth | 6 mm |
| Circular root radius / mouth width | R3.5 / 12 mm |
| Corner inner radius | 90 mm |
| Groove-centre spacing | 60 mm `oobb`, or 64 mm `filament_reel` |
| Outer radius | 150 or 154 mm |
| Nominal / printable body height | 19.5 / 19.75 mm |
| Printable M6 passage | Ø6.5, centre 7.5 mm above assembled bottom |
| Original conservative web below groove | 3 mm |
| Join boss / nut front distance | 30 mm long / 15 mm behind join face |

The 6 mm wheel dimension in the brief is the O-ring section/chord diameter, **not the rolling wheel diameter**. Different rolling wheel sizes are expected.

## Why the first proposal was withdrawn

The first relief proposal used four shallow longitudinal V channels, about 0.3 mm deep. They followed the curved rail. Seeing teeth in a cross-section did not establish that the printer would lay short, anchored lines across the trough: the slicer could still follow long curved perimeters.

The user correctly questioned the missing cross-path geometry. That proposal was withdrawn. Do not copy it or describe it as a proven print improvement. The current A/B comparison is **smooth geometry versus revised cross-path geometry**, not a physical print comparison or a retained test of the V channels.

The useful evidence is the direction, span and anchoring of deposited filament. A serrated CAD section alone is insufficient.

## What the OOBB helper actually does

The shared source inspected was `oomlout_oobb_version_5/components/oobb_overhang/working.py`, used by the nut primitive with `overhang=True`.

It emits two thin rectangular cuts in `3dpr` mode. At the inspected revision, each is 0.3 mm high: the first footprint is rectangular and the next square, offset by one layer. Its `m6` footprints are 5.75 × 10 mm and 5.75 × 5.75 mm. This is stepped hole-closing geometry, rather than a generic saw-tooth generator. The corner nut pockets retain that shared helper.

The trough needs repeated cells oriented along a curve, so its revised relief uses OOBB cube cutters in the project's corner routine. Its 0.2 mm steps match the delivered profile rather than copying the helper's fixed 0.3 mm height.

Sequential bridging creates intermediate edges before closing the next opening; changing direction between stages is an established counterbore technique. That informed this experiment but does not validate its running surface. See [Hackaday's explanation of sequential overhangs](https://hackaday.com/2023/05/28/3d-printing-bores-without-support/).

## Current geometry and editable defaults

Use local `u` across the rail, radially, and `v` along the track, tangentially. Repeat cells along each groove centreline.

| Default in populate/dimensions | Value | Meaning |
| --- | --- | --- |
| `corner_groove_relief` | `True` | Active only in `3dpr` mode |
| `groove_relief_pitch` | 3.0 mm | Cell spacing along the arc |
| `groove_relief_land` | 1.2 mm | Retained transverse rib width along the arc |
| `groove_relief_width` | 4.8 mm | Broad opening across the root |
| `groove_relief_step_height` | 0.2 mm | Broad recess depth below original root |
| `groove_relief_cross_width` | 0.8 mm | Nested opening across the root |
| `groove_relief_cross_length` | 1.4 mm | Nested opening along the track |
| `groove_relief_depth` | 0.4 mm | Total nested recess depth |
| `groove_relief_end_margin` | 30 mm | Smooth arc length at each end |

The broad opening is `4.8 × (3.0 − 1.2) = 4.8 × 1.8 mm`; the nested opening is `0.8 × 1.4 mm`. Their geometrical short axes turn 90 degrees. Transverse ribs interrupt continuous curved perimeters and provide material for later layers. Actual extrusion direction still depends on slicing.

Both cutters extend upward through the original groove void. Their assembled floors are `groove_floor − 0.2` and `groove_floor − 0.4`. They remove material; nothing projects above the nominal running envelope. This is a permanent interrupted contact surface, not a continuously smooth groove.

The first/last 30 mm remain smooth, protecting joins, keys, nut roofs and rod clearances. Conservative retained web is `3.0 − 0.4 = 2.6 mm`; validation rejects settings leaving less than 2 mm.

Only the four printable corners change: both gauges, each with `base_plate` or `mounting_tabs`. The taxonomy pattern is `oopp_part_wheel_rail_threaded_rod_corner_version_1_<family>_<spacing>_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_<mount_style>`. The 21 other printable designs and all nominal meshes remain unchanged.

![Plan and section of the permanent relief](presentation/qa/corner_relief_section.png)

## Geometry equations and print coordinates

For root radius `r`, groove depth `d`, assembled floor `F`, and transverse coordinate `u` within the circular portion:

```text
assembled root:   z(u) = F + r − sqrt(r² − u²)
print transform:  (x, y, z) → (x, −y, H − z)
inverted roof:    z_print(u) = d − r + sqrt(r² − u²)
```

The root centre closes at mathematical print height `d = 6 mm`. Recess boundaries extend that locally to 6.2 and 6.4 mm. Sliced layers sample the mesh; those boundaries are not exact nozzle contact heights.

For quarter-circle radius `R`, protected end margin `m` and pitch `p`:

```text
usable length L = R·π/2 − 2m
cell count n    = floor(L/p)
cell i distance = m + (L − np)/2 + (i + 0.5)p
cell angle θ    = distance/R
cell centre     = (R cos θ, R sin θ)
```

Rotate each radial/tangent cutter by `θ`. Pitch is measured along the arc, so the two rails have different angular increments. Both relief heights must be integer multiples of the print layer height; the toolpath stage rejects a mismatch.

## Actual slicing evidence

The comparison uses Bambu Studio **02.09.02.65**, the delivered P1S 0.4 mm nozzle profile at **0.2 mm layers**, with supports disabled. The embedded profile has zero top/bottom shell layers: inspect its walls/infill rather than assuming default solid skins. Reslice when transferring to another profile.

`working_corner_toolpaths.py` slices all four corners and creates a smooth 60 mm tabbed reference from the same recipe, changing only `corner_groove_relief=False`. The reference stays under ignored `build/`, outside the printable catalogue.

The checker reads positive-extrusion G1/G2/G3 moves, respects G90/G91 and M82/M83/G92, reconstructs arcs in segments no longer than 0.15 mm, and restores assembly coordinates. Segment midpoints must be within a 2.1 mm radial band of a root and beyond the first/last 33 mm of arc. Crosswise means within 30 degrees of the local radial axis; tangent and diagonal directions are counted separately.

The early metric covers print layers 5.6, 5.8 and 6.0 mm. It is a **direction-coverage indicator**, not a measurement of sag, strength, surface quality or anchoring of every strand.

| Model | Early crosswise share of selected extrusion length |
| --- | --- |
| Smooth 60 mm mounting-tabs reference | 0.0% |
| 60 mm full base plate | 62.8% |
| 60 mm mounting tabs | 62.8% |
| 64 mm full base plate | 63.1% |
| 64 mm mounting tabs | 63.1% |

The gate requires at least 15% for each corner and over a 10 percentage-point increase over the smooth reference for the representative corner. These are regression thresholds for this recipe, not established limits for successful printing. The plot also shows the 6.2 and 6.4 mm closing stages.

![Actual smooth/revised extrusion paths](presentation/qa/corner_bridge_comparison.png)

The [JSON report](presentation/qa/corner_bridge_toolpaths.json) records per-layer lengths and project/G-code hashes. Regenerated results take precedence over these rounded values.

### Verification traps found

1. **Stale printer projects:** a Windows file lock briefly prevented an archive replacement. Three old 3MFs no longer matched their new STLs, giving a misleading comparison. Regeneration resolved it. The checker now verifies STL hashes against `plates.yaml` and each 3MF against its index before accepting cached slicing. A successful slice can still be stale.
2. **Nozzle offset:** the profile declares `extruder_offset = 0x2`. Raw nozzle coordinates differ from model-bed coordinates by 2 mm in Y. Using only 3MF/STL bounding-box translation misplaced the root sampling region. The checker now subtracts the nozzle offset from that translation. Preliminary percentages from before this correction are superseded by the table above. Inspection explicitly requires a single-nozzle offset record.
3. **Curved moves:** a G2/G3 move's endpoint chord must not be counted as a straight crosswise bridge. Reconstruct its arc before classifying direction.

## Physical limits and the next useful experiment

No physical print or rolling test of this relief has been performed. The evidence establishes changed toolpaths and checked geometry. It does not establish better finish, absence of droop, wear life, acceptable noise, load capacity, or smooth R90 cornering with a rigid axle.

Permanent recesses trade continuous contact for lands. A rough two-dimensional rigid-wheel estimate for spanning gap `g` is `δ = Rw − sqrt(Rw² − (g/2)²)`. For `g = 1.8 mm`, descent is about 0.041, 0.020 and 0.008 mm for rolling radii 10, 20 and 50 mm. This ignores O-ring deformation, three-dimensional contact, the stepped floor and track curvature; it is not a rolling simulation. `Rw` is not the 3 mm O-ring section radius.

The useful next test compares smooth and relieved samples using the same orientation, filament and profile, then checks the root, nut fit and rolling with the intended wheels. Record those conditions before tuning pitch or depth. Bridge flow, speed and cooling also depend on printer/material; [Prusa's bridging guide](https://help.prusa3d.com/article/poor-bridging_1802) recommends test prints for tuning them.

## Source map and rebuilding

| File | Responsibility |
| --- | --- |
| [working_oomp_populate.py](working_oomp_populate.py) | Editable defaults and corner declarations |
| [working_corner.py](working_corner.py) | Dimensions, safe bounds, cell placement |
| [working_scad.py](working_scad.py) | `get_corner_version_1`: nested OOBB cutters in print mode |
| [working_corner_relief.py](working_corner_relief.py) | Per-part `groove_relief.svg` plan/section |
| [working_corner_publish.py](working_corner_publish.py) | Mesh probes, manifests, printable-geometry renders |
| [working_corner_toolpaths.py](working_corner_toolpaths.py) | Hashes, slicing cache, reference, analysis and plot |
| [working_action.py](working_action.py) | Publish → 3MF → toolpaths → presentation → documentation |
| [tests/test_corner_relief.py](tests/test_corner_relief.py) | Activation, geometry, placement and G-code checks |
| [CORNER_BUILDING.md](CORNER_BUILDING.md) | Wider corner/interface context |

Run from this project root with the existing OOBB/project-base environment, OpenSCAD, Bambu Studio and Blender. Presentation/review dependencies are in [requirements_presentation.txt](requirements_presentation.txt).

```powershell
python -m unittest discover -s tests
python -c "import action_make_all; action_make_all.main(slice_profiles=True)"
python working_review.py
```

For a toolpath-only recheck after regenerating printer projects:

```powershell
python working_corner_toolpaths.py
```

Edit defaults in populate/dimensions, never just generated STL/YAML. Keep named empty dictionary lists and explicit `.append(...)` entries, with editable `**kwargs` defaults at routine tops. Full taxonomy outputs must remain rebuildable without an AI session.

`corner_groove_relief=False` selects a smooth print model through the normal pipeline. `validate_bridge_toolpaths=False` explicitly skips the toolpath stage; it is not a validation pass. G-code caches are keyed by 3MF hash. The smooth reference cache also incorporates the recipe and construction source. A physical test remains separate regardless of cache status.

## Handoff to another project

Suggested instruction to a future collaborator:

> Read `PRINTING_CROSS_PATH_RELIEF.md` from the wheel-rail project. Its key finding is that longitudinal serrations did not justify a printability claim; transverse ribs and stepped openings changed actual sliced directions. Adapt geometry and layer heights to this project, protect functional interfaces and minimum walls, verify current source hashes and nozzle coordinates, and compare actual extrusion paths against a smooth reference. Preserve the populate / working_oomp / working_function / make-all workflow. Treat these dimensions as one starting point checked in a slicer, and distinguish that evidence from physical print and running results.

When sharing outside this repository, include this Markdown file, its two linked PNGs and JSON report. The reasoning and numerical tables remain readable without those attachments.
