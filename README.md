<!-- oobb-presentation:start -->
# OOBB wheel rail for M6 threaded rod

A modular 3D-printable two-track system for O-ring wheels, filament reels and small OOBB vehicles, joined with M6 threaded rod.

This is an entirely AI-generated coding project. The source code is largely unreadable by humans, but usable generated files are included. It is published so others can use their own AI tools to understand, modify and regenerate the design.

AI-generated CAD images and instructions. Errors possible.

## Summary

[![Bambu Lab RSP001 reel on a long 64 mm track with an R90 bend and M6 end nuts](presentation/images/thumbnails/hero_reel.png)](presentation/images/hero_reel.png)

The 64 mm example uses five straight sections before the R90 bend and three after it. The reel is the unchanged **Bambu Lab RSP001** model from the [OOMP 3D-printer catalogue](https://github.com/oomlout/oomp_three_d_printer_version_5), included here with [its source and provenance](source_file/presentation/). Both runs contain M6 threaded rods and retaining nuts at their free ends.

[![Four-wheel OOBB car with yellow hubs on a longer 60 mm track with end nuts](presentation/images/thumbnails/hero_car.png)](presentation/images/hero_car.png)

The 60 mm example shows an OOBB plate car with four black O-ring tyres and yellow hubs on five straight sections. The car illustrates the running arrangement; it is not an additional printable part in this catalogue.

## Details

Straight rails come in lengths **1, 3, 5, 10 and 15**: 14, 44, 74, 149 and 224 mm body lengths. Choose a single 14 mm rail, or a paired section at **60 mm (`oobb`)** or **64 mm (`filament_reel`)** groove-centre spacing. Paired sections have one connecting beam at the female end. Standard-height tracks have 0, 1, 3, 8 and 13 transverse M6 holes per rail respectively, on the internal rows.

**Taller tracks** are available in all 15 straight sizes. Their nominal depth is **34.5 mm** (34.75 mm printable), 15 mm above the original. The sole longitudinal M6 passage is at **22.5 mm** from the bottom. Cross-holes at **7.5 mm** cover **every 15 mm position**, including the first and last: 1, 3, 5, 10 and 15 holes per rail respectively. There are no upper cross-holes or lower longitudinal passage. Standard-height tracks keep their existing hole pattern.

**Solid-topped end stops** have the same standard rail envelope, foot, M6 passage and keys, with the groove filled in to stop the wheel. They are one unit long, in width 1 and width 4 at both 60 and 64 mm spacing. Raise standard rails, corners or stops by 15 mm when joining taller rails so their running grooves, bores and keys line up.

The running groove is **6 mm deep**, with an R3.5 root and 12 mm mouth, for wheels using **6 mm O-ring cord**. The M6 passage centre is 7.5 mm from the bottom; the web above the bore is 3 mm. Shared OOBB print clearance gives a Ø6.5 mm bore and 19.75 mm rail height. Lower corners and added mounting plates use R7 rounds.

Both gauges have an **R90 inner-radius 90° corner**, with either a full 10 × 10 OOBB plate or mounting tabs and internal braces. Tab M6 holes follow the 15 mm grid. Four outside-loading nut pockets start **15 mm behind the join faces**; their inner/outer rod passages run 75/90 mm through flat rear nut faces 65/80 mm behind the joins. Inner straight blocks are 60 mm and outer blocks 75 mm, each with a 5 mm rear pad. Exposed block and plate edges have R1.5 upper/lower rounding; plate plan corners use R7. Rail mating planes remain square. The blocks reach the rail lips for face-down printing. Rear nuts can clamp against these faces as an alternative to the captive pockets; cut rods long enough to reach the rear faces and allow for the nut thickness. Selected mounting holes remain on their original grid, but a vertical bolt cannot share a crossing with an installed longitudinal rod. The illustrated 400/250 mm rods use the captive pockets.

The corner **print models** include permanent **cross-path stepped relief** in the inverted trough. Repeated transverse ribs remain at 3 mm pitch, with 1.2 mm lands. A broad 4.8 × 1.8 mm recess closes at the first 0.2 mm step; a narrower 0.8 × 1.4 mm recess closes at 0.4 mm total depth. The openings change the short-span direction between steps. The first/last 30 mm of each arc remain smooth over the joins and nut pockets. Nominal `true` models retain the original groove. Each make-all run checks the actual Bambu extrusion directions against a smooth reference. [Toolpath comparison](presentation/qa/corner_bridge_comparison.png) · [Detailed checks](presentation/qa/corner_bridge_toolpaths.json) · [Reusable design and research notes](PRINTING_CROSS_PATH_RELIEF.md). Physical surface quality and running still require a trial print. Each corner includes `groove_relief.svg`; tune the `groove_relief_*` defaults or disable `corner_groove_relief` in populate.

All rails share female/male keys aligned to the running groove, with an R7 rounded-foot tongue projecting 3.5 mm into a matching full-width, open notch. Printable notch depth is 3.7 mm, including 0.2 mm clearance. Taller rails translate the complete key interface up 15 mm: the tongue starts 15 mm above their bottom and the notch spans Z=14.8–18.2 mm at the front. This raised notch opens to both sides; material below it is retained. The keyed lengths are 17.5, 47.5, 77.5, 152.5 and 227.5 mm; mounting-grid positions are unchanged. Use matching regenerated notches with the rounded-foot tongues. Straight sections print female/joined end down; corners print track-face-down.

The reel is shown on the straight approach. Smooth R90 cornering of a rigid reel, physical fits and load capacity remain to be tested.

[![Printed pieces for the 64 mm example track](presentation/images/thumbnails/printed_details.png)](presentation/images/printed_details.png)

Design brief: **Martin McDoozle**. CAD foundations, palette and presentation guidance: [OOBB by oomlout](https://github.com/oomlout/oomlout_oobb_version_5). Reel: OOMP `three_d_printer_filament_empty_bambu_lab_rsp001`; its source uses the Bambu envelope with illustrative internal details. Car deck: [OOBB 3 × 5 plate](https://github.com/oomlout/oomlout_oobb_part_plate_version_5/tree/main/parts/oobb_part_plate_basic_3_width_5_height_3_depth/). [Asset credits and hashes](source_file/presentation/provenance.json).

## Parts

[**Browse the printable rail catalogue**](navigation_oobb/oopp/part/wheel/rail/threaded_rod/). 41 designs, each with its full taxonomy ID, printable and nominal files, drawings, metadata and its own printer project.

### Upward turns for the Bambu Lab reel

[![Bambu reel in the 45° upturn](presentation/images/thumbnails/reel_upturn_45.png)](presentation/images/reel_upturn_45.png) [![Bambu reel in the 90° upturn](presentation/images/thumbnails/reel_upturn_90.png)](presentation/images/reel_upturn_90.png)

The groove rises to cradle a Ø200 mm reel. Its 2.2 mm tread bears on both sides of the groove, giving a 100 mm contact radius with a 100.177 mm floor radius. Choose the paired rails for a complete reel or one rail per flange for a custom mount. The reel can roll back. The upper end accepts another track section.

| Upturn | Reel fit and joins | Print |
| --- | --- | --- |
| [Upturn 45° · Ø200 mm · single rail](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_1_width_200_mm_diameter_45_degree/) | [Side view](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_1_width_200_mm_diameter_45_degree/rail_plan.svg) | [3MF](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_1_width_200_mm_diameter_45_degree/working.3mf) · [STL](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_1_width_200_mm_diameter_45_degree/3dpr.stl) |
| [Upturn 45° · Ø200 mm · 64 mm pair](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_4_width_200_mm_diameter_45_degree_filament_reel_64_mm_track_spacing/) | [Side view](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_4_width_200_mm_diameter_45_degree_filament_reel_64_mm_track_spacing/rail_plan.svg) | [3MF](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_4_width_200_mm_diameter_45_degree_filament_reel_64_mm_track_spacing/working.3mf) · [STL](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_4_width_200_mm_diameter_45_degree_filament_reel_64_mm_track_spacing/3dpr.stl) |
| [Upturn 90° · Ø200 mm · single rail](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_1_width_200_mm_diameter_90_degree/) | [Side view](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_1_width_200_mm_diameter_90_degree/rail_plan.svg) | [3MF](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_1_width_200_mm_diameter_90_degree/working.3mf) · [STL](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_1_width_200_mm_diameter_90_degree/3dpr.stl) |
| [Upturn 90° · Ø200 mm · 64 mm pair](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_4_width_200_mm_diameter_90_degree_filament_reel_64_mm_track_spacing/) | [Side view](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_4_width_200_mm_diameter_90_degree_filament_reel_64_mm_track_spacing/rail_plan.svg) | [3MF](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_4_width_200_mm_diameter_90_degree_filament_reel_64_mm_track_spacing/working.3mf) · [STL](parts/oopp_part_wheel_rail_threaded_rod_rail_turn_up_4_width_200_mm_diameter_90_degree_filament_reel_64_mm_track_spacing/3dpr.stl) |

Print flat base down. Both ends have 30 mm of straight track. Each takes a separate M6 rod with a side-loaded captive nut 15 mm inside, or a nut against the flat seat 60 mm inside. Keep insertion below 70 mm. Tune `turn_angles`, `turn_diameter`, `turn_tread` and `turn_clearance` in [populate](working_oomp_populate.py) for other rolling surfaces. The generator checks that the rear nut windows fit.

### Example track

[![Paired straight rail, length 5](presentation/images/thumbnails/oopp_part_wheel_rail_threaded_rod_rail_length_4_width_5_height_filament_reel_64_mm_track_spacing.png)](parts/oopp_part_wheel_rail_threaded_rod_rail_length_4_width_5_height_filament_reel_64_mm_track_spacing/)

For the pictured **64 mm example**, print **eight [length-5 paired straights](parts/oopp_part_wheel_rail_threaded_rod_rail_length_4_width_5_height_filament_reel_64_mm_track_spacing/)** and **one [tabbed R90 corner](parts/oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs/)**. These are existing printable designs repeated into longer runs.

| Hardware | Quantity | Preparation |
| --- | --- | --- |
| [M6 × 1000 mm threaded rod stock](https://github.com/oomlout/oomp_hardware_bolt_version_5/tree/main/parts/hardware_threaded_rod_m6_1000_mm_length/) | 2 | Cut to 400 mm for the five-section straight approach. |
| [M6 × 300 mm threaded rod stock](https://github.com/oomlout/oomp_hardware_bolt_version_5/tree/main/parts/hardware_threaded_rod_m6_300_mm_length/) | 2 | Cut to 250 mm for the three-section exit and nut overrun. |
| [M6 hex nut](https://github.com/oomlout/oomp_hardware_bolt_version_5/tree/main/parts/hardware_nut_m6/) | 8 | Four captive nuts in the corner and four retaining nuts at the free ends. |


Hardware links point to **[oomp_hardware_bolt](https://github.com/oomlout/oomp_hardware_bolt_version_5)**. [Complete example BOM (CSV)](presentation/parts.csv) · [Illustrated Parts sheet](presentation/pages/page-3.png).

## 3D Print

[**Open the printer-project catalogue**](output/main/). All 41 designs have individual `working.3mf` files; the combined catalogue has **5 files with 9, 9, 9, 9, 5 plates**. Each plate contains one selectable physical printed piece; print the example quantities above separately.

Bambu Lab P1S · 0.4 mm nozzle · teal PLA · 0.2 mm layers · 2 walls · 30% tri-hexagon infill · supports off. The supplied STL orientation is retained. Every delivered 3MF has passed Bambu Studio slicing. Inspect bridge quality and trial-fit the rod, nut pockets and keys.

[Plate/source/slicing records](output/main/plates.yaml) · [MakerWorld draft metadata](output/main/makerworld.yaml). Individual STL, SCAD, SVG and 3MF files are published in the part folders. Native STEP exports are currently disabled for the keyed geometry; prior native exports are historical.

Rebuild everything with:

```powershell
python action_make_all.py
```

Edit `working_oomp_populate.py` declarations, then rebuild through `working_oomp` → `working_scad` / `working_svg` → print projects → renders → documentation and taxonomy navigation. Dimensions, example quantities and render-run lengths are source-controlled inputs. Blender renders are cached by input hashes; editable scenes are in `presentation/scenes/`.

To repeat printer slicing after changing geometry or profiles, run `python working_3mf.py --slice`. [Build dependencies and stages](presentation/BUILDING.md) · [Digital validation and review](presentation/QA.md).

## Assembly

Build the pictured 64 mm track using the illustrated example guide.

| Layout and files | Browser guide | Printable PDF |
| --- | --- | --- |
| [64 mm straight-and-bend example](presentation/) | [Offline page viewer](presentation/assembly_instructions.html) | [Eight-page guide](presentation/assembly-guide.pdf) |
<!-- oobb-presentation:end -->
