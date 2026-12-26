import copy
import oobb
import yaml
import os
import scad_help


def get_rail_turn_up(thing, **kwargs):
    """Sweep the common groove in the vertical plane and fit two keyed ends."""
    modes = kwargs.get("turn_modes", ["true", "3dpr"])
    from working_turn_up import build
    for mode in modes:
        build(thing, **{**kwargs,"mode":mode})


def get_corner_version_1(thing, **kwargs):
    """Two swept rails, grid supports and tangent M6 rod/nut connections."""
    modes = kwargs.get("corner_modes", ["true", "3dpr"])
    pos = kwargs.get("pos", [0, 0, 0])
    overcut = kwargs.get("overcut", .1)
    hole_diameter = kwargs.get("hole_diameter", 6)
    hole_diameter_print = kwargs.get("hole_diameter_print", None)

    from working_corner_edges import append_plate, append_brace, append_join
    from working_corner import dimensions, profile, solid_profile, register_scad
    register_scad(oobb)
    if hole_diameter_print is None:
        hole_diameter_print = hole_diameter + 2*(oobb.gv("hole_radius_m6", "3dpr")-oobb.gv("hole_radius_m6", "true"))
    for mode in modes:
        options = copy.deepcopy(kwargs)
        options["mode"] = mode
        options["hole_diameter_print"] = hole_diameter_print
        options["nut_radius"] = kwargs.get("nut_radius", oobb.gv("nut_radius_m6", mode))
        options["nut_depth"] = kwargs.get("nut_depth", oobb.gv("nut_depth_m6", mode)+kwargs.get("nut_depth_extra",1))
        d = dimensions(**options)
        local = {"components": [], "components_objects": [], "components_string": []}
        limit = d["radius_outer"] + 30

        # Revolve only the required quadrant in both native CAD and SCAD.
        for radius in (d["radius_inner"], d["radius_outer"]):
            swept = {"components": [], "components_objects": [], "components_string": []}
            points = []
            for transverse, z in solid_profile(**options):
                points.append([radius+transverse, z])
            p3 = copy.deepcopy(kwargs)
            p3["shape"] = "corner_revolve"
            p3["type"] = "positive"
            p3["points"] = points
            p3["pos"] = [0, 0, 0]
            p3["rot"] = [0, 0, 0]
            p3["inclusion"] = mode
            oobb.append_full(swept, **p3)
            local["components"].append({"type": "rotation", "typetype": "positive", "rot": [0,0,0], "pos": [0,0,0], "objects": swept["components"], "inclusion": mode})

        if d["mount_style"] == "base_plate":
            append_plate(local,size=[d['base_mm'],d['base_mm'],d['base_depth']],
                radius=d['tab_corner_radius'],edge_radius=d['edge_radius'],
                pos=[d['base_centre'],d['base_centre'],d['body_height']-d['base_depth']],mode=mode)
        for brace in d['braces']:
            append_brace(local,d,brace,mode=mode,overcut=overcut)
        for tab in d['tabs']:
            append_plate(local,size=[tab['length'],tab['width'],d['base_depth']],
                radius=tab['corner_radius'],edge_radius=d['edge_radius'],
                pos=[*tab['centre'],d['body_height']-d['base_depth']],rot=[0,0,tab['angle']],mode=mode)
        # Drill the COMPLETE standard 10x10 plate before joining the rail solids.
        # A rail can cover a grid hole; no mounting cutter damages the running lips.
        support={"components":local["components"][2:],"components_objects":[],"components_string":[]}
        if d["mount_style"] == "base_plate":
            p3=copy.deepcopy(kwargs)
            p3["type"]="negative"
            p3["shape"]="oobb_holes"
            p3["width"]=d["base_units"]
            p3["height"]=d["base_units"]
            p3["holes"]="all"
            p3["both_holes"]=False
            p3["radius_name"]="m6"
            p3["depth"]=d["base_depth"]+2*overcut
            p3["pos"]=[d["base_centre"],d["base_centre"],d["body_height"]-d["base_depth"]-overcut]
            p3["rot"]=[0,0,0]
            p3["inclusion"]=mode
            oobb.append_full(support,**p3)
        for x,y in d["mounting_holes"]:
            if [x,y] in d["plate_holes"]:
                continue
            p3=copy.deepcopy(kwargs)
            p3["type"]="negative"
            p3["shape"]="cylinder"
            p3["r"]=d["hole_diameter_actual"]/2
            p3["h"]=d["base_depth"]+2*overcut
            p3["pos"]=[x,y,d["body_height"]-d["base_depth"]-overcut]
            p3["rot"]=[0,0,0]
            p3["inclusion"]=mode
            oobb.append_full(support,**p3)
        for x,y in d["m3_holes"]:
            p3=copy.deepcopy(kwargs)
            p3["type"]="negative"
            p3["shape"]="cylinder"
            p3["r"]=oobb.gv("hole_radius_m3",mode)
            p3["h"]=d["base_depth"]+2*overcut
            p3["pos"]=[x,y,d["body_height"]-d["base_depth"]-overcut]
            p3["rot"]=[0,0,0]
            p3["inclusion"]=mode
            oobb.append_full(support,**p3)
        rails=local["components"][:2]
        local["components"]=[{"type":"rotation","typetype":"positive","rot":[0,0,0],"pos":[0,0,0],"objects":support["components"],"inclusion":mode}]+rails
        for join in d["joins"]:
            connector = {"components": [], "components_objects": [], "components_string": []}
            append_join(connector,d,join,mode=mode,overcut=overcut)
            # Preserve the selected mounting holes where the longer block passes below them.
            import math
            angle=math.radians(join['rotation_z'])
            ddict_drills=[]
            ddict_drills.append({'points':d['mounting_holes'],'radius':oobb.gv('hole_radius_m6',mode)})
            ddict_drills.append({'points':d['m3_holes'],'radius':oobb.gv('hole_radius_m3',mode)})
            for drill in ddict_drills:
                for hx,hy in drill['points']:
                    dx,dy=hx-join['position'][0],hy-join['position'][1]
                    a=dx*math.cos(angle)+dy*math.sin(angle)
                    b=-dx*math.sin(angle)+dy*math.cos(angle)
                    radius=drill['radius']
                    if abs(a)>d['join_width']/2+radius or not -radius<b<join['total_length']+radius:
                        continue
                    if abs(b-join['total_length'])<radius+d['rear_face_clearance']:
                        raise ValueError('A mounting hole interrupts the rear nut bearing face')
                    p3=copy.deepcopy(kwargs)
                    p3['type']='negative'
                    p3['shape']='cylinder'
                    p3['r']=radius
                    p3['h']=d['join_height']+2*overcut
                    p3['pos']=[a,b,-overcut]
                    p3['rot']=[0,0,0]
                    p3['inclusion']=mode
                    oobb.append_full(connector,**p3)
            # Each boss is unioned with the rail before its holes are removed.
            local["components"].append({"type": "rotation", "typetype": "positive", "rot": [0,0,join["rotation_z"]], "pos": join["position"], "objects": connector["components"], "inclusion": mode})
            cutters = {"components": [], "components_objects": [], "components_string": []}
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = "cylinder"
            p3["r"] = d["hole_diameter_actual"]/2
            p3["h"] = join["socket_depth"]+overcut
            p3["pos"] = [0,-overcut,d["hole_centre_height"]]
            p3["rot"] = [-90,0,0]
            p3["inclusion"] = mode
            oobb.append_full(cutters, **p3)
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = "oobb_nut"
            p3["radius_name"] = "m6"
            p3["depth"] = d["nut_depth"]
            p3["pos"] = [0,d["nut_front"],d["hole_centre_height"]]
            p3["rot"] = [-90,0,0]
            p3["mode"] = mode
            p3["hole"] = False
            p3["overhang"] = kwargs.get("nut_overhang",True)
            p3["inclusion"] = mode
            oobb.append_full(cutters, **p3)
            # Side loading from the clear gap between the two tracks.
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = "cube"
            p3["size"] = [d["nut_loading_length"], d["nut_depth"], d["nut_af"]+d["nut_loading_clearance"]]
            start_x = 0 if join["loading_sign"] == 1 else -d["nut_loading_length"]
            p3["pos"] = [start_x,d["nut_front"],d["hole_centre_height"]-(d["nut_af"]+d["nut_loading_clearance"])/2]
            p3["rot"] = [0,0,0]
            p3["inclusion"] = mode
            oobb.append_full(cutters, **p3)
            # A negative group subtracts this union from ALL rail/support solids.
            local["components"].append({"type": "rotation", "typetype": "negative", "rot": [0,0,join["rotation_z"]], "pos": join["position"], "objects": cutters["components"], "inclusion": mode})

        # Open the lip-level supports with the same swept groove used by the rail.
        voids = {"components": [], "components_objects": [], "components_string": []}
        arc_segments = kwargs.get("profile_arc_segments", 32)
        for radius in (d["radius_inner"], d["radius_outer"]):
            section = profile(**options)[2:arc_segments+5]
            points = []
            for transverse, z in section:
                points.append([radius+transverse,z])
            points.append([radius+d["groove_mouth"]/2,d["body_height"]+overcut])
            points.append([radius-d["groove_mouth"]/2,d["body_height"]+overcut])
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = "corner_revolve"
            p3["points"] = points
            p3["pos"] = [0,0,0]
            p3["rot"] = [0,0,0]
            p3["inclusion"] = mode
            oobb.append_full(voids, **p3)
        local["components"].append({"type":"rotation", "typetype":"negative", "rot":[0,0,0], "pos":[0,0,0], "objects":voids["components"], "inclusion":mode})

        # Crosswise ribs close first; two nested recesses then close at
        # successive layers with their short bridge axes turned 90 degrees.
        if d['groove_relief_enabled']:
            import math
            from working_corner import groove_relief_cells
            for radius in (d['radius_inner'],d['radius_outer']):
                for cell in groove_relief_cells(d,radius):
                    relief={"components":[],"components_objects":[],"components_string":[]}
                    steps=[]
                    steps.append((d['groove_relief_width'],d['groove_relief_pitch']-d['groove_relief_land'],d['groove_relief_step_height']))
                    steps.append((d['groove_relief_cross_width'],d['groove_relief_cross_length'],d['groove_relief_depth']))
                    for index,(across,along,depth) in enumerate(steps,1):
                        p3=copy.deepcopy(kwargs)
                        p3['shape']='cube'
                        p3['type']='positive'
                        p3['size']=[across,along,d['body_height']-d['groove_floor']+depth+overcut]
                        p3['pos']=[-across/2,-along/2,d['groove_floor']-depth]
                        p3['rot']=[0,0,0]
                        p3['inclusion']=mode
                        p3['comment']=f'cross_path_bridge_step_{index}'
                        oobb.append_full(relief,**p3)
                    local['components'].append({'type':'rotation','typetype':'negative',
                        'rot':[0,0,math.degrees(cell['angle'])],'pos':cell['position'],
                        'objects':relief['components'],'inclusion':mode})

        # Notch any plate projecting ahead of a join, leaving the straight rail clear.
        for join in d["joins"]:
            if d["mount_style"] != "base_plate" or join["name"].startswith("outer"):
                continue
            approach = {"components": [], "components_objects": [], "components_string": []}
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = "cube"
            relief_floor=d["key_bottom"]+d["key_height"] if d["end_keys"] else -1
            p3["size"] = [16,10,d["body_height"]+2-relief_floor]
            p3["pos"] = [-8,-10,relief_floor]
            p3["rot"] = [0,0,0]
            p3["inclusion"] = mode
            oobb.append_full(approach, **p3)
            local["components"].append({"type":"rotation", "typetype":"negative", "rot":[0,0,join["rotation_z"]], "pos":join["position"], "objects":approach["components"], "inclusion":mode})

        from working_end_key import append_key
        for join in d["joins"]:
            append_key(local,oobb,dimensions=d,female=join["name"].endswith("start"),
                       pos=join["position"],rotation_z=join["rotation_z"],overcut=overcut)

        placement = {}
        placement["type"] = "rotation"
        placement["typetype"] = "positive"
        placement["rot"] = [180,0,0] if mode == "3dpr" else [0,0,0]
        placement["pos"] = [pos[0],pos[1],pos[2]+(d["body_height"] if mode == "3dpr" else 0)]
        placement["objects"] = local["components"]
        placement["inclusion"] = mode
        thing["components"].append(placement)


