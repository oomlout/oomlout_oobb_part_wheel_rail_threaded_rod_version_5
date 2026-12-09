"""Draw discussion SVGs only; this does not build printable parts."""

from math import sqrt
from pathlib import Path


def draw_profile(**kwargs):
    width = kwargs.get("width", 14)
    hole_diameter = kwargs.get("hole_diameter", 6)
    hole_centre_height = kwargs.get("hole_centre_height", 7.5)
    web = kwargs.get("web", 3)
    groove_depth = kwargs.get("groove_depth", 6)
    groove_radius = kwargs.get("groove_radius", 3.5)
    mouth_width = kwargs.get("mouth_width", 12)
    cord_diameter = kwargs.get("cord_diameter", 6)
    corner_radius = kwargs.get("corner_radius", 7)
    centre_x = kwargs.get("centre_x", 395)
    bottom_y = kwargs.get("bottom_y", 650)
    scale = kwargs.get("scale", 18)

    floor = hole_centre_height + hole_diameter / 2 + web
    height = floor + groove_depth
    # Tangency of the flared right wall to the lower groove circle.
    px, pz = mouth_width / 2, groove_depth - groove_radius
    distance_squared = px * px + pz * pz
    tangent_factor = groove_radius * sqrt(distance_squared - groove_radius**2) / distance_squared
    tx = groove_radius**2 * px / distance_squared + tangent_factor * pz
    tz = groove_radius**2 * pz / distance_squared - tangent_factor * px

    def x(value):
        return centre_x + value * scale

    def y(value):
        return bottom_y - value * scale

    def line(x1, y1, x2, y2, kind="leader"):
        return f'<path class="{kind}" d="M{x1:.3f} {y1:.3f} L{x2:.3f} {y2:.3f}"/>'

    def label(x_pos, y_pos, words, size=18, anchor="start", extra=""):
        return f'<text x="{x_pos:.3f}" y="{y_pos:.3f}" font-size="{size}" text-anchor="{anchor}" {extra}>{words}</text>'

    left, right = x(-width / 2), x(width / 2)
    top, base = y(height), y(0)
    hole_y = y(hole_centre_height)
    radius = corner_radius * scale
    hole_r = hole_diameter * scale / 2
    root_r = groove_radius * scale
    path = (
        f'M{left} {y(corner_radius)} L{left} {top} L{x(-mouth_width / 2)} {top} '
        f'L{x(-tx)} {y(floor + groove_radius + tz)} '
        f'A{root_r} {root_r} 0 0 0 {x(tx)} {y(floor + groove_radius + tz)} '
        f'L{x(mouth_width / 2)} {top} L{right} {top} L{right} {y(corner_radius)} '
        f'A{radius} {radius} 0 0 1 {x(width / 2 - corner_radius)} {base} '
        f'L{x(-width / 2 + corner_radius)} {base} '
        f'A{radius} {radius} 0 0 1 {left} {y(corner_radius)} Z '
        f'M{x(hole_diameter / 2)} {hole_y} '
        f'A{hole_r} {hole_r} 0 1 0 {x(-hole_diameter / 2)} {hole_y} '
        f'A{hole_r} {hole_r} 0 1 0 {x(hole_diameter / 2)} {hole_y} Z'
    )
    svg = f'<path d="{path}" fill="#a3bdb0" fill-rule="evenodd" stroke="#294f43" stroke-width="2.5"/>'
    svg += f'<circle cx="{centre_x}" cy="{y(floor + cord_diameter / 2)}" r="{cord_diameter * scale / 2}" fill="#eab59c" stroke="#985436" stroke-width="2"/>'
    svg += line(centre_x, y(floor + cord_diameter + 0.7), centre_x, base + 16, "axis")
    svg += line(x(-4), hole_y, x(4), hole_y, "axis")
    # Overall height and body width.
    dim_x = left - 173
    svg += line(left - 5, top, dim_x - 8, top, "ext")
    svg += line(centre_x - 4, base, dim_x - 8, base, "ext")
    svg += line(dim_x, top, dim_x, base, "dim")
    svg += label(dim_x - 15, (top + base) / 2, f"{height:g} overall", 20, "middle", f'transform="rotate(-90 {dim_x - 15} {(top + base) / 2})"')
    svg += line(left, top - 6, left, 243, "ext") + line(right, top - 6, right, 243, "ext")
    svg += line(left, 250, right, 250, "dim")
    svg += f'<rect x="{centre_x - 23}" y="235" width="46" height="28" fill="white"/>'
    svg += label(centre_x, 256, "14", 21, "middle")
    # Groove depth, web, and bore elevation.
    for lo, hi, horizontal, value in (
        (floor, height, right + 42, f"{groove_depth:g}"),
        (hole_centre_height + hole_diameter / 2, floor, right + 42, f"{web:g}"),
        (0, hole_centre_height, right + 74, f"{hole_centre_height:g}"),
    ):
        svg += line(centre_x + 4, y(lo), horizontal + 7, y(lo), "ext")
        svg += line(right + 4 if hi == height else centre_x + 4, y(hi), horizontal + 7, y(hi), "ext")
        svg += line(horizontal, y(lo), horizontal, y(hi), "dim")
        middle = (y(lo) + y(hi)) / 2
        svg += f'<rect x="{horizontal - 19}" y="{middle - 14}" width="38" height="28" fill="white"/>'
        svg += label(horizontal, middle + 7, value, 19, "middle")
    text_x = left - 148
    svg += label(text_x, 337, "Ø6 cord", 18)
    svg += line(text_x, 347, left - 22, 347) + line(left - 22, 347, x(-2.5), y(floor + 4.6))
    svg += label(text_x, 408, "R3.5 root", 18)
    svg += line(text_x, 418, left - 20, 418) + line(left - 20, 418, x(-1.8), y(floor + 0.5))
    svg += label(text_x, 479, "M6 bore", 18)
    svg += line(text_x, 489, left - 20, 489) + line(left - 20, 489, x(-2.6), y(hole_centre_height + 1.5))
    svg += label(text_x, 594, "R7 base", 18)
    svg += line(text_x, 604, left - 20, 604) + line(left - 20, 604, x(-corner_radius / sqrt(2)), y(corner_radius - corner_radius / sqrt(2)))
    svg += label(centre_x, 707, f"{groove_depth:g} mm groove → {height:g} mm body", 23, "middle", 'font-weight="600"')
    svg += label(centre_x, 741, "Cord top level with lips" if groove_depth == cord_diameter else f"{cord_diameter - groove_depth:g} mm of cord above lips", 18, "middle")
    assert abs((floor - (hole_centre_height + hole_diameter / 2)) - web) < 1e-9
    assert abs(tx * tx + tz * tz - groove_radius**2) < 1e-9
    assert abs(tx * px + tz * pz - groove_radius**2) < 1e-9
    return svg


