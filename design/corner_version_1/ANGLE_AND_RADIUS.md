# Corner angle and rolling radius

All spacings are groove centre to groove centre. Radius R means the track-pair midline; the inner radius is R − G/2 and the outer radius is R + G/2. Earlier SVG labels R90 refer to the inner groove, so their pair-midline radii are 120 mm (G60) and 122 mm (G64).

For a turn angle θ in radians, arc lengths are (R − G/2)θ and (R + G/2)θ. The outside wheel travels Gθ farther. Changing angle changes total travel but not the local outside/inside speed ratio.

For a rigid axle with equal effective wheel radii, take the common wheel peripheral speed to equal the pair-midline speed. The symmetric longitudinal mismatch is then ±G/(2R), normalized by midline speed. This is an ideal kinematic budget, not a rubber constitutive model or a measured slip threshold. For a chosen budget e, R ≥ G/(2e); round R − G/2 upward to the next 15 mm inner-radius step.

A 5% example gives inner R570 for G60 and inner R615 for G64. The number 5% is illustrative, not an established criterion for smooth running. Rubber hardness, load, contact deformation, friction and acceptable force still need measurements. The calculation assumes the axle stays radial and the grooves can guide it; steering forces and stability have not been validated.

If a wheel/rail profile can produce a rolling-radius difference Δr between the two ends of the axle, ideal no-slip rolling requires Δr = rG/R, where r is the mean effective wheel rolling radius. Hence R ≥ rG/Δr_available is a geometric bound, not proof that a particular profile will generate that difference. The Ø6 cord does not establish the available useful rolling-radius range. Wheel size, rim support and actual tyre/rail contact positions are needed. See [Wheels and Bogies](https://www.railway-technical.org/whlbog.shtml) for the railway rolling-radius principle.

For entry heading +X and a left circular turn up to 90°, let a = inner groove radius − 7 and b = outer groove radius + 7. With straight inlet length u and outlet length v, the pair's rail-body bounding width is b sinθ + u + v cosθ, and its height is b − a cosθ + v sinθ. These include the 14 mm rail width and squared connector ends, but no mounting bosses, webs or external hardware. The rail bands are planar projections of the existing cross-section.

A 10 × 10 OOBB plate is 149 mm square using 15 mm pitch minus 1 mm. Its ten hole-centre positions span 135 mm, with 7 mm edge margins. The drawing's grid illustrates that spacing, without authorizing holes through a future rail support.

The earlier R90 quarter-turn needs 157 × 157 mm (G60) or 161 × 161 mm (G64) before tangent ends. Outer groove radius 150 mm was not a complete 10 × 10 plate footprint. At 22.5°, R90 fits in 60.1 × 80.3 mm / 61.6 × 84.3 mm. Increasing inner radius to R240 and adding 15 mm straight ends gives 146.3 × 97.5 mm / 147.9 × 101.5 mm. These are outline fits with little margin; mounting bosses or connector clearances can require a larger plate.

Constant-radius paths remain circular arcs at 22.5°. What becomes more involved is the interface: the exit heading rotates by 22.5°, and its coordinates are generally off the original 15 mm square lattice. A rotated module interface or adapter must be planned. Smoother curvature transitions can also be explored later; they are not part of these constant-radius diagrams.

Regenerate with `python working_corner_angles.py`, or through `working_svg` / `action_make_all.py`. Corner CAD remains disabled during planning.
