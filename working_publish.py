"""Publish individual rail files, true-scale sections and shared OOBB renders."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import math

import numpy as np
import trimesh
import yaml
from shapely.geometry import LineString, Point, Polygon, box
from shapely.affinity import translate
from shapely.ops import polygonize, unary_union

from working_rail import dimensions, outline

PROJECT = Path(__file__).resolve().parent


def rail_parts(**kwargs):
    project = Path(kwargs.get("project", PROJECT))
    ddict_parts = []
    for path in sorted((project / "parts").glob("*/working.yaml")):
        part = yaml.safe_load(path.read_text(encoding="utf-8"))
        if part.get("oobb_details", {}).get("oobb_type") in ("rail_length","rail_end"):
            ddict_parts.append({"folder": path.parent, "part": part})
    return ddict_parts


def write_sections(**kwargs):
    scale = kwargs.get("section_scale", 20)
    for entry in rail_parts(**kwargs):
        folder = entry["folder"]
        details = entry["part"]["oobb_details"]
        for mode in ("true", "3dpr"):
            options = dict(details)
            options["mode"] = mode
            d = dimensions(**options)
            points = outline(**options)
            drawing_scale=min(scale,420/d["body_height"])
            def x(value):
                return 360 + value * drawing_scale
            def y(value):
                return 550 - value * drawing_scale
            path = "M" + " L".join(f"{x(a):.4f},{y(b):.4f}" for a, b in points) + " Z"
            h = d["hole_diameter_actual"] * drawing_scale / 2
            cx, cy = x(0), y(d["hole_centre_height"])
            path += f" M{cx+h},{cy} A{h},{h} 0 1 0 {cx-h},{cy} A{h},{h} 0 1 0 {cx+h},{cy} Z"
            text = f'''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="680" viewBox="0 0 920 680">
<title>Rail length section, {mode}</title><rect width="920" height="680" fill="#f6f4ef"/>
<style>text{{font-family:Segoe UI,Arial,sans-serif;fill:#243a3b}}</style>
<text x="40" y="55" font-size="28">Rail {details['width']} × {details['height']} OOBB — typical rail section — {mode}</text>
<path d="{path}" fill="#00B1B7" fill-rule="evenodd" stroke="#243a3b" stroke-width="2"/>
<text x="555" y="170" font-size="22">14 mm wide</text>
<text x="555" y="210" font-size="22">{d['body_height']:g} mm overall height</text>
<text x="555" y="250" font-size="22">6 mm groove depth</text>
<text x="555" y="290" font-size="22">R{d['groove_radius']:g} groove; {d['groove_mouth']:g} mm mouth</text>
<text x="555" y="330" font-size="22">3 mm web above bore</text>
<text x="555" y="370" font-size="22">Ø{d['hole_diameter_actual']:g} mm rod bore</text>
<text x="555" y="410" font-size="22">Hole centre 7.5 mm from base</text>
<text x="555" y="450" font-size="22">R7 lower corners</text>
<text x="40" y="600" font-size="19">Assembled section of one rail, away from a transverse hole. See rail_plan.svg for layout.</text>
<text x="40" y="642" font-size="16">AI-generated section drawing. Errors possible.</text></svg>'''
            # Keep annotations correct when the editable generation parameters change.
            text = text.replace("14 mm wide", f"{d['rail_width_mm']:g} mm wide")
            text = text.replace("6 mm groove depth", f"{d['groove_depth']:g} mm groove depth")
            text = text.replace("3 mm web above bore", f"{d['web']:g} mm web above bore")
            text = text.replace("Hole centre 7.5 mm from base", f"Hole centre {d['hole_centre_height']:g} mm from base")
            text = text.replace("R7 lower corners", f"R{d['corner_radius']:g} lower corners")
            if not d["groove_enabled"]:
                text=text.replace(f"{d['groove_depth']:g} mm groove depth","Solid top: no running groove")
                text=text.replace(f"R{d['groove_radius']:g} groove; {d['groove_mouth']:g} mm mouth","Same outer profile as the track")
            if d["side_hole_rows"]:
                text=text.replace('Assembled section of one rail, away from a transverse hole. See rail_plan.svg for layout.',
                    f"Cross holes: {len(d['side_hole_rows'])} per rail at Z={d['cross_hole_centre_height']:g} mm. See rail_plan.svg.")
            (folder / f"section_{mode}.svg").write_text(text, encoding="utf-8")
        write_plan(folder,**details)
        from working_end_key import write_drawing
        write_drawing(folder,dimensions(**{**details,"mode":"3dpr"}))


def write_plan(folder,**kwargs):
    d=dimensions(**kwargs)
    scale=min(kwargs.get("plan_scale",5),480/d["total_length_mm"])
    def x(value):
        return 290+scale*value
    def y(value):
        return 340-scale*value
    gauge_label=f" — {d['track_spacing']:g} mm {kwargs.get('track_family','oobb')}" if len(d["rail_centres"])==2 else ""
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="680" viewBox="0 0 1000 680"><rect width="1000" height="680" fill="#f6f4ef"/><g font-family="Segoe UI,Arial" fill="#243a3b"><text x="40" y="55" font-size="26">Rail {kwargs.get("width",1)} × {kwargs.get("height",1)} OOBB{gauge_label} — plan</text>'
    for row in d["beam_rows"]:
        span=d["track_spacing"]-d["rail_width_mm"]+2*d["beam_bond"]
        svg+=f'<rect x="{x(-span/2)}" y="{y(row+d["beam_width"]/2)}" width="{span*scale}" height="{d["beam_width"]*scale}" fill="#00B1B7"/>'
    for centre in d["rail_centres"]:
        svg+=f'<rect x="{x(centre-7)}" y="{y(d["length_mm"]/2)}" width="{14*scale}" height="{d["length_mm"]*scale}" fill="#00B1B7"/>'
        if d["groove_enabled"]:
            svg+=f'<rect x="{x(centre-6)}" y="{y(d["length_mm"]/2)}" width="{12*scale}" height="{d["length_mm"]*scale}" fill="#f6f4ef"/>'
        svg+=f'<path d="M{x(centre)},{y(-d["length_mm"]/2)} V{y(d["length_mm"]/2)}" stroke="#914e7d" stroke-dasharray="5 4" fill="none"/>'
        for row in d["side_hole_rows"]:
            svg+=f'<path d="M{x(centre-7)},{y(row)} H{x(centre+7)}" stroke="#914e7d" stroke-width="{6*scale}" stroke-dasharray="4 3" opacity=".5"/>'
    for px,py in d["beam_holes"]:
        svg+=f'<circle cx="{x(px)}" cy="{y(py)}" r="{3*scale}" fill="white" stroke="#243a3b"/>'
    half_grid=kwargs.get("height",1)*15/2
    for tick in range(-3,4):
        value=tick*15
        svg+=f'<path d="M{x(value)},{y(-half_grid)} V{y(half_grid)}" stroke="#50676b" stroke-opacity=".22" fill="none"/>'
    for row in range(int(kwargs.get("height",1))):
        value=(row-(kwargs.get("height",1)-1)/2)*15
        svg+=f'<path d="M{x(-45)},{y(value)} H{x(45)}" stroke="#50676b" stroke-opacity=".22" fill="none"/>'
    notes=[]
    notes.append(f"Length {d['length_mm']:g} mm; overall width {d['width_mm']:g} mm")
    notes.append("15 mm OOBB grid; purple = hidden bores")
    notes.append(f"{len(d['side_hole_rows'])} transverse M6 holes per rail")
    notes.append(f"Cross-hole centre height {d['cross_hole_centre_height']:g} mm")
    notes.append(f"Longitudinal bore height {d['hole_centre_height']:g} mm")
    notes.append("All grid positions drilled" if d['side_hole_layout']=='all' else "First and last grid rows have no side holes")
    if not d['groove_enabled']:
        notes.append("Solid-topped end stop; no running groove")
    if len(d["rail_centres"])==2:
        notes.append(f"Groove centres {d['track_spacing']:g} mm apart")
        notes.append(f"{len(d['beam_rows'])} lip-level beams; {d['beam_depth']:g} mm thick")
        notes.append("Beam M6 holes on the same 15 mm grid")
        notes.append("One end joiner; print joined end on the bed")
    for index,note in enumerate(notes):
        svg+=f'<text x="550" y="{160+36*index}" font-size="18">{note}</text>'
    svg+='<text x="40" y="630" font-size="17">Assembled top view; dimensions in mm. AI-generated CAD drawing.</text></g></svg>'
    (folder/"rail_plan.svg").write_text(svg,encoding="utf-8")


def verify_mesh(path, **kwargs):
    mode = kwargs.get("mode", "true")
    tolerance = kwargs.get("tolerance", 0.025)
    d = dimensions(**kwargs)
    mesh = trimesh.load_mesh(path, process=True)
    expected = [d["width_mm"], d["total_length_mm"], d["body_height"]]
    paired=len(d["rail_centres"])==2
    if mode == "3dpr":
        expected = [d["width_mm"], d["body_height"], d["total_length_mm"]]
    if not mesh.is_watertight or not mesh.is_winding_consistent or len(mesh.split()) != 1:
        raise ValueError(f"Not one closed, consistently wound solid: {path}")
    if not np.allclose(mesh.extents, expected, atol=tolerance, rtol=0):
        raise ValueError(f"Incorrect envelope {mesh.extents}, expected {expected}: {path}")
    original_bounds=mesh.bounds.copy()
    if mode=="3dpr":
        if abs(mesh.bounds[0,2])>tolerance:
            raise ValueError(f"Print STL does not sit at Z=0: {path}")
        placement=trimesh.transformations.rotation_matrix(math.pi/2,[1,0,0])
        placement[2,3]=d["length_mm"]/2
        mesh.apply_transform(np.linalg.inv(placement))
    # Sample near the male body end, clear of its last transverse row and female pocket.
    sample_y=d["length_mm"]/2-1
    section = mesh.section(plane_normal=[0,1,0], plane_origin=[0,sample_y,0])
    if section is None:
        raise ValueError(f"Missing middle section: {path}")
    lines = []
    for curve in section.discrete:
        coordinates = [(p[0], p[2]) for p in curve]
        lines.append(LineString(coordinates))
    polygons = list(polygonize(unary_union(lines)))
    expected_section = Polygon(outline(**kwargs)).difference(Point(0, d["hole_centre_height"]).buffer(d["hole_diameter_actual"] / 2, quad_segs=128))
    for centre in d["rail_centres"]:
        candidates=[]
        for polygon in polygons:
            clipped=polygon.intersection(box(centre-7,-1,centre+7,d["body_height"]+1))
            if clipped.area>0:
                candidates.append(clipped)
        actual=max(candidates,key=lambda polygon:polygon.area)
        if len(actual.interiors)!=1:
            raise ValueError(f"Expected a longitudinal bore in each rail: {path}")
        bore=Polygon(actual.interiors[0])
        low_x,low_z,high_x,high_z=bore.bounds
        if not np.allclose([high_x-low_x,high_z-low_z,(high_x+low_x)/2,(high_z+low_z)/2],
                [d["hole_diameter_actual"],d["hole_diameter_actual"],centre,d["hole_centre_height"]],atol=tolerance,rtol=0):
            raise ValueError(f"Incorrect rod bore: {path}")
        expected_boundary=translate(expected_section,xoff=centre).boundary
        if actual.boundary.hausdorff_distance(expected_boundary)>tolerance:
            raise ValueError(f"Incorrect rail profile or groove/web: {path}")
    import oobb
    radius=oobb.gv("hole_radius_m6",mode)
    # Measure the side-hole circles in a plane clear of the longitudinal bore.
    # This verifies actual row spacing/diameter, beyond testing empty centres.
    for centre in d["rail_centres"]:
        side_section=mesh.section(plane_normal=[1,0,0],plane_origin=[centre+6,0,0])
        side_lines=[]
        for curve in side_section.discrete:
            side_lines.append(LineString([(point[1],point[2]) for point in curve]))
        side_polygon=max(polygonize(unary_union(side_lines)),key=lambda polygon:polygon.area)
        circles=sorted((Polygon(ring) for ring in side_polygon.interiors),key=lambda polygon:polygon.centroid.x)
        if len(circles)!=len(d["side_hole_rows"]):
            raise ValueError(f"Incorrect side-hole count: {path}")
        for circle,row in zip(circles,d["side_hole_rows"]):
            ymin,zmin,ymax,zmax=circle.bounds
            if not np.allclose([(ymin+ymax)/2,(zmin+zmax)/2,ymax-ymin,zmax-zmin],
                    [row,d["cross_hole_centre_height"],2*radius,2*radius],atol=tolerance,rtol=0):
                raise ValueError(f"Incorrect side-hole centres or diameter: {path}")
    upper=expected_section.area*d["length_mm"]*len(d["rail_centres"])
    if d["end_keys"]:
        from working_end_key import key_volumes
        added,removed=key_volumes(d,expected_section)
        upper+=(added-removed)*len(d["rail_centres"])
    if paired:
        upper+=(d["track_spacing"]-d["rail_width_mm"])*d["beam_width"]*d["beam_depth"]*len(d["beam_rows"])
        upper-=len(d["beam_holes"])*math.pi*radius**2*d["beam_depth"]
    maximum_side_removal=len(d["side_hole_rows"])*len(d["rail_centres"])*math.pi*radius**2*d["rail_width_mm"]
    if not upper-maximum_side_removal-upper*.002 <= mesh.volume <=upper*1.002:
        raise ValueError(f"Incorrect rail/beam volume: {path}")
    ddict_probes=[]
    def probe(label,point,solid):
        ddict_probes.append({"label":label,"point":point,"solid":solid})
    for centre in d["rail_centres"]:
        if d["end_keys"]:
            from working_end_key import mating_samples
            low=-d["length_mm"]/2
            high=d["length_mm"]/2
            key_z=d["key_bottom_height"]+d["key_height"]/4
            probe("female_key_socket",[centre,low+d["key_depth"]/2,key_z],False)
            probe("key_socket_closed_rear",[centre,low+d["key_socket_depth"]+.05,key_z],True)
            probe("key_socket_retained_roof",[centre,low+d["key_depth"]/2,d["key_socket_top_height"]+.4],True)
            probe("projecting_key",[centre,high+d["key_depth"]/2,key_z],True)
            for across in (-4.5,4.5):
                probe('full_width_notch_open',[centre+across,low+d['key_depth']/2,d['key_z_offset']+1.8],False)
            for across in (0,2,4):
                foot=d['corner_radius']-(d['corner_radius']**2-across**2)**.5+d['key_z_offset']
                probe('rounded_tongue_underside_void',[centre+across,high+d['key_depth']/2,foot-.15],False)
                probe('rounded_tongue_underside_solid',[centre+across,high+d['key_depth']/2,foot+.15],True)

            probe("key_exposed_above",[centre,high+d["key_depth"]/2,d["key_bottom_height"]+d["key_height"]+.3],False)
            if d['key_z_offset']:
                probe('key_socket_retained_floor',[centre,low+d['key_depth']/2,d['key_socket_floor']-.3],True)
                probe('no_old_lower_female_key',[centre,low+d['key_depth']/2,.5],True)
                probe('no_old_lower_male_key',[centre,high+d['key_depth']/2,.5],False)
            probe("no_reversed_female_key",[centre,low-d["key_depth"]/2,key_z],False)
            for x,along,z in mating_samples(d):
                probe("mating_tongue_material",[centre+x,high+along,z],True)
                probe("mating_tongue_fits_socket",[centre+x,low+along,z],False)
        for y in np.linspace(-d["length_mm"]/2+.5,d["length_mm"]/2-.5,11):
            probe("longitudinal_bore",[centre,y,d["hole_centre_height"]],False)
            probe("groove_floor",[centre,y,d["groove_floor"]-.25],True)
            probe("open_groove" if d["groove_enabled"] else "solid_stop_top",[centre,y,d["groove_floor"]+.25],not d["groove_enabled"])
        for row in d["side_hole_rows"]:
            for dx in (-6,-4,0,4,6):
                probe("transverse_bore",[centre+dx,row,d["cross_hole_centre_height"]],False)
            probe("side_bore_retained_crown",[centre+5,row,d["cross_hole_centre_height"]+radius+.5],True)
            if d['cross_hole_centre_height']!=d['hole_centre_height']:
                probe("no_upper_cross_hole",[centre+5,row,d['hole_centre_height']],True)
        if d['side_hole_layout']=='interior':
            for row in (-(kwargs.get("height",1)-1)*15/2,(kwargs.get("height",1)-1)*15/2):
                probe("skipped_end_side_row",[centre+5,row,d["cross_hole_centre_height"]],True)
        elif d['cross_hole_centre_height']!=d['hole_centre_height']:
            probe('no_lower_longitudinal_bore',[centre,sample_y,d['cross_hole_centre_height']],True)
    for x,y in d["beam_holes"]:
        probe("beam_m6_grid_hole",[x,y,d["body_height"]-d["beam_depth"]/2],False)
    for row in d["beam_rows"]:
        for x in (-22,22):
            probe("beam_contact",[x,row,d["body_height"]-.2],True)
    if paired and kwargs.get("height",1)>1:
        probe("open_middle_after_end_joiner",[0,0,d["body_height"]-1],False)
        probe("no_far_end_joiner",[0,-d["beam_rows"][0],d["body_height"]-1],False)
    found=mesh.contains(np.array([item["point"] for item in ddict_probes]))
    for item,value in zip(ddict_probes,found):
        if bool(value)!=item["solid"]:
            raise ValueError(f"Failed {item['label']} at {item['point']}: {path}")
    return {"file": str(path.relative_to(PROJECT)), "watertight": True,
            "single_solid": True, "dimensions_mm": (original_bounds[1]-original_bounds[0]).tolist(),
            "hole_diameter_mm": high_x-low_x, "hole_centre_height_mm": (high_z+low_z)/2,
            "web_mm":d["web"],"groove_depth_mm":d["groove_depth"],"volume_mm3":float(mesh.volume),
            "rail_centres_x_mm":d["rail_centres"],"track_spacing_mm":d["track_spacing"],
            "side_hole_rows_y_mm":d["side_hole_rows"],"side_holes_per_rail":len(d["side_hole_rows"]),
            "cross_hole_centre_height_mm":d['cross_hole_centre_height'],
            "groove_enabled":d['groove_enabled'],
            "key_projection_mm":d["key_depth"] if d["end_keys"] else 0,
            "key_z_offset_mm":d['key_z_offset'],"key_tongue_bottom_mm":d['key_bottom_height'],
            "geometry_probes_passed":len(ddict_probes)}


def verify_all(**kwargs):
    include_native = kwargs.get("include_native", False)
    ddict_results = []
    for entry in rail_parts(**kwargs):
        details = entry["part"]["oobb_details"]
        for mode in ("true", "3dpr"):
            options = dict(details)
            options["mode"] = mode
            ddict_results.append(verify_mesh(entry["folder"] / f"{mode}.stl", **options))
            if include_native and details.get("run_solidcraft") is not False:
                ddict_results.append(verify_mesh(entry["folder"] / f"{mode}_solidcraft.stl", **options))
    report = PROJECT / "build/rail_validation.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(ddict_results, indent=2), encoding="utf-8")
    verify_mixed_height_joins(**kwargs)
    return ddict_results


def verify_mixed_height_joins(**kwargs):
    """Probe both actual-STL mating directions with running grooves level."""
    from working_end_key import mating_samples
    project=Path(kwargs.get('project',PROJECT))
    ddict_results=[]
    entries=rail_parts(**kwargs)
    standard={}
    for entry in entries:
        details=entry['part']['oobb_details']
        if details['oobb_type']=='rail_length' and details.get('key_z_offset',0)==0:
            standard[(details['width'],details.get('track_spacing'),details['height'])]=entry
    for tall in entries:
        td=tall['part']['oobb_details']
        if td['oobb_type']!='rail_length' or td.get('side_hole_layout')!='all': continue
        base=standard[(td['width'],td.get('track_spacing'),td['height'])]
        for mode in ('true','3dpr'):
            sd=dimensions(**{**base['part']['oobb_details'],'mode':mode})
            d=dimensions(**{**td,'mode':mode})
            lift=d['groove_floor']-sd['groove_floor']
            if not math.isclose(sd['hole_centre_height']+lift,d['hole_centre_height']):
                raise ValueError('Mixed-height rail bores do not align')
            meshes=[]
            for entry,profile in ((base,sd),(tall,d)):
                mesh=trimesh.load_mesh(entry['folder']/f'{mode}.stl')
                if mode=='3dpr':
                    placement=trimesh.transformations.rotation_matrix(math.pi/2,[1,0,0])
                    placement[2,3]=profile['length_mm']/2
                    mesh.apply_transform(np.linalg.inv(placement))
                meshes.append(mesh)
            for male_index in (0,1):
                profiles=(sd,d)
                lifts=(lift,0)
                female_index=1-male_index
                male=profiles[male_index]
                female=profiles[female_index]
                male_points=[]
                female_points=[]
                for centre in male['rail_centres']:
                    for x,along,z in mating_samples(male):
                        male_points.append([centre+x,male['length_mm']/2+along,z])
                        female_points.append([centre+x,-female['length_mm']/2+along,z+lifts[male_index]-lifts[female_index]])
                if not meshes[male_index].contains(np.array(male_points)).all():
                    raise ValueError('Missing male key in mixed-height join')
                if meshes[female_index].contains(np.array(female_points)).any():
                    raise ValueError('Key collision in mixed-height join')
                ddict_results.append({'standard_id':base['part']['id'],'taller_id':tall['part']['id'],
                    'mode':mode,'male':'standard' if male_index==0 else 'taller',
                    'standard_lift_mm':lift,'tongue_samples':len(male_points),
                    'grooves_and_bores_aligned':True,'tongue_present':True,'socket_clear':True})
    report={'status':'PASS','joins_checked':len(ddict_results),'checks':ddict_results,
        'scope':'Exported mesh probes; physical fit remains untested.'}
    path=project/'build/key_alignment_validation.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


def render_parts(entries, **kwargs):
    render = kwargs.get("render_presentation", True)
    force_render = kwargs.get("force_render", False)
    import oobb
    scripts = Path(oobb.__file__).parent / "presentation/scripts"
    spec = importlib.util.spec_from_file_location("_oobb_catalogue_style", scripts / "catalogue.py")
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    ddict_jobs = []
    for entry in entries:
        folder = entry["folder"]
        directory = PROJECT / "build/presentation" / folder.name
        directory.mkdir(parents=True, exist_ok=True)
        render_key = hashlib.sha256((folder / "true.stl").read_bytes() + (scripts / "render_catalogue.py").read_bytes()).hexdigest()
        key_file = directory / "render_key.txt"
        if force_render or not key_file.is_file() or key_file.read_text() != render_key or not all((directory / f"{view}.png").is_file() for view in ("angle", "top")):
            ddict_jobs.append({"source": str(folder / "true.stl"), "directory": str(directory), "key": render_key})
    if render and ddict_jobs:
        job_file = PROJECT / "build/presentation/jobs.json"
        job_file.write_text(json.dumps(ddict_jobs, indent=2), encoding="utf-8")
        subprocess.run([style.find_blender(None), "--background", "--python", str(scripts / "render_catalogue.py"), "--", str(job_file)], check=True)
        for job in ddict_jobs:
            (Path(job["directory"]) / "render_key.txt").write_text(job["key"])
    return style


def main(**kwargs):
    render = kwargs.get("render_presentation", True)
    entries = rail_parts(**kwargs)
    verify_all(**kwargs)
    style = render_parts(entries, **kwargs)
    rows = []
    for entry in entries:
        folder, part = entry["folder"], entry["part"]
        details = part["oobb_details"]
        true = dimensions(**details)
        print_options = dict(details)
        print_options["mode"] = "3dpr"
        printed = dimensions(**print_options)
        paired=len(true["rail_centres"])==2
        gauge_label=f" — {true['track_spacing']:g} mm {details.get('track_family','oobb')}" if paired else ""
        family_label="End stop" if details['oobb_type']=='rail_end' else "Rail length"
        depth_label=f" — {true['body_height']:g} mm depth" if true['hole_centre_height']>7.5 else ""
        label=f"{family_label} — {details['width']} × {details['height']} OOBB{gauge_label}{depth_label}"
        arrangement=f"Two straight rails at {true['track_spacing']:g} mm groove-centre spacing, {true['width_mm']:g} mm overall width" if paired else f"One straight rail, {true['width_mm']:g} mm wide"
        print_orientation="Joined end on bed; rails along Z" if paired else "One end on bed; rail along Z"
        print_instruction="Print the supplied STL upright on the joined end. Both rails and the single end joiner start on Z=0; no upper joining beam is present. Its longitudinal bores and grooves run vertically in the print file." if paired else "Print the supplied STL upright on its flat end. Its longitudinal bore and groove run vertically in the print file."
        beam_description=f"The paired section has **one connecting beam at the negative-Y end only**, {true['beam_depth']:g} mm thick at rail-lip height, with three grid-aligned M6 mounting holes. Lengths 3 and 5 have open opposite ends. This width-4 family variant uses **{true['track_spacing']:g} mm between groove centres** and a **{true['width_mm']:g} mm outer width**; the family name is not a 59 mm outer envelope." if paired else ""
        native_links="[STEP, print](3dpr.step) · [STEP, nominal](true.step) · [Editable native CAD, print](3dpr.solidcraft) · [Editable native CAD, nominal](true.solidcraft)" if details.get("run_solidcraft") is not False else "Native CAD/STEP exports are disabled for this variant: the current backend rejects keyed-foot Boolean operations or intersecting-bore exports. Production SCAD/STL outputs remain enabled and verified."
        if render:
            directory = PROJECT / "build/presentation" / folder.name
            style.sheet(directory, folder / "rail_presentation.png", label, [true["width_mm"], true["total_length_mm"], true["body_height"]])
        text = f'''# {label}

AI-generated images and instructions. Errors possible.

![AI-generated CAD render of the rail](rail_presentation.png)

{arrangement}, {true['length_mm']:g} mm body length, for wheels with Ø6 mm O-ring cord. Each rail is {true['rail_width_mm']:g} mm wide. The running groove is {true['groove_depth']:g} mm deep, with an R{true['groove_radius']:g} root and tangent flared sides opening to {true['groove_mouth']:g} mm.

**End keys:** each rail has a full-width open female notch at the negative-Y start and a projecting male tongue at the positive-Y finish. Tongues are {printed['key_width']:g} mm wide, {printed['key_height']:g} mm high at the root, start {printed['key_bottom']:g} mm above the bottom, and project {printed['key_depth']:g} mm beyond the body. A sloped upper face tapers to the tip ({math.degrees(math.atan2(printed['key_height']-printed['key_tip_height'],printed['key_depth'])):.1f}° at these dimensions), also suitable for the common corner interface. The print pocket adds {printed['key_clearance_actual']:g} mm on each side, above and behind the tongue. Overall keyed length is {printed['total_length_mm']:g} mm; body faces and hole grid positions are unchanged. Print female end down, with the male tongue at the top. [Key interface SVG](end_key.svg).

Each rail has **{len(true['side_hole_rows'])} transverse M6 through-holes**, at Y = {true['side_hole_rows']} mm and Z = {true['hole_centre_height']:g} mm in assembled coordinates. They cross the longitudinal bore; the first and last 15 mm rows are skipped. Side holes use shared OOBB Ø6 nominal / Ø6.5 print clearance. {beam_description}

The longitudinal bore centre is {true['hole_centre_height']:g} mm above the base. Both lower corners are R{true['corner_radius']:g}. Material between the bore crown and groove floor is {true['web']:g} mm.

| Output | Bore | Body height | Orientation |
| --- | --- | --- | --- |
| Nominal / true | Ø{true['hole_diameter_actual']:g} mm | {true['body_height']:g} mm | Rail along Y |
| Printable / 3dpr | Ø{printed['hole_diameter_actual']:g} mm | {printed['body_height']:g} mm | {print_orientation} |

The print model includes the shared OOBB M6 clearance. Its groove is raised with the bore crown to preserve the {printed['web']:g} mm web. This is a plain rod passage, without internal threads.

[Printable STL](3dpr.stl) · [Print SCAD](3dpr.scad) · [Nominal STL](true.stl) · [Nominal SCAD](true.scad) · [Mounting plan](rail_plan.svg) · [Print section](section_3dpr.svg) · [Nominal section](section_true.svg)

{native_links} · [Part metadata](working.yaml)

{print_instruction} Physical rod fit and curved-track behaviour remain to be tried.

Regenerate from the project root with `python action_make_all.py`. Edit dimensions in `working_oomp_populate.py`; the OOBB construction routine is `working_scad.get_rail_length`.
'''
        if kwargs.get("write_legacy_readmes", False):
            (folder / "README.md").write_text(text, encoding="utf-8")
        manifest = {"id": part["id"], "nominal": true, "printable": printed,
                    "style_source": str(Path(style.__file__).with_name("render_catalogue.py")),
                    "source_sha256": hashlib.sha256((folder / "true.stl").read_bytes()).hexdigest()}
        (folder / "rail_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        rel = folder.relative_to(PROJECT).as_posix()
        gauge=f"{true['track_spacing']:g} mm ({details['track_family']})" if paired else "Single rail"
        rows.append(f"| {details['width']} × {details['height']} | {gauge} | {true['length_mm']:g} mm | [Files]({rel}/README.md) | [STL]({rel}/3dpr.stl) |")
    example = entries[-1]["folder"].relative_to(PROJECT).as_posix() if entries else "parts"
    root = f'''# OOBB threaded-rod wheel rail

Straight printable rails for wheels with Ø6 mm O-ring cord, supported on M6 threaded rod. Single rails are one block wide. The 4-wide family joins two rails at 60 mm groove-centre spacing (`oobb`, 74 mm overall) or 64 mm spacing (`filament_reel`, 78 mm overall), matching the corresponding corners.

AI-generated images and instructions. Errors possible. This is an entirely AI-generated coding project; the included outputs provide a starting point for further modifications.

## Summary

![AI-generated CAD render of the 5-unit rail]({example}/rail_presentation.png)

## Details

The body is 14 mm wide. The groove is 6 mm deep, with an R3.5 root and a 12 mm mouth. The bore centre is 7.5 mm above the bottom, with a 3 mm web above the bore and R7 lower corners.

Both widths come in lengths 1, 3 and 5 (14, 44 and 74 mm). Lengths 3 and 5 have respectively one and three transverse M6 holes per rail, intersecting the longitudinal bore after skipping the first/last grid rows. Paired sections have a single lip-level connecting beam at one end only. All straight parts print standing on an end, with the paired sections' joined end on the bed.

Every rail, including both tracks of paired sections and corners, has a common underside key: female at its start, male at its finish. A 3.5 mm projecting rounded-foot tongue makes straight overall lengths 17.5, 47.5, 77.5, 152.5 and 227.5 mm; the nominal body lengths and mounting grids remain unchanged. Print pockets have 0.2 mm clearance per side, above and behind. The tongue's upper face slopes at 29.7° by default for the corner print orientation. Each part includes an `end_key.svg` drawing.

Nominal geometry is 19.5 mm tall with a Ø6 mm bore. Shared OOBB print clearance gives a Ø6.5 mm bore and 19.75 mm body, retaining the full 3 mm web. These are straight rails; they do not establish a minimum cornering radius.

## Parts

| OOBB width × height | Groove spacing / family | Length | Part folder | Printable file |
| --- | --- | --- | --- | --- |
''' + "\n".join(rows) + '''

Each full taxonomy ID has its own folder with individual SCAD, STL, SVG and metadata files. Native CAD/STEP exports are currently disabled: the backend rejects the keyed-foot Boolean operations, and previously failed curved/intersecting-bore exports. Older native files are archived rather than published as current parts. The requested taxonomy prefix is `oopp_part_wheel_rail_threaded_rod`; `rail_length` and `corner_version_1` select their construction routines. The 64 mm straight IDs append `filament_reel_64_mm_track_spacing`, preserving the existing 60 mm IDs.

## Assembly

1. Print the selected `3dpr.stl` upright in its supplied orientation, with the paired sections' joined end on the bed.
2. Pass an M6 threaded rod through the longitudinal plain bore.
3. Try the intended O-ring wheel in the top groove. Rod fit and running behaviour have not been physically tested.

Rebuild everything from this folder with `python action_make_all.py`. The stages are `working_oomp_populate` → `working_oomp` → `working_scad` / `working_svg` → catalogue actions → native CAD from the same SCAD recipe. Edit population defaults, then rebuild; generated part YAML is not the source of truth.
'''
    if kwargs.get("write_legacy_readmes", False):
        (PROJECT / "README.md").write_text(root, encoding="utf-8")
    from working_corner_publish import main as publish_corners
    publish_corners(**kwargs)
    from working_turn_publish import main as publish_turns
    publish_turns(**kwargs)


if __name__ == "__main__":
    main()