def get_rail_end(thing, **kwargs):
    """One-unit solid-topped stop with the same foot, bore and keys as the rail."""
    groove_enabled = kwargs.get("groove_enabled", False)
    options = copy.deepcopy(kwargs)
    options["groove_enabled"] = groove_enabled
    get_rail_length(thing, **options)


def get_rail_length(thing, **kwargs):
    """Single rails or a 60/64 mm pair joined only at the end on the bed."""
    modes = kwargs.get("rail_modes", ["true","3dpr"])
    pos = kwargs.get("pos", [0,0,0])
    overcut = kwargs.get("overcut", .1)
    hole_diameter = kwargs.get("hole_diameter",6)
    hole_diameter_print = kwargs.get("hole_diameter_print",None)
    if hole_diameter_print is None:
        hole_diameter_print=hole_diameter+2*(oobb.gv("hole_radius_m6","3dpr")-oobb.gv("hole_radius_m6","true"))
    from working_rail import dimensions
    for mode in modes:
        d=dimensions(**{**kwargs,"mode":mode,"hole_diameter_print":hole_diameter_print})
        local={"components":[],"components_objects":[],"components_string":[]}
        for centre in d["rail_centres"]:
            options=copy.deepcopy(kwargs)
            options["width"]=1
            options["rail_modes"]=[mode]
            options["prepare_print"]=False
            options["hole_diameter_print"]=hole_diameter_print
            options["pos"]=[centre,0,0]
            get_rail_single(local,**options)
        for row in d["beam_rows"]:
            p3=copy.deepcopy(kwargs)
            p3["type"]="positive"
            p3["shape"]="cube"
            span=d["track_spacing"]-d["rail_width_mm"]+2*d["beam_bond"]
            p3["size"]=[span,d["beam_width"],d["beam_depth"]]
            p3["pos"]=[-span/2,row-d["beam_width"]/2,d["body_height"]-d["beam_depth"]]
            p3["rot"]=[0,0,0]
            p3["inclusion"]=mode
            oobb.append_full(local,**p3)
        for x,y in d["beam_holes"]:
            p3=copy.deepcopy(kwargs)
            p3["type"]="negative"
            p3["shape"]="cylinder"
            p3["r"]=oobb.gv("hole_radius_m6",mode)
            p3["h"]=d["beam_depth"]+2*overcut
            p3["pos"]=[x,y,d["body_height"]-d["beam_depth"]-overcut]
            p3["rot"]=[0,0,0]
            p3["inclusion"]=mode
            oobb.append_full(local,**p3)
        rotation=[90,0,0]
        lift=d["length_mm"]/2
        thing["components"].append({"type":"rotation","typetype":"positive",
            "objects":local["components"],"rot":rotation if mode=="3dpr" else [0,0,0],
            "pos":[pos[0],pos[1],pos[2]+(lift if mode=="3dpr" else 0)],"inclusion":mode})


