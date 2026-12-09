"""Constant-radius sector footprints and rigid-axle rolling calculations."""
import json
import math
from pathlib import Path

from working_corner_plan import header, text


def geometry(**kwargs):
    radius_inner = kwargs.get("radius_inner", 90)
    spacing = kwargs.get("spacing", 64)
    angle_degrees = kwargs.get("angle_degrees", 22.5)
    rail_width = kwargs.get("rail_width", 14)
    tangent_in = kwargs.get("tangent_in", 0)
    tangent_out = kwargs.get("tangent_out", 0)
    plate_units = kwargs.get("plate_units", 10)
    pitch = kwargs.get("pitch", 15)
    allowance = kwargs.get("allowance", 1)
    target_mismatch = kwargs.get("target_mismatch", .05)
    rolling_diameter = kwargs.get("rolling_diameter", 100)

    for value in (radius_inner, spacing, angle_degrees, rail_width, plate_units,
                  pitch, target_mismatch, rolling_diameter):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Dimensions and target mismatch must be positive finite values")
    if not 0 < angle_degrees <= 90 or tangent_in < 0 or tangent_out < 0 or radius_inner <= rail_width / 2:
        raise ValueError("This footprint model supports 0–90 degree arcs and nonnegative tangent lengths")
    angle = math.radians(angle_degrees)
    inner_edge = radius_inner - rail_width / 2
    outer = radius_inner + spacing
    outer_edge = outer + rail_width / 2
    midline = radius_inner + spacing / 2
    # Entry tangent points along +X; parallel rails turn left around C=(0,Rmid).
    minimum_x = -tangent_in
    maximum_x = outer_edge * math.sin(angle) + tangent_out * math.cos(angle)
    minimum_y = midline - outer_edge
    maximum_y = midline - inner_edge * math.cos(angle) + tangent_out * math.sin(angle)
    width, height = maximum_x-minimum_x, maximum_y-minimum_y
    plate = plate_units * pitch - allowance
    target_midline = spacing / (2 * target_mismatch)
    target_inner = math.ceil(max(0, target_midline-spacing/2) / pitch) * pitch
    return {
        "radius_inner_mm": radius_inner, "radius_outer_mm": outer,
        "radius_midline_mm": midline, "spacing_mm": spacing,
        "angle_degrees": angle_degrees, "rail_width_mm": rail_width,
        "tangent_in_mm": tangent_in, "tangent_out_mm": tangent_out,
        "bounds_mm": [minimum_x, minimum_y, maximum_x, maximum_y],
        "footprint_mm": [width, height], "plate_mm": plate,
        "fits_outline_only": width <= plate and height <= plate,
        "extra_outer_arc_travel_mm": spacing * angle,
        "outer_inner_speed_ratio": outer / radius_inner,
        # Symmetric idealized scrub demand, normalized by pair-midline speed.
        # This is a kinematic quantity, not a tested rubber smoothness threshold.
        "per_tyre_midline_mismatch": spacing / (2 * midline),
        "required_rolling_radius_difference_mm": rolling_diameter / 2 * spacing / midline,
        "example_mean_rolling_diameter_mm": rolling_diameter,
        "target_mismatch": target_mismatch,
        "target_inner_radius_rounded_to_grid_mm": target_inner,
        "target_midline_radius_after_rounding_mm": target_inner + spacing/2,
        "exit_heading_on_square_grid": math.isclose(angle_degrees, 90),
    }


