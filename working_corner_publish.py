"""Render and inspect the real R90 corner exports, including join access."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess

import numpy as np
import trimesh
import yaml

from working_corner import dimensions

PROJECT = Path(__file__).resolve().parent


def parts(**kwargs):
    project = Path(kwargs.get("project", PROJECT))
    ddict_parts = []
    for path in sorted((project / "parts").glob("*/working.yaml")):
        part = yaml.safe_load(path.read_text(encoding="utf-8"))
        details = part.get("oobb_details", {})
        if details.get("oobb_type") == "corner_version_1" and details.get("status") == "prototype":
            ddict_parts.append({"folder":path.parent, "part":part})
    return ddict_parts


def parameters(details, **kwargs):
    mode = kwargs.get("mode", "true")
    import oobb
    options = dict(details)
    options["mode"] = mode
    options["nut_radius"] = oobb.gv("nut_radius_m6", mode)
    options["nut_depth"] = oobb.gv("nut_depth_m6", mode)+details.get("nut_depth_extra",1)
    return dimensions(**options)


def write_drawings(**kwargs):
    from working_corner_plan import header, text
    import oobb
    for entry in parts(**kwargs):
        details = entry["part"]["oobb_details"]
        d = parameters(details, mode="3dpr")
        svg = header(width=1250,height=840,title="R90 corner join and mounting plan")
        svg += text(40,50,f"R90 corner — {details['track_family']} — {d['mount_style']}",30,weight=600)
        svg += text(40,86,"Assembled top view · 15 mm reference grid · hidden join pockets dashed",20)
        scale, ox, oy = 3, 110, 650
        def x(value):
            return ox+value*scale
        def y(value):
            return oy-value*scale
        z_plate = d["body_height"]-d["base_depth"]
        if d["mount_style"] == "base_plate":
            svg += f'<rect x="{x(-7)}" y="{y(142)}" width="447" height="447" rx="21" fill="#c6e9e5" stroke="#4b7773"/>'
        for brace in d["braces"]:
            vertices = " ".join(f"{x(a)},{y(b)}" for a,b in brace["points"])
            svg += f'<polygon points="{vertices}" fill="#00B1B7"/>'
        for tab in d["tabs"]:
            vertices = " ".join(f"{x(a)},{y(b)}" for a,b in tab["points"])
            svg += f'<polygon points="{vertices}" fill="#00B1B7"/>'
        for join in d['joins']:
            angle=math.radians(join['rotation_z'])
            points=[]
            for a,b in ((-d['join_width']/2,0),(d['join_width']/2,0),(d['join_width']/2,join['total_length']),(-d['join_width']/2,join['total_length'])):
                px=join['position'][0]+a*math.cos(angle)-b*math.sin(angle)
                py=join['position'][1]+a*math.sin(angle)+b*math.cos(angle)
                points.append(f'{x(px)},{y(py)}')
            svg+=f'<polygon points="{" ".join(points)}" fill="#99d9d5" stroke="#4b7773"/>'
        all_holes=[]
        for point in d["plate_holes"]+d["mounting_holes"]:
            if point not in all_holes:
                all_holes.append(point)
        for px,py in all_holes:
            svg += f'<circle cx="{x(px)}" cy="{y(py)}" r="{d["hole_diameter_actual"]*scale/2}" fill="white" stroke="#4b7773"/>'
        for px,py in d["m3_holes"]:
            svg += f'<circle cx="{x(px)}" cy="{y(py)}" r="{oobb.gv("hole_radius_m3","3dpr")*scale}" fill="white" stroke="#914e7d"/>'
        for radius in (d["radius_inner"],d["radius_outer"]):
            path = f'M{x(radius)},{y(0)} A{radius*scale},{radius*scale} 0 0 0 {x(0)},{y(radius)}'
            svg += f'<path d="{path}" fill="none" stroke="#00B1B7" stroke-width="42"/>'
            svg += f'<path d="{path}" fill="none" stroke="white" stroke-width="36"/>'
            svg += f'<path d="{path}" class="centre"/>'
        for tick in range(13):
            value = 15*tick
            svg += f'<path class="grid" d="M{x(value)},{y(-7)} V{y(180)} M{x(-7)},{y(value)} H{x(180)}"/>'
        for join in d["joins"]:
            angle = math.radians(join["rotation_z"])
            def placed(a,b):
                px = join["position"][0]+a*math.cos(angle)-b*math.sin(angle)
                py = join["position"][1]+a*math.sin(angle)+b*math.cos(angle)
                return x(px),y(py)
            points = []
            for a,b in ((-d["nut_radius"],d["nut_front"]),(d["nut_radius"],d["nut_front"]),(d["nut_radius"],d["nut_front"]+d["nut_depth"]),(-d["nut_radius"],d["nut_front"]+d["nut_depth"])):
                px,py=placed(a,b)
                points.append(f"{px},{py}")
            svg += f'<polygon points="{" ".join(points)}" fill="none" stroke="#914e7d" stroke-width="2" stroke-dasharray="5 3"/>'
            a,b=placed(0,0)
            c,e=placed(0,join["socket_depth"])
            svg += f'<path d="M{a},{b} L{c},{e}" stroke="#914e7d" stroke-width="3" stroke-dasharray="4 3"/>'
            a,b=placed(-d['join_width']/2,join['total_length'])
            c,e=placed(d['join_width']/2,join['total_length'])
            svg+=f'<path d="M{a},{b} L{c},{e}" stroke="#914e7d" stroke-width="5"/>'
        notes = []
        notes.append(f"Inner / outer groove R{d['radius_inner']:g} / R{d['radius_outer']:g}")
        notes.append(f"Groove spacing {d['track_spacing']:g} mm centre to centre")
        notes.append("Groove depth 6 mm; root R3.5")
        notes.append(f"Print rod sockets Ø{d['hole_diameter_actual']:g} mm; inner {d['socket_depth_inner']:g} / outer {d['socket_depth']:g}")
        notes.append("Four outside-loaded M6 hex nuts")
        notes.append(f"Nut pocket starts {d['nut_front']:g} mm behind each face")
        notes.append(f"Rear faces: inner {d['join_total_length_inner']:g} / outer {d['join_total_length']:g} mm")
        notes.append("Purple end lines: exposed flat bearing faces")
        notes.append(f"Plate corners R{d['tab_corner_radius']:g}; exposed edges R{d['edge_radius']:g}")
        notes.append("Four trestles contained between the rails")
        notes.append(f"{len(d['tabs'])} combined OOBB plates; R7 corners")
        notes.append(f"Lip-level supports: {d['base_depth']:g} mm thick")
        notes.append(f"{len(d['outside_holes'])+len(d['inside_holes'])} plate M6 holes + {len(d['m3_holes'])} inset M3 holes")
        notes.append("Print orientation: track face down")
        for index,note in enumerate(notes):
            svg += text(670,155+index*39,note,19)
        svg += text(40,733,"149 mm square deck on base_plate; rails and join bosses overhang its edges.",20)
        svg += text(40,773,"Deck/bridges are flush with the rail lips, so they contact the bed in the print layout.",19)
        svg += text(40,815,"AI-generated CAD drawing · actual fit and support-free printing require a physical trial",16)
        (entry["folder"] / "corner_plan.svg").write_text(svg+"</svg>",encoding="utf-8")
        from working_end_key import write_drawing
        write_drawing(entry["folder"],d)
        from working_corner_bearing import write_drawing as write_bearing_drawing
        write_bearing_drawing(entry['folder'],d)
        if d['groove_relief_enabled']:
            from working_corner_relief import write_drawing as write_relief_drawing
            write_relief_drawing(entry['folder'],d)


def verify_mesh(path, details, **kwargs):
    mode = kwargs.get("mode","true")
    d = parameters(details,mode=mode)
    mesh = trimesh.load_mesh(path,process=True)
    if not mesh.is_watertight or not mesh.is_winding_consistent or len(mesh.split()) != 1:
        raise ValueError(f"Corner must be one closed consistently wound solid: {path}")
    original_bounds = mesh.bounds.copy()
    if mode == "3dpr":
        if abs(mesh.bounds[0,2]) > .025:
            raise ValueError(f"Face-down print is not on Z=0: {path}")
        flip = trimesh.transformations.rotation_matrix(math.pi,[1,0,0])
        flip[2,3] = d["body_height"]
        mesh.apply_transform(flip)
    minimum,maximum = d["bounds_xy"]
    expected_bounds = [[*d["bounds_min_xy"],0],[maximum,maximum,d["body_height"]]]
    if not np.allclose(mesh.bounds,expected_bounds,rtol=0,atol=.04):
        raise ValueError(f"Incorrect corner bounds {mesh.bounds}, expected {expected_bounds}: {path}")
    ddict_probes = []
    def probe(label,point,solid):
        ddict_probes.append({"label":label,"point":point,"solid":solid})
    for radius in (d["radius_inner"],d["radius_outer"]):
        for degrees in (30,45,60):
            angle = math.radians(degrees)
            point = [radius*math.cos(angle),radius*math.sin(angle)]
            probe("groove_floor_solid",[*point,d["groove_floor"]-(d["groove_relief_depth"] if d["groove_relief_enabled"] else 0)-.25],True)
            probe("groove_floor_void",[*point,d["groove_floor"]+.25],False)
            edge = radius+6.5
            probe("lip_solid",[edge*math.cos(angle),edge*math.sin(angle),d["body_height"]-.1],True)
        if d['groove_relief_enabled']:
            from working_corner import groove_relief_cells
            cells=groove_relief_cells(d,radius)
            for cell in cells[::max(1,len(cells)//4)]:
                angle=cell['angle']
                def place_root(across,along,z):
                    return [cell['position'][0]+across*math.cos(angle)-along*math.sin(angle),
                            cell['position'][1]+across*math.sin(angle)+along*math.cos(angle),z]
                floor=d['groove_floor']
                probe('deep_cross_slot',place_root(0,0,floor-d['groove_relief_depth']+.1),False)
                probe('deep_slot_retained_web',place_root(0,0,floor-d['groove_relief_depth']-.15),True)
                probe('first_step_cross_slot',place_root(1.2,0,floor-.1),False)
                probe('first_step_floor',place_root(1.2,0,floor-d['groove_relief_step_height']-.1),True)
                rib_angle=angle+d['groove_relief_pitch']/radius/2
                probe('retained_cross_rib',[radius*math.cos(rib_angle),radius*math.sin(rib_angle),floor-.1],True)
            for angle in (d['groove_relief_end_margin']/radius/2,math.pi/2-d['groove_relief_end_margin']/radius/2):
                probe('join_arc_not_relieved',[radius*math.cos(angle),radius*math.sin(angle),d['groove_floor']-.1],True)
    for join in d["joins"]:
        angle = math.radians(join["rotation_z"])
        def place(a,b,z):
            return [join["position"][0]+a*math.cos(angle)-b*math.sin(angle),join["position"][1]+a*math.sin(angle)+b*math.cos(angle),z]
        z = d["hole_centre_height"]
        depth = d["nut_front"]+d["nut_depth"]/2
        probe(join["name"]+"_rod_socket",place(0,1.5,z),False)
        probe(join["name"]+"_rod_overrun",place(0,d["nut_front"]+d["nut_depth"]+10,z),False)
        rear=join['total_length']
        probe('rounded_join_lower_edge',place(d['join_width']/2-.25,rear-5,.25),False)
        probe('retained_join_side',place(d['join_width']/2-.25,rear-5,d['edge_radius']+.25),True)
        for distance in (rear-.1,rear+.1,rear+5.5):
            probe('rear_rod_through',place(0,distance,z),False)
        for degrees in range(0,360,15):
            theta=math.radians(degrees)
            for radius in (4,5.75):
                a=radius*math.cos(theta)
                height=z+radius*math.sin(theta)
                probe('flat_rear_nut_bearing',place(a,rear-.1,height),True)
                probe('rear_nut_clearance',place(a,rear+.1,height),False)
                probe('rear_nut_clearance',place(a,rear+5.5,height),False)
        probe(join["name"]+"_front_wall",place(4.5,1.5,z),True)
        for distance in (3,7.5,d["nut_front"]-.25):
            for transverse in (-4.5,4.5):
                probe("retained_15mm_nut_front_land",place(transverse,distance,z),True)
        probe("nut_pocket_starts_after_front_land",place(-join["loading_sign"]*4.5,d["nut_front"]+.25,z),False)
        probe(join["name"]+"_nut_hex",place(-join["loading_sign"]*4.5,depth,z),False)
        probe(join["name"]+"_nut_entry",place(join["loading_sign"]*7.5,depth,z),False)
        probe(join["name"]+"_nut_rear_wall",place(-join["loading_sign"]*4.5,d["nut_front"]+d["nut_depth"]+1,z),True)
        probe(join["name"]+"_nut_roof",place(0,depth,z+d["nut_af"]/2+.5),True)
        if d["end_keys"]:
            from working_end_key import mating_samples
            key_z=d["key_bottom"]+d["key_height"]/4
            if join["name"].endswith("start"):
                probe("female_end_key",place(0,d["key_depth"]/2,key_z),False)
                probe('notch_exact_depth_rear_wall',place(0,d['key_socket_depth']+.05,key_z),True)
                for across in (-8.5,-4.5,4.5,8.5):
                    probe('full_width_notch_open',place(across,d['key_depth']/2,1.8),False)
                probe("key_to_nut_wall",place(0,(d["key_socket_depth"]+d["nut_front"])/2,key_z),True)
                probe("key_socket_roof",place(0,d["key_depth"]/2,d["key_socket_top"]+.4),True)
            else:
                probe("male_end_key",place(0,-d["key_depth"]/2,key_z),True)
                for across in (0,2,4):
                    foot=d['corner_radius']-(d['corner_radius']**2-across**2)**.5
                    probe('rounded_tongue_underside_void',place(across,-d['key_depth']/2,foot-.15),False)
                    probe('rounded_tongue_underside_solid',place(across,-d['key_depth']/2,foot+.15),True)
                probe("male_end_key_top",place(0,-d["key_depth"]/2,d["key_bottom"]+d["key_height"]+.3),False)
            for across,along,z_sample in mating_samples(d):
                female=join["name"].endswith("start")
                probe("mating_key_clearance" if female else "mating_key_material",
                    place(across,along if female else -along,z_sample),not female)
    for x,y in d["mounting_holes"]:
        probe("mount_hole",[x,y,d["body_height"]-d["base_depth"]/2],False)
    for x,y in ((120,20),(20,120)):
        probe("bridge_bed_contact",[x,y,d["body_height"]-.1],True)
    for x,y,degrees in ((105,60,30),(60,105,60)):
        angle=math.radians(degrees)
        probe("middle_brace_bed_contact",[x-5*math.sin(angle),y+5*math.cos(angle),d["body_height"]-.1],True)
    for tab in d["tabs"]:
        for x,y in tab["holes"]:
            radius=math.hypot(x,y)
            sign=1 if tab["side"]=="outside" else -1
            probe("rectangular_tab_rim",[x+sign*5*x/radius,y+sign*5*y/radius,d["body_height"]-.1],True)
    import oobb
    for x,y in d["m3_holes"]:
        z=d["body_height"]-d["base_depth"]/2
        probe("inset_m3_hole",[x,y,z],False)
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            rim=oobb.gv("hole_radius_m3",mode)+2
            probe("m3_retained_surround",[x+rim*dx,y+rim*dy,z],True)
    if d["mount_style"]=="base_plate":
        probe('rounded_plate_top_edge',[-6.75,67.5,d['body_height']-.25],False)
        probe('rounded_plate_bottom_edge',[-6.75,67.5,d['body_height']-d['base_depth']+.25],False)
        probe('retained_plate_edge_middle',[-6.75,67.5,d['body_height']-d['base_depth']/2],True)
        for x,y in ((0,0),(0,135),(135,0),(135,135)):
            probe("full_plate_corner_grid_hole",[x,y,d["body_height"]-1.5],False)
        probe("rail_covers_intersecting_plate_hole",[60,60,d["body_height"]-1.5],True)
    probe("full_plate_or_open_centre",[37.5,37.5,d["body_height"]-1],d["mount_style"] == "base_plate")
    actual = mesh.contains(np.array([item["point"] for item in ddict_probes]))
    for item,found in zip(ddict_probes,actual):
        if bool(found) != item["solid"]:
            raise ValueError(f"Geometry check failed: {item['label']} at {item['point']}, expected solid={item['solid']}: {path}")
    return {"file":str(path.relative_to(PROJECT)),"watertight":True,"single_solid":True,
            "bounds_mm":original_bounds.tolist(),"geometry_probes_passed":len(ddict_probes),
            "nut_roof_mm":d["nut_roof"],"nut_front_mm":d["nut_front"],"join_boss_length_mm":d["join_length"],
            "rear_bearing_face_mm":d['join_total_length'],"rear_bearing_face_inner_mm":d['join_total_length_inner'],
            "edge_radius_mm":d['edge_radius'],"plate_corner_radius_mm":d['tab_corner_radius'],"rod_passage_mm":d['socket_depth'],
            "mounting_holes":len(d["mounting_holes"]),"plate_grid_positions":len(d["plate_holes"]),
            "combined_mounting_plates":len(d["tabs"]),"m3_holes":len(d["m3_holes"]),
            "volume_mm3":float(mesh.volume),"orientation":mode,
            "groove_relief_enabled":d['groove_relief_enabled'],
            "groove_relief_min_web_mm":d['groove_relief_min_web']}


def verify_all(**kwargs):
    include_native = kwargs.get("include_native",False)
    ddict_results = []
    for entry in parts(**kwargs):
        for mode in ("true","3dpr"):
            result = verify_mesh(entry["folder"]/f"{mode}.stl",entry["part"]["oobb_details"],mode=mode)
            ddict_results.append(result)
            if include_native and entry["part"]["oobb_details"].get("run_solidcraft") is not False:
                native = verify_mesh(entry["folder"]/f"{mode}_solidcraft.stl",entry["part"]["oobb_details"],mode=mode)
                if abs(native["volume_mm3"]-result["volume_mm3"])/result["volume_mm3"] > .005:
                    raise ValueError(f"Native/SCAD volume mismatch: {entry['folder']} [{mode}]")
                ddict_results.append(native)
    path = PROJECT/"build/corner_validation.json"
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(ddict_results,indent=2),encoding="utf-8")
    return ddict_results


def main(**kwargs):
    render = kwargs.get("render_presentation",True)
    force = kwargs.get("force_render",False)
    import oobb
    scripts = Path(oobb.__file__).parent/"presentation/scripts"
    spec = importlib.util.spec_from_file_location("_corner_oobb_style",scripts/"catalogue.py")
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    entries = parts(**kwargs)
    if not entries:
        return
    verify_all(**kwargs)
    write_drawings(**kwargs)
    ddict_jobs = []
    for entry in entries:
        folder = entry["folder"]
        directory = PROJECT/"build/presentation"/folder.name
        directory.mkdir(parents=True,exist_ok=True)
        source=folder/'true.stl'
        printable=parameters(entry['part']['oobb_details'],mode='3dpr')
        if printable['groove_relief_enabled']:
            mesh=trimesh.load_mesh(folder/'3dpr.stl')
            flip=trimesh.transformations.rotation_matrix(math.pi,[1,0,0])
            flip[2,3]=printable['body_height']
            mesh.apply_transform(np.linalg.inv(flip))
            source=directory/'presentation_source.stl'
            mesh.export(source)
        key = hashlib.sha256(source.read_bytes()+(scripts/"render_catalogue.py").read_bytes()).hexdigest()
        keyfile = directory/"render_key.txt"
        if force or not keyfile.is_file() or keyfile.read_text()!=key or not all((directory/f"{view}.png").is_file() for view in ("angle","top")):
            ddict_jobs.append({"source":str(source),"directory":str(directory),"key":key})
    if render and ddict_jobs:
        jobfile = PROJECT/"build/presentation/corner_jobs.json"
        jobfile.write_text(json.dumps(ddict_jobs,indent=2),encoding="utf-8")
        subprocess.run([style.find_blender(None),"--background","--python",str(scripts/"render_catalogue.py"),"--",str(jobfile)],check=True)
        for job in ddict_jobs:
            (Path(job["directory"])/"render_key.txt").write_text(job["key"])
    rows = []
    for entry in entries:
        folder, details = entry["folder"], entry["part"]["oobb_details"]
        d = parameters(details,mode="3dpr")
        nominal = parameters(details,mode="true")
        label = f"R90 corner — {details['track_family']} — {d['mount_style']}"
        presentation_source=PROJECT/'build/presentation'/folder.name/'presentation_source.stl'
        mesh = trimesh.load_mesh(presentation_source if d['groove_relief_enabled'] else folder/'true.stl')
        if render:
            style.sheet(PROJECT/"build/presentation"/folder.name,folder/"corner_presentation.png",label,mesh.extents.tolist())
        readme = f'''# {label}

AI-generated images and instructions. Errors possible.

![CAD render of the R90 corner](corner_presentation.png)

Two 90° rails for a single rigid axle/reel, at **{d['track_spacing']:g} mm groove-centre spacing**. Inner radius is 90 mm; outer radius is {d['radius_outer']:g} mm. Rails retain the 14 mm wide section and 6 mm deep running groove.

**Mounting:** {"149 × 149 mm OOBB plate with the full 10 × 10 M6 pattern" if d['mount_style']=='base_plate' else "Four mounting trestles"}, {d['base_depth']:g} mm thick, flush with the rail lips. Trestles terminate between the opposing rail walls, with a hidden 0.25 mm bonding land inside each lip; they neither cross a running groove nor protrude past the rails. The intermediate 30°/60° ties carry holes at (105,60) and (60,105).

Adjacent collinear mounting holes share single OOBB plates: {len(d['tabs'])} rounded rectangles carry {len(d['outside_holes'])} outer and {len(d['inside_holes'])} inner M6 positions, selected within {d['tab_reach']:g} mm of the rail edges. Every outline uses **R7 corners** and integer OOBB proportions (15 × units − 1 mm). Rounded end corners overlap the curved rail by at least {d['tab_end_overlap']:g} mm radially; the common groove cutters keep both running channels open. All M6 centres retain the global 15 mm lattice. **{len(d['m3_holes'])} M3 holes** are inset into these added plates, with shared OOBB Ø3 nominal / Ø3.6 print sizes, at least {d['m3_edge_wall']:g} mm material to the plate edge and {d['m3_hole_ligament']:g} mm between neighbouring holes. M3 positions prefer the 7.5 mm global lattice; isolated angled plates can use a local 7.5 mm offset. The full plate is drilled with all 100 standard positions as its own OOBB group; joining rail solids cover intersecting grid holes so the running lips are preserved. Thus not every plate position is an exposed through-hole. Assembled envelope is {' × '.join(f'{v:g}' for v in mesh.extents)} mm; rails/added plates project beyond the nominal deck.

**Joins:** four Ø{d['hole_diameter_actual']:g} mm straight rod passages, inner {d['socket_depth_inner']:g} / outer {d['socket_depth']:g} mm long, centred 7.5 mm above the rail bottom. Each has a thicker M6 hex nut pocket beginning {d['nut_front']:g} mm behind its join face. Load nuts from outside the track pair (inner-track slots open toward the centre, outer-track slots outward), then insert threaded rods through the adjacent straight rails. The straight blocks extend inner {d['join_length_inner']:g} / outer {d['join_length']:g} mm plus {d['rear_bearing_depth']:g} mm rear pads, placing flat nut faces at {d['join_total_length_inner']:g}/{d['join_total_length']:g} mm. Exposed upper/lower edges use R{d['edge_radius']:g} rounds and plate plan corners use R{d['tab_corner_radius']:g}; mating faces remain square. They reach the rail-lip plane for face-down printing. Both rod passages extend through their respective rear faces. A rear nut can clamp against the exposed face as an alternative to the captive pocket; allow extra rod length for the rear face, nut and protrusion. Selected mounting holes remain open through the longer blocks, but crossing vertical bolts and longitudinal rods cannot occupy the same crossing. [Rear bearing detail](rear_bearing.svg). Extremely long rods can still meet another part of the assembly. Nut primitives use `overhang=True` and shared OOBB allowance, with 1 mm added pocket depth. The print pocket is {d['nut_depth']:g} mm long and {d['nut_af']:.3f} mm across flats, plus 0.1 mm loading-slot height clearance. Minimum slot roof below the groove is {d['nut_roof']:.3f} mm.

**Underside keys:** both tracks have full-width open notches at their Y=0 start faces and male tongues at their X=0 finish faces, matching every straight rail. Tongues project {d['key_depth']:g} mm beyond the finish face, are {d['key_width']:g} mm wide and {d['key_height']:g} mm high at the root, and start {d['key_bottom']:g} mm above the bottom. Their upper face slopes toward the tip ({math.degrees(math.atan2(d['key_height']-d['key_tip_height'],d['key_depth'])):.1f}° at these dimensions), forming a progressive overhang in the face-down print. Pockets open underneath with {d['key_clearance_actual']:g} mm print clearance on each side, above and behind. There is {d['key_to_nut_wall']:g} mm of axial material before the nut pocket; the M6 rod bore stays clear. [Common key interface SVG](end_key.svg).

**Print:** the supplied `3dpr.stl` is track-face-down, with the deck/bridges and rail lips on Z=0. The grooves remain open and close with short bridges above the bed; no suspended full plate is present. No support geometry is included. Physical bridge quality, nut insertion and rod fit need a trial print. Lip-level material between the rails must also clear the chosen reel/axle.

Nominal rail height is {nominal['body_height']:g} mm with Ø{nominal['hole_diameter_actual']:g} sockets. Print height is {d['body_height']:g} mm with Ø{d['hole_diameter_actual']:g} sockets, matching the straight-rail print allowance. R90 is a prototype curve; smooth running of a rigid reel has not been physically established.

[Printable STL](3dpr.stl) · [Print SCAD](3dpr.scad) · [Nominal STL](true.stl) · [Nominal SCAD](true.scad) · [Join/mounting SVG](corner_plan.svg)

[Part metadata](working.yaml) · [Build notes](../../CORNER_BUILDING.md)

Corner STEP/native exports are disabled because the current native kernel fails the curved Boolean cuts. Production SCAD/STL generation is enabled and checked by make-all.

Rebuild through `python action_make_all.py`. Edit declarations in `working_oomp_populate.py`, dimensions in `working_corner.py`, and OOBB construction in `working_scad.get_corner_version_1`. The local `components/corner_revolve` primitive constructs a 90° radius/Z revolution through the OOBB/OPSC registry without changing the shared library checkout. Its native adapter remains experimental and disabled for production corners.
'''
        if kwargs.get("write_legacy_readmes", False):
            (folder/"README.md").write_text(readme,encoding="utf-8")
        (folder/"corner_manifest.json").write_text(json.dumps({"nominal":nominal,"printable":d,"source_stl_sha256":hashlib.sha256((folder/"true.stl").read_bytes()).hexdigest()},indent=2),encoding="utf-8")
        rel = folder.relative_to(PROJECT).as_posix()
        rows.append(f"| {details['track_family']} | {d['track_spacing']:g} mm | {d['mount_style']} | [Files]({rel}/README.md) | [STL]({rel}/3dpr.stl) |")
    if not kwargs.get("write_legacy_readmes", False):
        return
    root = PROJECT/"README.md"
    content = root.read_text(encoding="utf-8")
    table = "\nR90 corners, with lip-level braces/tabs, outside-loaded M6 nuts and rod overrun clearance:\n\n| Family | Groove spacing | Mounting | Part folder | Printable file |\n| --- | --- | --- | --- | --- |\n"+"\n".join(rows)+"\n\n"
    start,end = "<!-- corner-catalogue:start -->", "<!-- corner-catalogue:end -->"
    block = start+table+end+"\n\n"
    if start in content and end in content:
        a,b=content.index(start),content.index(end)+len(end)
        content=content[:a]+block.rstrip()+content[b:]
    else:
        content = content.replace("\n## Assembly\n","\n"+block+"## Assembly\n")
    root.write_text(content,encoding="utf-8")


if __name__ == "__main__":
    main()
