"""Planning-only corner geometry and SVGs; no printable geometry is generated."""
import html
import json
import math
from pathlib import Path

import yaml

PROJECT = Path(__file__).resolve().parent
TEAL = "#00B1B7"
INK = "#243a3b"
ORANGE = "#b66b36"


def dimensions(**kwargs):
    track_spacing = kwargs.get("track_spacing", 60)
    radius_inner = kwargs.get("corner_radius_inner", 90)
    rail_width = kwargs.get("rail_width", 14)
    angle = kwargs.get("corner_angle", 90)
    pitch = kwargs.get("pitch", 15)
    wheelbase = kwargs.get("example_wheelbase", 0)
    rolling_diameter = kwargs.get("example_rolling_diameter", 100)

    values = (track_spacing, radius_inner, rail_width, angle, pitch, rolling_diameter)
    if any(not math.isfinite(value) or value <= 0 for value in values):
        raise ValueError("Corner dimensions must be positive finite values")
    if radius_inner <= rail_width / 2 or track_spacing <= rail_width or angle > 180:
        raise ValueError("Corner rails overlap, or the sector angle is unsupported")
    if not math.isclose(radius_inner / pitch, round(radius_inner / pitch), abs_tol=1e-9):
        raise ValueError("Inner groove radius must use 15 mm grid increments")
    outer = radius_inner + track_spacing
    middle = radius_inner + track_spacing / 2
    radians = math.radians(angle)
    result = {}
    result["track_spacing_mm"] = track_spacing
    result["radius_inner_mm"] = radius_inner
    result["radius_outer_mm"] = outer
    result["radius_pair_midline_mm"] = middle
    result["quarter_corner_outer_envelope_mm"] = outer + rail_width / 2
    result["rail_edge_gap_mm"] = track_spacing - rail_width
    result["inner_arc_length_mm"] = radius_inner * radians
    result["outer_arc_length_mm"] = outer * radians
    result["outer_extra_travel_mm"] = track_spacing * radians
    result["outer_inner_speed_ratio"] = outer / radius_inner
    result["outer_grid_offset_mm"] = outer % pitch
    result["wheel_arrangement"] = "single_rigid_axle"
    result["example_mean_rolling_diameter_mm"] = rolling_diameter
    result["example_required_rolling_radius_difference_mm"] = rolling_diameter / 2 * track_spacing / middle
    result["example_wheelbase_mm"] = wheelbase
    if wheelbase < 0 or not math.isfinite(wheelbase) or wheelbase / 2 >= radius_inner:
        raise ValueError("Illustrative wheelbase is too long for the inner circle")
    # Two fore/aft points on each rail, separated by the same chord wheelbase.
    # The resulting rectangular wheel footprint is wider than the radial gauge.
    inner_chord_offset = math.sqrt(radius_inner**2 - (wheelbase / 2)**2)
    outer_chord_offset = math.sqrt(outer**2 - (wheelbase / 2)**2)
    required_span = outer_chord_offset - inner_chord_offset
    result["example_rectangular_wheel_span_mm"] = required_span
    result["example_extra_span_mm"] = required_span - track_spacing
    result["example_inner_yaw_degrees"] = math.degrees(math.asin(wheelbase / (2 * radius_inner)))
    result["example_outer_yaw_degrees"] = math.degrees(math.asin(wheelbase / (2 * outer)))
    return result


def text(x, y, words, size=18, **kwargs):
    anchor = kwargs.get("anchor", "start")
    weight = kwargs.get("weight", 400)
    colour = kwargs.get("colour", INK)
    return f'<text x="{x:.3f}" y="{y:.3f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{colour}">{html.escape(str(words))}</text>'


def header(**kwargs):
    width = kwargs.get("width", 1400)
    height = kwargs.get("height", 1000)
    title = kwargs.get("title", "corner_version_1")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{html.escape(title)}</title>