def drawing(**kwargs):
    scale = kwargs.get("scale", 2)
    spacing = kwargs.get("spacing", 64)
    ddict_cases = []
    ddict_cases.append({"title": "90° · R90 inner", "angle_degrees": 90, "radius_inner": 90, "tangent_in": 0, "tangent_out": 0})
    ddict_cases.append({"title": "22.5° · R90 inner", "angle_degrees": 22.5, "radius_inner": 90, "tangent_in": 0, "tangent_out": 0})
    ddict_cases.append({"title": "22.5° · R240 inner", "angle_degrees": 22.5, "radius_inner": 240, "tangent_in": 15, "tangent_out": 15})
    svg = header(width=1400, height=1050, title="Angle and radius on a 10 by 10 OOBB plate")
    svg += text(45, 52, "A smaller angle leaves room for a gentler radius", 32, weight=600)
    svg += text(45, 89, f"{spacing:g} mm groove spacing · single rigid axle · same scale · 10 × 10 OOBB plate = 149 × 149 mm", 20)
    svg += text(45, 121, "15 mm grid shown across the rail bodies. Grid datum is illustrative; mounting and connector positions are undecided.", 18)
    ddict_results = []
    for index, case in enumerate(ddict_cases):
        d = geometry(spacing=spacing, **case)
        ddict_results.append(d)
        left = 65 + index * 450
        top = 210
        plate = d["plate_mm"]
        width, height = d["footprint_mm"]
        xmin, ymin, xmax, ymax = d["bounds_mm"]
        svg += text(left - 20, 177, case["title"], 27, weight=600)
        svg += f'<rect x="{left}" y="{top}" width="{plate*scale}" height="{plate*scale}" fill="#f6f4ef" stroke="#495f59" stroke-width="2"/>'
        # Fit each actual rail outline centrally on the same physical plate envelope.
        def point(x, y):
            return left + (plate-width)*scale/2 + (x-xmin)*scale, top + (plate-height)*scale/2 + (ymax-y)*scale
        angle = math.radians(d["angle_degrees"])
        centre = d["radius_midline_mm"]
        for radius in (d["radius_inner_mm"], d["radius_outer_mm"]):
            entry = point(-d["tangent_in_mm"], centre-radius)
            start = point(0, centre-radius)
            finish_x, finish_y = radius*math.sin(angle), centre-radius*math.cos(angle)
            finish = point(finish_x, finish_y)
            exit_point = point(finish_x+d["tangent_out_mm"]*math.cos(angle), finish_y+d["tangent_out_mm"]*math.sin(angle))
            path = f'M{entry[0]},{entry[1]} L{start[0]},{start[1]} A{radius*scale},{radius*scale} 0 0 0 {finish[0]},{finish[1]} L{exit_point[0]},{exit_point[1]}'
            svg += f'<path d="{path}" fill="none" stroke="#00B1B7" stroke-width="{14*scale}"/>'
            svg += f'<path d="{path}" class="centre"/>'
            for px, py in (entry, exit_point):
                svg += f'<circle cx="{px}" cy="{py}" r="3.5" fill="#243a3b"/>'
        # Standard ten-hole centre positions span 135 mm with 7 mm plate margins.
        for tick in range(10):
            position = (7 + tick*15)*scale
            svg += f'<path class="grid" d="M{left+position},{top} V{top+plate*scale} M{left},{top+position} H{left+plate*scale}"/>'
        svg += f'<rect x="{left}" y="{top}" width="{plate*scale}" height="{plate*scale}" fill="none" stroke="#495f59" stroke-width="2"/>'
        y = 557
        svg += text(left - 20, y, f"Rail outline: {width:.1f} × {height:.1f} mm", 22, weight=600)
        svg += text(left - 20, y+37, "Fits outline; mounts still to design" if d["fits_outline_only"] else "Extends beyond the 149 mm plate", 18, colour="#245e50" if d["fits_outline_only"] else "#a64536")
        svg += text(left - 20, y+73, f"Inner / outer radius: {d['radius_inner_mm']:g} / {d['radius_outer_mm']:g} mm", 18)
        svg += text(left - 20, y+106, f"Straight ends: {d['tangent_in_mm']:g} mm / {d['tangent_out_mm']:g} mm", 18)
        svg += text(left - 20, y+139, f"Mismatch per tyre*: ±{100*d['per_tyre_midline_mismatch']:.1f}%", 18)
        svg += text(left - 20, y+172, f"Outer extra arc travel: {d['extra_outer_arc_travel_mm']:.1f} mm", 18)
    svg += text(45, 810, "Same R90: changing 90° to 22.5° quarters the extra arc travel, while the local rolling mismatch stays the same.", 19)
    svg += text(45, 847, "Larger R240: the 22.5° sector and 15 mm tangent ends still fit, and the local mismatch is reduced.", 19)
    svg += text(45, 884, "At 22.5° the exit direction is rotated; its connectors generally do not land on the original square grid.", 19)
    svg += text(45, 921, "*Equal rolling radii; mismatch is normalized by the speed of the track-pair midline. It is not measured tyre slip.", 17)
    svg += text(45, 958, "A plate-fit calculation is not a mounting design or a verified smooth-running minimum.", 18)
    svg += text(45, 1015, "Planning only · 14 mm rail bodies · AI-generated plan drawing", 16)
    return svg + "</svg>", ddict_results


def main(**kwargs):
    directory = Path(kwargs.get("directory", Path(__file__).resolve().parent / "design/corner_version_1"))
    directory.mkdir(parents=True, exist_ok=True)
    ddict_results = []
    for spacing in (60, 64):
        svg, records = drawing(spacing=spacing)
        (directory / f"angle_comparison_{spacing}mm.svg").write_text(svg, encoding="utf-8")
        ddict_results.append({"spacing_mm": spacing, "cases": records})
    ddict_targets = []
    for budget in (.10, .05, .02):
        for spacing in (60, 64):
            ddict_targets.append(geometry(spacing=spacing, target_mismatch=budget))
    (directory / "angle_and_rolling_calculations.json").write_text(json.dumps({"layouts": ddict_results, "illustrative_scrub_budgets": ddict_targets}, indent=2), encoding="utf-8")
    (directory / "ANGLE_AND_RADIUS.md").write_text('''# Corner angle and rolling radius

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
''', encoding="utf-8")


if __name__ == "__main__":
    main()