def get_rail_single(thing, **kwargs):
    """Assembled rail runs along Y; print mode stands one end on the bed."""
    pos = kwargs.get("pos", [0, 0, 0])
    modes = kwargs.get("rail_modes", ["true", "3dpr"])
    overcut = kwargs.get("overcut", 0.1)
    hole_diameter = kwargs.get("hole_diameter", 6)
    hole_diameter_print = kwargs.get("hole_diameter_print", None)
    prepare_print = kwargs.get("prepare_print", True)

    if hole_diameter_print is None:
        # Resolve through this recipe's API, which is adapted for native CAD.
        hole_diameter_print = hole_diameter + 2 * (
            oobb.gv("hole_radius_m6", "3dpr") - oobb.gv("hole_radius_m6", "true")
        )

    from working_rail import dimensions

    for mode in modes:
        options = copy.deepcopy(kwargs)
        options["mode"] = mode
        options["hole_diameter_print"] = hole_diameter_print
        d = dimensions(**options)
        length = d["length_mm"]
        half_width = d["width_mm"] / 2
        radius = d["corner_radius"]
        local = {"components": [], "components_objects": [], "components_string": []}

        # Upper rectangle and full circular base overlap into one exact solid.
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "positive"
        p3["shape"] = "cube"
        p3["size"] = [d["width_mm"], length, d["body_height"] - radius]
        p3["pos"] = [-half_width, -length / 2, radius]
        p3["rot"] = [0, 0, 0]
        p3["inclusion"] = mode
        oobb.append_full(local, **p3)

        p3 = copy.deepcopy(kwargs)
        p3["type"] = "positive"
        p3["shape"] = "cylinder"
        p3["r"] = radius
        p3["h"] = length
        p3["pos"] = [0, length / 2, radius]
        p3["rot"] = [90, 0, 0]
        p3["inclusion"] = mode
        oobb.append_full(local, **p3)

        if d["groove_enabled"]:
            # Root cylinder and tangent trapezoid form the open running groove.
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "negative"
            p3["shape"] = "cylinder"
            p3["r"] = d["groove_radius"]
            p3["h"] = length + 2 * overcut
            p3["pos"] = [0, length / 2 + overcut, d["groove_centre"]]
            p3["rot"] = [90, 0, 0]
            p3["inclusion"] = mode
            oobb.append_full(local, **p3)

            top_z = d["body_height"] + overcut
            top_x = d["groove_mouth"] / 2 + overcut * (
                d["groove_mouth"] / 2 - d["tangent_x"]
            ) / (d["body_height"] - d["tangent_z"])
            points = []
            points.append([-d["tangent_x"], d["tangent_z"]])
            points.append([d["tangent_x"], d["tangent_z"]])
            points.append([top_x, top_z])
            points.append([-top_x, top_z])
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "negative"
            p3["shape"] = "polygon"
            p3["points"] = points
            p3["height"] = length + 2 * overcut  # Polygon uses height, not the taxonomy height.
            p3["pos"] = [0, length / 2 + overcut, 0]
            p3["rot"] = [90, 0, 0]
            p3["inclusion"] = mode
            oobb.append_full(local, **p3)

        for hole_z in d["longitudinal_hole_heights"]:
            # Plain through bore for M6 threaded rod; allowances come from OOBB.
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "negative"
            p3["shape"] = "cylinder"
            p3["r"] = d["hole_diameter_actual"] / 2
            p3["h"] = length + 2 * overcut
            p3["pos"] = [0, length / 2 + overcut, hole_z]
            p3["rot"] = [90, 0, 0]
            p3["inclusion"] = mode
            oobb.append_full(local, **p3)

        # Explicit row coordinates distinguish the lower and upper hole levels.
        for cross_hole in d["cross_holes"]:
            p3=copy.deepcopy(kwargs)
            p3["type"]="negative"
            p3["shape"]="cylinder"
            p3["r"]=oobb.gv("hole_radius_m6",mode)
            p3["h"]=d["rail_width_mm"]+2*overcut
            p3["pos"]=[-half_width-overcut,cross_hole["y"],cross_hole["z"]]
            p3["rot"]=[0,90,0]
            p3["inclusion"]=mode
            oobb.append_full(local,**p3)

        # Finish the cylinder/upper-body union before joining the low tongue.
        # The tongue intersects the rounded foot, rather than the upper cube.
        local["components"]=[{"type":"rotation","typetype":"positive",
            "objects":local["components"],"rot":[0,0,0],"pos":[0,0,0],"inclusion":mode}]
        from working_end_key import append_key
        append_key(local,oobb,dimensions=d,female=True,pos=[0,-length/2,0],overcut=overcut)
        append_key(local,oobb,dimensions=d,female=False,pos=[0,length/2,0],rotation_z=180,overcut=overcut)

        assembly = {}
        assembly["type"] = "rotation"
        assembly["typetype"] = "positive"
        assembly["objects"] = local["components"]
        assembly["rot"] = [90, 0, 0] if mode == "3dpr" and prepare_print else [0, 0, 0]
        assembly["pos"] = [pos[0], pos[1], pos[2] + (length / 2 if mode == "3dpr" and prepare_print else 0)]
        assembly["inclusion"] = mode
        thing["components"].append(assembly)

