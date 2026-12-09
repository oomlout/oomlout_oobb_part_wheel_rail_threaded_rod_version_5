"""Shared dimensional contract for the rail CAD, section drawings and checks."""
import math


def dimensions(**kwargs):
    width = kwargs.get("width", 1)
    height = kwargs.get("height", 1)
    pitch = kwargs.get("pitch", 15)
    pitch_minus = kwargs.get("pitch_minus", 1)
    groove_depth = kwargs.get("groove_depth", 6)
    groove_radius = kwargs.get("groove_radius", 3.5)
    groove_mouth = kwargs.get("groove_mouth", 12)
    hole_centre_height = kwargs.get("hole_centre_height", 7.5)
    hole_diameter = kwargs.get("hole_diameter", 6)
    hole_diameter_print = kwargs.get("hole_diameter_print", None)
    web = kwargs.get("web", 3)
    corner_radius = kwargs.get("corner_radius", 7)
    track_spacing = kwargs.get("track_spacing", 60)
    beam_depth = kwargs.get("beam_depth", 3)
    beam_width = kwargs.get("beam_width", 14)
    beam_bond = kwargs.get("beam_bond", .25)
    side_holes = kwargs.get("side_holes", True)
    end_keys = kwargs.get("end_keys", True)
    key_width = kwargs.get("key_width", 6)
    key_height = kwargs.get("key_height", 2)
    key_bottom = kwargs.get("key_bottom", 1)
    key_depth = kwargs.get("key_depth", 2)
    key_anchor = kwargs.get("key_anchor", 2)
    key_print_clearance = kwargs.get("key_print_clearance", .2)
    key_min_web = kwargs.get("key_min_web", 1)
    mode = kwargs.get("mode", "true")

    if mode == "3dpr":
        if hole_diameter_print is None:
            import oobb
            # Use the shared OOBB M6 allowance, relative to the editable nominal bore.
            allowance = 2 * (oobb.gv("hole_radius_m6", "3dpr") - oobb.gv("hole_radius_m6", "true"))
            hole_diameter_print = hole_diameter + allowance
        diameter = hole_diameter_print
    else:
        diameter = hole_diameter
    values = (width, height, pitch, groove_depth, groove_radius, groove_mouth,
              hole_centre_height, diameter, web, corner_radius)
    if any(not math.isfinite(value) or value <= 0 for value in values):
        raise ValueError("Rail dimensions must be positive finite numbers")
    if width not in (1,4) or int(height)!=height:
        raise ValueError("Straight rails use width 1 or 4 and integer lengths")
    rail_width_mm = pitch - pitch_minus
    rail_centres = [-track_spacing/2,track_spacing/2] if width==4 else [0]
    width_mm = rail_width_mm+(track_spacing if width==4 else 0)
    length_mm = height * pitch - pitch_minus
    floor = hole_centre_height + diameter / 2 + web
    body_height = floor + groove_depth
    key_clearance = key_print_clearance if mode=="3dpr" else 0
    key_socket_top = key_bottom+key_height+key_clearance
    if end_keys:
        if any(not math.isfinite(value) or value<=0 for value in
                (key_width,key_height,key_bottom,key_depth,key_anchor,key_min_web)) or key_print_clearance<0:
            raise ValueError("Key dimensions must be positive; clearance must be non-negative")
        if key_bottom>=corner_radius or (key_width/2)**2+(corner_radius-key_bottom)**2>=corner_radius**2:
            raise ValueError("Key must fit inside the rounded rail foot")
        if key_socket_top>hole_centre_height-diameter/2-key_min_web:
            raise ValueError("Key socket leaves too little material below the M6 bore")
        if key_depth+key_clearance+key_anchor>=length_mm:
            raise ValueError("Key socket and tongue root overlap on this rail length")
    if length_mm <= 0 or not 0 < groove_mouth < rail_width_mm:
        raise ValueError("Groove mouth must fit inside the rail width")
    if not math.isclose(2 * corner_radius, rail_width_mm):
        raise ValueError("This rail uses two R7 lower corners meeting in a semicircular base; corner_radius must equal half the body width")
    if diameter / 2 >= corner_radius - abs(hole_centre_height - corner_radius):
        raise ValueError("Rod bore must remain inside the rounded base")
    px = groove_mouth / 2
    pz = groove_depth - groove_radius
    squared = px * px + pz * pz
    if squared <= groove_radius**2:
        raise ValueError("Groove lips must lie outside the root circle")
    factor = groove_radius * math.sqrt(squared - groove_radius**2) / squared
    tangent_x = groove_radius**2 * px / squared + factor * pz
    tangent_z = groove_radius**2 * pz / squared - factor * px
    if not 0 < tangent_x < px or floor + groove_radius + tangent_z <= corner_radius:
        raise ValueError("Groove depth/radius do not produce valid flared tangent walls")
    result = {}
    result.update(kwargs)
    side_hole_rows=[]
    if side_holes:
        for index in range(1,int(height)-1):
            side_hole_rows.append((index-(height-1)/2)*pitch)
    beam_rows=[]
    beam_holes=[]
    if width==4:
        if track_spacing<=rail_width_mm or not 0<beam_depth<groove_depth or not 0<beam_bond<1:
            raise ValueError("Beam must fit between the rails and within their lips")
        beam_rows.append(-(height-1)*pitch/2)
        for row in beam_rows:
            for x in (-pitch,0,pitch):
                beam_holes.append([x,row])
    result.update(width_mm=width_mm, length_mm=length_mm, body_height=body_height,
                  end_keys=end_keys,key_width=key_width,key_height=key_height,
                  key_bottom=key_bottom,key_depth=key_depth,key_anchor=key_anchor,
                  key_print_clearance=key_print_clearance,key_clearance_actual=key_clearance,
                  key_socket_width=key_width+2*key_clearance,
                  key_socket_depth=key_depth+key_clearance,key_socket_top=key_socket_top,
                  key_min_web=key_min_web,total_length_mm=length_mm+(key_depth if end_keys else 0),mode=mode,
                  rail_width_mm=rail_width_mm,rail_centres=rail_centres,
                  track_spacing=track_spacing if width==4 else None,
                  beam_rows=beam_rows,beam_holes=beam_holes,beam_width=beam_width,
                  beam_depth=beam_depth,beam_bond=beam_bond,
                  side_hole_rows=side_hole_rows,
                  groove_floor=floor, groove_centre=floor + groove_radius,
                  tangent_x=tangent_x, tangent_z=floor + groove_radius + tangent_z,
                  hole_diameter_actual=diameter, hole_centre_height=hole_centre_height,
                  groove_depth=groove_depth, groove_radius=groove_radius,
                  groove_mouth=groove_mouth, corner_radius=corner_radius, web=web)
    return result


def outline(**kwargs):
    arc_segments = kwargs.get("arc_segments", 128)
    d = dimensions(**kwargs)
    half = d["rail_width_mm"] / 2
    points = []
    points.append([-half, d["corner_radius"]])
    points.append([-half, d["body_height"]])
    points.append([-d["groove_mouth"] / 2, d["body_height"]])
    points.append([-d["tangent_x"], d["tangent_z"]])
    start = math.atan2(d["tangent_z"] - d["groove_centre"], -d["tangent_x"])
    finish = math.atan2(d["tangent_z"] - d["groove_centre"], d["tangent_x"])
    for index in range(1, arc_segments + 1):
        angle = start + (finish - start) * index / arc_segments
        points.append([d["groove_radius"] * math.cos(angle),
                       d["groove_centre"] + d["groove_radius"] * math.sin(angle)])
    points.append([d["groove_mouth"] / 2, d["body_height"]])
    points.append([half, d["body_height"]])
    points.append([half, d["corner_radius"]])
    for index in range(1, arc_segments * 2 + 1):
        angle = -math.pi * index / (arc_segments * 2)
        points.append([d["corner_radius"] * math.cos(angle),
                       d["corner_radius"] + d["corner_radius"] * math.sin(angle)])
    return points