def main(**kwargs):
    filename = kwargs.get("filename", Path(__file__).with_name("rail_profile_depth_comparison.svg"))
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1040" viewBox="0 0 1400 1040">
<title>Rail profile comparison with 3 mm material above the M6 hole</title>
<desc>Two true-scale cross-sections share a 14 mm body width, R7 base, nominal 6 mm bore centred 7.5 mm from the bottom, and 3 mm vertical material between the bore top and groove floor. Six millimetre groove depth gives 19.5 mm body height; four millimetre depth gives 17.5 mm body height. The four millimetre variant is an untested candidate, not a demonstrated optimum.</desc>
<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="3.5" refY="3.5" orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M7 0 L0 3.5 L7 7" fill="none" stroke="#59646b" stroke-width="1.4"/></marker>
<style>text{font-family:'Segoe UI',Arial,sans-serif;fill:#233a3a}.dim{stroke:#59646b;stroke-width:1.3;fill:none;marker-start:url(#arrow);marker-end:url(#arrow)}.ext{stroke:#adb7b2;stroke-width:1;fill:none}.axis{stroke:#859b94;stroke-width:1;stroke-dasharray:7 5}.leader{stroke:#59646b;stroke-width:1.3;fill:none}.mono{font-family:Consolas,monospace;font-size:15px;letter-spacing:1px}</style></defs>
<rect width="1400" height="1040" fill="#f6f3eb"/>
<text x="50" y="45" class="mono">WHEEL / RAIL / THREADED ROD</text>
<text x="50" y="91" font-size="36" font-weight="650">Shorter body, same 3 mm web</text>
<text x="50" y="121" font-size="18">Same scale and bottom datum · peach circle = Ø6 tyre cord section · dimensions in mm</text>
<rect x="50" y="145" width="630" height="645" rx="12" fill="white" stroke="#dedfd7"/>
<rect x="720" y="145" width="630" height="645" rx="12" fill="white" stroke="#dedfd7"/>
<text x="80" y="182" class="mono">A · CURRENT GROOVE DEPTH</text>
<text x="750" y="182" class="mono">B · SHALLOWER CANDIDATE</text>
'''
    svg += draw_profile(groove_depth=6, centre_x=395)
    svg += draw_profile(groove_depth=4, centre_x=1065)
    svg += '''<text x="50" y="840" font-size="23" font-weight="600">Height = 7.5 hole centre + 3 hole radius + 3 web + groove depth</text>
<text x="50" y="880" font-size="19">Both: 12 mm mouth, R3.5 groove root, tangent flared walls, R7 lower corners.</text>
<text x="50" y="915" font-size="19">The 3 mm dimension is the vertical gap from the bore crown to the running-groove floor.</text>
<text x="50" y="950" font-size="19">Depth changes guidance and clearance; a minimum bend radius needs wheel and chassis geometry.</text>
<text x="50" y="1001" class="mono">DISCUSSION SVG ONLY · NO CHANGE TO THE PRINTABLE-PART PIPELINE</text></svg>'''
    Path(filename).write_text(svg, encoding="utf-8")
    print(filename)


if __name__ == "__main__":
    main()