def main(**kwargs):
    make_scad(**kwargs)

def make_scad(**kwargs):
    typ = scad_help.get_typ(**kwargs)
    oomp_mode = "project"
    #oomp_mode = "oobb"
    filt = ""
    build_variables = scad_help.get_build_variables(typ, filter=filt)
    if True:
        kwargs.setdefault("filter", build_variables["filter"])
        kwargs.setdefault("save_type", build_variables["save_type"])
        kwargs.setdefault("navigation", build_variables["navigation"])
        kwargs.setdefault("overwrite", build_variables["overwrite"])
        kwargs.setdefault("modes", ["true", "3dpr"])
        kwargs["oomp_mode"] = oomp_mode
        kwargs["oomp_run"] = build_variables["oomp_run"]
    export_stl = kwargs["save_type"] == "all"
    if export_stl:
        kwargs["save_type"] = "none"
    parts = get_parts(kwargs, oomp_mode)
    
    kwargs["parts"] = parts

    scad_help.make_parts(**kwargs)
    if export_stl:
        from working_mesh import export
        export(**kwargs)

    # Full-depth taxonomy navigation is published after print projects and docs.
    # The inherited nine-field copier truncates the corner mounting variants.

def get_parts(kwargs, oomp_mode):
    import working_cad
    parts = []    

    #load parts from parts/folder/working.yaml
    parts_directory = os.path.join(os.path.dirname(__file__), "parts")
    if not os.path.isdir(parts_directory):
        return parts

    for folder in os.listdir(parts_directory):
        folder_path = os.path.join(parts_directory, folder)
        if not os.path.isdir(folder_path):
            continue

        working_yaml_path = os.path.join(folder_path, "working.yaml")
        if not os.path.isfile(working_yaml_path):
            continue

        with open(working_yaml_path, "r", encoding="utf-8") as infile:
            loaded_part = yaml.safe_load(infile)

        if not isinstance(loaded_part, dict):
            continue

        oobb_details = loaded_part.get("oobb_details")
        if not isinstance(oobb_details, dict):
            continue

        if not working_cad.enabled(oobb_details, "scad"):
            continue
        part = loaded_part

        part_kwargs = copy.deepcopy(kwargs)
        part_kwargs.update(copy.deepcopy(loaded_part.get("kwargs", {})))
        part_kwargs.update(copy.deepcopy(oobb_details))
        for key in ("modes", "save_type", "overwrite", "filter", "navigation", "oomp_run"):
            if key in kwargs:
                part_kwargs[key] = copy.deepcopy(kwargs[key])
        part["kwargs"] = working_cad.geometry_parameters(part_kwargs)
        part["oobb_name"] = part.get("oobb_name", oobb_details.get("oobb_name", oobb_details.get("oobb_type", "default")))

        if oomp_mode == "oobb":
            part["kwargs"]["oomp_size"] = part["oobb_name"]

        parts.append(part)


    return parts

