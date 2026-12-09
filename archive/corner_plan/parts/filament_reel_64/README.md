# corner_version_1 — filament_reel

Planning record, not a printable part. Track spacing is **64 mm from groove centre to groove centre**. Both future rails retain the agreed 14 mm wide section and 6 mm groove depth.

[Plan SVG](corner_plan.svg) · [Derived dimensions](corner_plan.json) · [Taxonomy and defaults](working.yaml) · [Radius comparison](../../design/corner_version_1/radius_options.svg)

The first drawing illustrates a 90° turn with inner groove centreline R90. Candidates are R60, R75, R90, R105 and R120; the final radius and connector arrangement are undecided. Outer radius is inner radius plus track spacing. The inner reference stays on the 15 mm grid; exact 64 mm spacing leaves the outer track 4 mm off that grid.

The vehicle is a single rigid axle or filament reel. The outside wheel travels farther on a curve, so equal rolling radii require slip. The comparison uses an example mean rolling diameter of 100 mm to calculate the radius difference required for ideal no-slip rolling; this is not a confirmed reel size or a claim that the Ø6 cord can provide that difference. Reel diameter and the threaded-rod-to-corner connection remain to be specified. Straight threaded rod cannot follow the curve; tangent end sockets or separate supports need planning.

`run_scad` and `run_solidcraft` are false until geometry is approved. Population declares the family; `working_oomp` creates this full-ID folder; `working_svg` calls `working_corner_plan` to regenerate the plan. `python action_make_all.py` retains this flow without attempting missing corner CAD routines.