<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="3.5" refY="3.5" orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M7 0 L0 3.5 L7 7" fill="none" stroke="#526565" stroke-width="1.3"/></marker></defs>
<rect width="100%" height="100%" fill="white"/>
<style>text{{font-family:Segoe UI,Arial,sans-serif}}.grid{{stroke:#849c96;stroke-width:1;opacity:0.56;fill:none}}.grid_axis{{stroke:#5b756e;stroke-width:1.5;opacity:0.8;fill:none}}.dim{{stroke:#526565;stroke-width:1.2;fill:none;marker-start:url(#arrow);marker-end:url(#arrow)}}.line{{stroke:#526565;stroke-width:1.2;fill:none}}.centre{{stroke:#12626a;stroke-width:1.2;stroke-dasharray:6 4;fill:none}}</style>'''


def plan_view(**kwargs):
    spacing = kwargs.get("track_spacing", 60)
    radius = kwargs.get("corner_radius_inner", 90)
    rail_width = kwargs.get("rail_width", 14)
    origin = kwargs.get("origin", [160, 610])
    scale = kwargs.get("scale", 2)
    tangent = kwargs.get("tangent_length", 30)
    show_dimensions = kwargs.get("show_dimensions", True)
    show_grid = kwargs.get("show_grid", True)
    grid_labels = kwargs.get("grid_labels", True)
    options = dict(kwargs)
    options["track_spacing"] = spacing
    options["corner_radius_inner"] = radius
    d = dimensions(**options)
    if kwargs.get("corner_angle", 90) != 90:
        raise ValueError("These planning sheets currently illustrate 90 degree corners")
    ox, oy = origin
    def point(x, y):
        return ox + x * scale, oy - y * scale
    def line(a, b, cls="line"):
        ax, ay = point(*a)
        bx, by = point(*b)
        return f'<path class="{cls}" d="M{ax:.4f},{ay:.4f} L{bx:.4f},{by:.4f}"/>'
    svg = ""
    extent = math.ceil((radius + spacing + rail_width / 2) / 15) * 15
    for rail_radius in (radius, radius + spacing):
        a, b, c, e = point(rail_radius, -tangent), point(rail_radius, 0), point(0, rail_radius), point(-tangent, rail_radius)
        path = f'M{a[0]},{a[1]} L{b[0]},{b[1]} A{rail_radius*scale},{rail_radius*scale} 0 0 0 {c[0]},{c[1]} L{e[0]},{e[1]}'
        svg += f'<path d="{path}" fill="none" stroke="{TEAL}" stroke-width="{rail_width*scale}"/>'
        svg += f'<path class="centre" d="{path}"/>'
        # Mark the arc/straight tangent points; these are not connector holes.
        for px, py in (b, c):
            svg += f'<circle cx="{px}" cy="{py}" r="3" fill="{INK}"/>'
    # Overlay the grid after the rail fill so it remains visible across the bodies.
    if show_grid:
        svg += '<g class="oobb-grid" data-pitch-mm="15">'
        for value in range(-tangent, extent + 1, 15):
            cls = "grid_axis" if value == 0 else "grid"
            svg += line((value, -tangent), (value, extent), cls)
            svg += line((-tangent, value), (extent, value), cls)
            if grid_labels:
                px, py = point(value, -tangent)
                svg += text(px, py + 19, value, 12, anchor="middle", colour="#486059")
                px, py = point(-tangent, value)
                svg += text(px - 9, py + 4, value, 12, anchor="end", colour="#486059")
        svg += '</g>'
    svg += f'<circle cx="{ox}" cy="{oy}" r="3" fill="{INK}"/>'
    svg += text(ox - 12, oy + 23, "C", 17)
    if show_dimensions:
        svg += line((0, 0), (radius / math.sqrt(2), radius / math.sqrt(2)), "dim")
        svg += text(ox + radius * scale * .19, oy - radius * scale * .32, f"R{radius:g} inner", 17)
        inner = (radius / math.sqrt(2), radius / math.sqrt(2))
        outer = ((radius + spacing) / math.sqrt(2), (radius + spacing) / math.sqrt(2))
        svg += line(inner, outer, "dim")
        mid_x, mid_y = point((radius + spacing / 2) / math.sqrt(2), (radius + spacing / 2) / math.sqrt(2))
        svg += f'<rect x="{mid_x-29}" y="{mid_y-13}" width="58" height="26" fill="white"/>'
        svg += text(mid_x, mid_y + 6, f"{spacing:g} mm", 17, anchor="middle")
        svg += text(ox + (radius + spacing) * scale + 25, oy + 25, f"R{radius+spacing:g}", 17)
        svg += text(ox - tangent * scale - 5, oy - (radius + spacing) * scale - 42, "30 mm tangent shown", 16)
    return svg


def layout_svg(**kwargs):
    radius = kwargs.get("corner_radius_inner", 90)
    svg = header(height=990, title="corner_version_1 — two groove spacings")
    svg += text(50, 55, "corner_version_1 — two track spacings", 34, weight=600)
    svg += text(50, 93, "Top view · groove centre to groove centre · 15 mm grid · same scale · proposed 90° turn", 20)
    svg += text(50, 157, "oobb · 60 mm", 28, weight=600)
    svg += text(720, 157, "filament_reel · 64 mm", 28, weight=600)
    svg += text(50, 202, "Each grid square = 15 × 15 mm · coordinates in mm", 18)
    svg += text(720, 202, "Each grid square = 15 × 15 mm · coordinates in mm", 18)
    svg += plan_view(track_spacing=60, corner_radius_inner=radius, origin=[160, 610])
    svg += plan_view(track_spacing=64, corner_radius_inner=radius, origin=[830, 610])
    svg += text(50, 720, f"Inner / outer groove radii: {radius:g} / {radius+60:g} mm", 21)
    svg += text(720, 720, f"Inner / outer groove radii: {radius:g} / {radius+64:g} mm", 21)
    svg += text(50, 754, "Both rail centreline endpoints fall on the 15 mm grid.", 18)
    svg += text(720, 754, "Outer rail endpoints sit 4 mm beyond the 60 mm layout.", 18)
    svg += text(50, 815, "Teal bands = 14 mm rail bodies; dashed lines = groove centres. Dots mark tangent points.", 19)
    svg += text(50, 849, "The 30 mm straight tangents show alignment only; their inclusion in the part is undecided.", 19)
    svg += text(50, 883, "Exact 64 mm spacing cannot put both groove centre lines on a 15 mm grid. Mounting adapters remain to design.", 19)
    svg += text(50, 917, "Over 90°, the outer wheel travels 94.25 mm extra at 60 mm spacing, or 100.53 mm extra at 64 mm spacing.", 19)
    svg += text(50, 955, "Planning only · R90 is illustrative, not selected · AI-generated section/plan drawing", 16)
    return svg + "</svg>"


def radii_svg(**kwargs):
    radii = kwargs.get("corner_radius_candidates", [60, 75, 90, 105, 120])
    rolling_diameter = kwargs.get("example_rolling_diameter", 100)
    svg = header(height=1110, title="corner_version_1 — radius options")
    svg += text(50, 55, "How tight should the corner be?", 34, weight=600)
    svg += text(50, 94, "Radius means inner groove centreline. Compare 60, 90 and 120 mm below at the same scale.", 20)
    for index, radius in enumerate((60, 90, 120)):
        x = 50 + index * 450
        svg += text(x, 155, f"R{radius} inner", 26, weight=600)
        svg += plan_view(track_spacing=60, corner_radius_inner=radius, origin=[x+55, 460], scale=1.3, tangent_length=15, show_dimensions=False, grid_labels=False)
        # A dashed outer centreline shows the extra 4 mm in the filament-reel variant.
        ox, oy = x + 55, 460
        r = (radius + 64) * 1.3
        svg += f'<path d="M{ox+r},{oy+19.5} L{ox+r},{oy} A{r},{r} 0 0 0 {ox},{oy-r} L{ox-19.5},{oy-r}" fill="none" stroke="{ORANGE}" stroke-width="2" stroke-dasharray="5 4"/>'
        svg += text(x, 515, f"60 mm pair: midline R{radius+30}", 19)
        svg += text(x, 546, f"64 mm pair: midline R{radius+32}", 19)
    svg += text(50, 597, "Every grid square = 15 × 15 mm. Teal rails: 60 mm spacing. Brown dashed outer groove: 64 mm spacing.", 18)
    svg += text(50, 654, "Single rigid axle: turning demand", 26, weight=600)
    columns = [50, 225, 445, 690, 1040]
    for x, words in zip(columns, ("Inner R", "Outer R · 60 / 64", "Midline R · 60 / 64", "Required radius ratio · 60 / 64", f"Δr at D{rolling_diameter:g}* · 60 / 64")):
        svg += text(x, 696, words, 17, weight=600)
    ddict_values = []
    for index, radius in enumerate(radii):
        y = 739 + index * 38
        a = dimensions(track_spacing=60, corner_radius_inner=radius, example_rolling_diameter=rolling_diameter)
        b = dimensions(track_spacing=64, corner_radius_inner=radius, example_rolling_diameter=rolling_diameter)
        ddict_values.append({"oobb": a, "filament_reel": b})
        values = (f"{radius:g} mm", f"{a['radius_outer_mm']:g} / {b['radius_outer_mm']:g} mm",
                  f"{a['radius_pair_midline_mm']:g} / {b['radius_pair_midline_mm']:g} mm",
                  f"{a['outer_inner_speed_ratio']:.3f} / {b['outer_inner_speed_ratio']:.3f}",
                  f"{a['example_required_rolling_radius_difference_mm']:.2f} / {b['example_required_rolling_radius_difference_mm']:.2f} mm")
        for x, value in zip(columns, values):
            svg += text(x, y, value, 19)
    svg += text(50, 963, f"*D{rolling_diameter:g} means an example mean rolling diameter of {rolling_diameter:g} mm; it is not your reel's confirmed outside diameter.", 17)
    svg += text(50, 994, "No-slip rolling on a rigid axle needs the wheel rolling-radius ratio to match the track-radius ratio. Equal radii require slip.", 17)
    svg += text(50, 1025, "A larger corner reduces the required radius difference. These numbers do not show that the Ø6 O-ring profile can supply it.", 17)
    svg += text(50, 1080, "Planning only · single rigid axle confirmed; final turn radius undecided · AI-generated plan drawing", 16)
    return svg + "</svg>", ddict_values


def main(**kwargs):
    project = Path(kwargs.get("project", PROJECT))
    drawing_directory = project / "design/corner_version_1"
    drawing_directory.mkdir(parents=True, exist_ok=True)
    svg = layout_svg(**kwargs)
    radii, values = radii_svg(**kwargs)
    (drawing_directory / "track_spacing.svg").write_text(svg, encoding="utf-8")
    (drawing_directory / "radius_options.svg").write_text(radii, encoding="utf-8")
    (drawing_directory / "radius_options.json").write_text(json.dumps(values, indent=2), encoding="utf-8")
    for path in sorted((project / "parts").glob("*/working.yaml")):
        part = yaml.safe_load(path.read_text(encoding="utf-8"))
        details = part.get("oobb_details", {})
        if details.get("oobb_type") != "corner_version_1":
            continue
        d = dimensions(**details)
        family = details["track_family"]
        single = header(width=760, height=840, title=f"corner_version_1 — {family}")
        single += text(40, 50, f"corner_version_1 — {family}", 30, weight=600)
        single += text(40, 88, f"{details['track_spacing']:g} mm groove-centre spacing · planning only", 20)
        single += plan_view(**details, origin=[180, 590])
        single += text(40, 710, "Inner radius uses 15 mm steps. R90 shown as an initial comparison.", 19)
        single += text(40, 752, "Rail profile remains 14 mm wide with the agreed 6 mm deep groove.", 19)
        single += text(40, 807, "AI-generated plan drawing · no corner CAD or STL has been generated", 16)
        (path.parent / "corner_plan.svg").write_text(single + "</svg>", encoding="utf-8")
        (path.parent / "corner_plan.json").write_text(json.dumps(d, indent=2), encoding="utf-8")
        readme = f'''# corner_version_1 — {family}

Planning record, not a printable part. Track spacing is **{details['track_spacing']:g} mm from groove centre to groove centre**. Both future rails retain the agreed 14 mm wide section and 6 mm groove depth.

[Plan SVG](corner_plan.svg) · [Derived dimensions](corner_plan.json) · [Taxonomy and defaults](working.yaml) · [Radius comparison](../../design/corner_version_1/radius_options.svg)

The first drawing illustrates a 90° turn with inner groove centreline R90. Candidates are R60, R75, R90, R105 and R120; the final radius and connector arrangement are undecided. Outer radius is inner radius plus track spacing. The inner reference stays on the 15 mm grid; exact 64 mm spacing leaves the outer track 4 mm off that grid.

The vehicle is a single rigid axle or filament reel. The outside wheel travels farther on a curve, so equal rolling radii require slip. The comparison uses an example mean rolling diameter of 100 mm to calculate the radius difference required for ideal no-slip rolling; this is not a confirmed reel size or a claim that the Ø6 cord can provide that difference. Reel diameter and the threaded-rod-to-corner connection remain to be specified. Straight threaded rod cannot follow the curve; tangent end sockets or separate supports need planning.

`run_scad` and `run_solidcraft` are false until geometry is approved. Population declares the family; `working_oomp` creates this full-ID folder; `working_svg` calls `working_corner_plan` to regenerate the plan. `python action_make_all.py` retains this flow without attempting missing corner CAD routines.
'''
        (path.parent / "README.md").write_text(readme, encoding="utf-8")
    print(f"Corner planning SVGs: {drawing_directory}")
    from working_corner_angles import main as draw_angles
    draw_angles(directory=drawing_directory)


if __name__ == "__main__":
    main()