def get_base(thing, **kwargs):

    prepare_print = kwargs.get("prepare_print", False)
    width = kwargs.get("width", 1)
    height = kwargs.get("height", 1)
    depth = kwargs.get("depth", 3)                    
    rot = kwargs.get("rot", [0, 0, 0])
    pos = kwargs.get("pos", [0, 0, 0])
    extra = kwargs.get("extra", "")
    


    #add plate
    if True:
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "positive"
        p3["shape"] = f"oobb_plate"    
        p3["depth"] = depth
        #p3["holes"] = True         uncomment to include default holes
        #p3["m"] = "#"
        pos1 = copy.deepcopy(pos)         
        p3["pos"] = pos1
        oobb.append_full(thing,**p3)
    
    #add holes seperate
    if True:
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "p"
        p3["shape"] = f"oobb_holes"
        p3["both_holes"] = True  
        p3["depth"] = depth
        p3["holes"] = "perimeter"
        #p3["m"] = "#"
        pos1 = copy.deepcopy(pos)         
        p3["pos"] = pos1
        oobb.append_full(thing,**p3)

    #add a test screw_countersunk
    if True:
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "p"
        p3["shape"] = f"screw_countersunk"
        p3["depth"] = depth
        p3["radius_name"] = "m3"
        pos1 = copy.deepcopy(pos)         
        pos1[2] += depth
        p3["pos"] = pos1
        p3["m"] = "#"
        oobb.append_full(thing,**p3)

    if prepare_print:
        scad_help.prepare_base_for_print(thing, pos, **kwargs)

