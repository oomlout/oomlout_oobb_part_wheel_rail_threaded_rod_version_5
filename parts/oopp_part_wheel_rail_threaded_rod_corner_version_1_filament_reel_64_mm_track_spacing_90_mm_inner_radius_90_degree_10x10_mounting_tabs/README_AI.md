# Rebuilding the wheel rail

<!-- workshop:start -->
## Recreate this design

[Design](README.md) · [Edit inputs](../../config/part_details/oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs/working.yaml) · [Resolved record](working.yaml) · [Populated record](../../parts_source/oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs/working.yaml) · [Project workflow](../../README_AI.md)

Full ID `oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs`

Input | Value
---|---
`catalogue_order` | `35`
`assembly_required` | `False`
`cut_stock` | `False`
`oobb_details.base_depth` | `3`
`oobb_details.base_units` | `10`
`oobb_details.corner_angle` | `90`
`oobb_details.corner_groove_relief` | `True`
`oobb_details.corner_radius` | `7`
`oobb_details.corner_radius_candidates` | `[60, 75, 90, 105, 120]`
`oobb_details.corner_radius_inner` | `90`
`oobb_details.corner_radius_reference` | `inner_groove_centreline`
`oobb_details.depth` | `19.5`
`oobb_details.edge_radius` | `1.5`
`oobb_details.end_keys` | `True`

Run from the repository root with Python 3.12 and OpenSCAD on PATH. The output goes to `build/recreate/` under this ID. This exports the committed geometry. Use the source workflow below after changing parameters.

```python
from pathlib import Path
import subprocess
import shutil

part = Path("parts") / "oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs"
output = Path("build") / "recreate" / part.name
output.mkdir(parents=True, exist_ok=True)
cad = shutil.which("openscad")
if not cad:
    raise FileNotFoundError("OpenSCAD")
files = ['3dpr.scad']
for name in files:
    dst = output / Path(name).with_suffix(".stl")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([cad, "-o", str(dst), str(part / name)], check=True)
    assert dst.stat().st_size > 84, dst
```

To rebuild from the editable definition, run `python action_make_all.py --filter oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs` from the repository root. This updates published files and can also refresh shared indexes.

**Check the result** — Compare the inner and outer tracks, rod lengths and nut locations against the selected bend. Check the whole route for clearance.

[Layout SCAD](3dpr.scad) · [Layout STL](3dpr.stl) · [Printer project](working.3mf) · [Plate assignments](plates.yaml)
<!-- workshop:end -->

Start with the [editable declarations](../../config/part_details/oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs/working.yaml) and the [environment notes](../../presentation/BUILDING.md).
Run `python action_make_all.py --slice` at the repository root for the complete catalogue, then `python working_review.py` to check delivery.
For an individual print project, use `python working_3mf.py --filter oopp_part_wheel_rail_threaded_rod_corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs --slice` after the source meshes exist.

`working_oomp_populate.py` resolves the declarations and writes source metadata. `working_oomp.py` materialises the taxonomy folders.
The SCAD and SVG stages produce the geometry and drawings. `working_mesh.py` checks both recipe and output hashes.
The action stage verifies the meshes, builds printer projects, checks toolpaths and renders the guide and catalogue.

`working_track.py` packs eight length-5 straights and one tabbed corner. Preserve existing piece numbers when editing the kit.
`working_cut.py` checks rod engagement against the corner manifest before publishing the cut list.
Regenerate the complete catalogue after changing any component used by the kit.
