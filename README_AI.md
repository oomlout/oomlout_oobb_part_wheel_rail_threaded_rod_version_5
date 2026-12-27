# Rebuilding the wheel rail

<!-- workshop:start -->
## Recreate the featured design

[Design](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/README.md) · [Part notes](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/README_AI.md) · [Edit inputs](config/part_details/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/working.yaml) · [Resolved record](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/working.yaml) · [Populated record](parts_source/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/working.yaml)

Full ID `oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit`

Input | Value
---|---
`catalogue_order` | `42`
`assembly_required` | `True`
`cut_stock` | `True`
`oobb_details.components.rail` | `oopp_part_wheel_rail_threaded_rod_rail_length_4_width_5_height_filament_reel_64_mm_track_spacing`
`oobb_details.components.corner` | `oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs`
`oobb_details.plate_gap_mm` | `4`
`hardware.use` | `Four captive nuts in the corner and four retaining nuts at the free ends.`
`hardware.ref` | `H3`
`hardware.oomp_id` | `hardware_nut_m6`
`guide.subtitle` | `Five sections into the R90 bend and three out`
`guide.end_allowance_mm` | `6`

Run from the repository root with Python 3.12 and OpenSCAD on PATH. The output goes to `build/recreate/` under this ID. This exports the committed geometry. Use the source workflow below after changing parameters.

```python
from pathlib import Path
import subprocess
import shutil

part = Path("parts") / "oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit"
output = Path("build") / "recreate" / part.name
output.mkdir(parents=True, exist_ok=True)
cad = shutil.which("openscad")
if not cad:
    raise FileNotFoundError("OpenSCAD")
files = [
    '3dpr.scad',
    'part_1/3dpr.scad',
    'part_2/3dpr.scad',
    'part_3/3dpr.scad',
    'part_4/3dpr.scad',
    'part_5/3dpr.scad',
    'part_6/3dpr.scad',
    'part_7/3dpr.scad',
    'part_8/3dpr.scad',
    'part_9/3dpr.scad',
]
for name in files:
    dst = output / Path(name).with_suffix(".stl")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([cad, "-o", str(dst), str(part / name)], check=True)
    assert dst.stat().st_size > 84, dst
```

To rebuild from the editable definition, run `python action_make_all.py --filter oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit` from the repository root. This updates published files and can also refresh shared indexes.

**Check the result** — Compare the inner and outer tracks, rod lengths and nut locations against the selected bend. Check the whole route for clearance. Measure the reel rim spacing. The example kit uses five approach sections and three on the exit side.

[Layout SCAD](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/3dpr.scad) · [Layout STL](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/3dpr.stl) · [Printer project](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/working.3mf) · [Plate assignments](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/plates.yaml) · [Cut sheet](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/cutting.pdf) · [Assembly PDF](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/assembly/assembly_instructions.pdf) · [First of 9 indexed pieces](parts/oopp_part_wheel_rail_threaded_rod_track_kit_filament_reel_64_mm_track_spacing_90_mm_inner_radius_5_approach_3_exit/part_1/)

## Rebuild the documentation

Edit the full-ID YAML in `config/part_details/` and preserve its taxonomy.

Edit [working_ai.yaml](working_ai.yaml) for descriptions, links and individual design notes. The [templates](showcase/templates/) control the layout. Install the documentation dependencies with `python -m pip install -r showcase/requirements.txt`.

Each design has its own `parts/<full-id>/README_AI.md`. Run `python working_showcase.py` to refresh the workshop sections and `python working_showcase.py --check` to detect drift. Run `python working_showcase.py --render` to rebuild the [Blender scene](presentation/scenes/hero_reel.blend).
<!-- workshop:end -->

Start with the [editable declarations](config/part_details) and the [environment notes](presentation/BUILDING.md).
Run `python action_make_all.py --slice` at the repository root for the complete catalogue, then `python working_review.py` to check delivery.
For an individual print project, use `python working_3mf.py --filter track_kit --slice` after the source meshes exist.

`working_oomp_populate.py` resolves the declarations and writes source metadata. `working_oomp.py` materialises the taxonomy folders.
The SCAD and SVG stages produce the geometry and drawings. `working_mesh.py` checks both recipe and output hashes.
The action stage verifies the meshes, builds printer projects, checks toolpaths and renders the guide and catalogue.

`working_track.py` packs eight length-5 straights and one tabbed corner. Preserve existing piece numbers when editing the kit.
`working_cut.py` checks rod engagement against the corner manifest before publishing the cut list.
Regenerate the complete catalogue after changing any component used by the kit.