def get_hole_cover(thing, **kwargs):

    prepare_print = kwargs.get("prepare_print", False)
    width = kwargs.get("width", 1)
    height = kwargs.get("height", 1)
    depth = kwargs.get("depth", 3)                    
    rot = kwargs.get("rot", [0, 0, 0])
    pos = kwargs.get("pos", [0, 0, 0])
    extra = kwargs.get("extra", "")
    
    diameter = kwargs.get("diameter", 10)
    clearance = kwargs.get("clearance", 0.5)
    thickness_wall = 2
    depth_taper = 3
    depth_top = 2
    diameter_top_extra = 10
    radius_gap=6
    diameter_top_taper = 5

    #add cylinder
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "positive"
    p3["shape"] = f"oobb_cylinder"    
    dep = depth - depth_taper 
    p3["depth"] = dep
    p3["radius"] = (diameter-clearance)/2
    #p3["m"] = "#"
    pos1 = copy.deepcopy(pos)         
    pos1[2] += depth_taper + dep/2
    p3["pos"] = pos1
    oobb.append_full(thing,**p3)
    
    #add cylinder taper using radius_1 and radius_2
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "positive"
    p3["shape"] = f"oobb_cylinder"
    p3["depth"] = depth_taper
    p3["radius_2"] = (diameter-clearance)/2
    p3["radius_1"] = (diameter+clearance-thickness_wall)/2    
    #p3["m"] = "#"
    pos1 = copy.deepcopy(pos)
    pos1[2] += depth_taper/2
    p3["pos"] = pos1
    oobb.append_full(thing,**p3)

    #add top cylinder
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "positive"
    p3["shape"] = f"oobb_cylinder"
    p3["depth"] = depth_top
    dia = diameter+diameter_top_extra
    p3["radius_2"] = (dia-diameter_top_taper)/2
    p3["radius_1"] = (dia)/2
    #p3["m"] = "#"
    pos1 = copy.deepcopy(pos)
    pos1[2] += depth-depth_top/2
    p3["pos"] = pos1
    oobb.append_full(thing,**p3)

    

    #add hole
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "negative"
    p3["shape"] = f"oobb_cylinder"
    p3["depth"] = depth - depth_top/2
    p3["radius"] = (diameter+clearance-thickness_wall)/2    

    pos1 = copy.deepcopy(pos)
    pos1[2] += depth/2 - depth_top/2
    p3["pos"] = pos1
    #p3["m"] = "#"
    oobb.append_full(thing,**p3)

    
    #diameter_top 30
    #add hole_top
    diameter_top_hole = 30
    p3 = copy.deepcopy(kwargs)
    p3["type"] = "negative"
    p3["shape"] = f"oobb_cylinder"
    p3["depth"] = depth_top
    p3["radius"] = (diameter_top_hole)/2
    pos1 = copy.deepcopy(pos)
    pos1[2] += depth - depth_top/2

    p3["pos"] = pos1
    p3["m"] = "#"
    oobb.append_full(thing,**p3)

    pos1 = copy.deepcopy(pos)
    pos1[1] += 100



    if prepare_print:
        scad_help.prepare_base_for_print(thing, pos, **kwargs)

    
def get_plate(thing, **kwargs):

    prepare_print = kwargs.get("prepare_print", False)
    width = kwargs.get("width", 1)
    height = kwargs.get("height", 1)
    depth = kwargs.get("depth", 3)
    rot = kwargs.get("rot", [0, 0, 0])
    pos = kwargs.get("pos", [0, 0, 0])
    extra = kwargs.get("extra", "")



    #add plate
    if True:
        if width == 1 and height == 1:
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = f"oobb_plate"
            p3["depth"] = depth
            #p3["holes"] = True         uncomment to include default holes
            #p3["m"] = "#"
            pos1 = copy.deepcopy(pos)
            p3["pos"] = pos1
            oobb.append_full(thing,**p3)
        else:
            p3 = copy.deepcopy(kwargs)
            p3["type"] = "positive"
            p3["shape"] = f"oobb_rounded_rectangle_rounded"
            wid = (width *15)-1
            hei = (height *15)-1
            dep = depth
            size = [wid, hei, dep]
            p3["radius_rounded"] = 1.5
            p3["size"] = size
            #p3["holes"] = True         uncomment to include default holes
            #p3["m"] = "#"
            pos1 = copy.deepcopy(pos)
            p3["pos"] = pos1
            oobb.append_full(thing,**p3)

    #add holes seperate
    if True:
        p3 = copy.deepcopy(kwargs)
        p3["type"] = "p"
        p3["shape"] = f"oobb_holes"
        p3["both_holes"] = True
        p3["depth"] = depth
        p3["holes"] = "all"
        #p3["m"] = "#"
        pos1 = copy.deepcopy(pos)
        p3["pos"] = pos1
        oobb.append_full(thing,**p3)

    if prepare_print:
        scad_help.prepare_base_for_print(thing, pos, **kwargs)


if __name__ == '__main__':
    main()
