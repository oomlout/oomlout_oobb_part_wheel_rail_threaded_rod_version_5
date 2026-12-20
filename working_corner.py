"""R90 quarter-turn: common geometry, support grid and four tangent rod joins."""
import math

from working_rail import dimensions as rail_dimensions
from working_rail import outline as rail_outline


def dimensions(**kwargs):
    radius_inner = kwargs.get("corner_radius_inner", 90)
    angle = kwargs.get("corner_angle", 90)
    track_spacing = kwargs.get("track_spacing", 60)
    mount_style = kwargs.get("mount_style", "base_plate")
    base_units = kwargs.get("base_units", 10)
    base_depth = kwargs.get("base_depth", 3)
    join_width = kwargs.get("join_width", 18)
    join_length = kwargs.get("join_length", 75)
    join_length_inner = kwargs.get("join_length_inner", 60)
    edge_radius = kwargs.get("edge_radius", 1.5)
    join_height = kwargs.get("join_height", None)
    rear_bearing_depth = kwargs.get("rear_bearing_depth", 5)
    rear_face_clearance = kwargs.get("rear_face_clearance", 1)
    socket_depth = kwargs.get("socket_depth", 90)
    socket_depth_inner = kwargs.get("socket_depth_inner", 75)
    nut_front = kwargs.get("nut_front", 15)
    nut_rear_wall = kwargs.get("nut_rear_wall", 3)
    nut_radius = kwargs.get("nut_radius", 5.77)
    nut_depth = kwargs.get("nut_depth", 5)
    nut_loading_length = kwargs.get("nut_loading_length", 24)
    nut_min_roof = kwargs.get("nut_min_roof", .9)
    nut_loading_clearance = kwargs.get("nut_loading_clearance", .1)
    bridge_width = kwargs.get("bridge_width", 14)
    bridge_offset = kwargs.get("bridge_offset", 15)
    middle_brace_angles = kwargs.get("middle_brace_angles", [30,60])
    outside_tabs = kwargs.get("outside_tabs", True)
    inside_tabs = kwargs.get("inside_tabs", True)
    tab_reach = kwargs.get("tab_reach", 15)
    tab_width = kwargs.get("tab_width", 29)
    tab_corner_radius = kwargs.get("tab_corner_radius", 7)
    tab_end_overlap = kwargs.get("tab_end_overlap", 2.5)
    m3_edge_wall = kwargs.get("m3_edge_wall", 3)
    m3_hole_ligament = kwargs.get("m3_hole_ligament", 2)
    brace_bond = kwargs.get("brace_bond", .25)
    key_min_nut_wall = kwargs.get("key_min_nut_wall", .8)
    mode = kwargs.get("mode", "true")
    corner_groove_relief = kwargs.get("corner_groove_relief", True)
    groove_relief_depth = kwargs.get("groove_relief_depth", .4)
    groove_relief_pitch = kwargs.get("groove_relief_pitch", 3.0)
    groove_relief_land = kwargs.get("groove_relief_land", 1.2)
    groove_relief_width = kwargs.get("groove_relief_width", 4.8)
    groove_relief_end_margin = kwargs.get("groove_relief_end_margin", 30)
    groove_relief_step_height = kwargs.get("groove_relief_step_height", .2)
    groove_relief_cross_width = kwargs.get("groove_relief_cross_width", .8)
    groove_relief_cross_length = kwargs.get("groove_relief_cross_length", 1.4)

    if angle != 90 or radius_inner != 90:
        raise ValueError("corner_version_1 is the agreed R90, 90 degree prototype")
    if mount_style not in ("base_plate", "mounting_tabs"):
        raise ValueError("mount_style must be base_plate or mounting_tabs")
    if track_spacing not in (60, 64):
        raise ValueError("Use the declared 60 mm or 64 mm groove spacing")
    for value in (base_units, base_depth, join_width, join_length, join_length_inner, edge_radius, rear_bearing_depth, rear_face_clearance,
                  socket_depth, socket_depth_inner, nut_front, nut_rear_wall, nut_radius, nut_depth, nut_loading_length,
                  nut_min_roof, bridge_width, bridge_offset,tab_reach,tab_width,tab_corner_radius):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Corner dimensions must be positive finite numbers")
    if not 0 < brace_bond < 1 or tab_corner_radius*2 > tab_width:
        raise ValueError("Bond must fit inside the rail lip; tab corners must fit the rectangle")
    options = dict(kwargs)
    options["width"] = 1
    options["height"] = 1
    rail = rail_dimensions(**options)
    join_height=rail['body_height'] if join_height is None else join_height
    bearing_distance=join_length+rear_bearing_depth
    if not math.isfinite(join_height) or not 0<join_height<=rail['body_height']:
        raise ValueError('Join height must fit at or below the rail lips')
    if 2*edge_radius>min(base_depth,join_height) or edge_radius>=join_width/2-nut_radius:
        raise ValueError('Edge rounding must fit plate depth and leave a flat M6 nut bearing area')
    if tab_end_overlap<edge_radius+brace_bond:
        raise ValueError('Rounded plates must retain their bond into the rail lips')
    ddict_bearing_faces=[]
    for radius,length,passage in ((radius_inner,join_length_inner,socket_depth_inner),
                                  (radius_inner+track_spacing,join_length,socket_depth)):
        distance=length+rear_bearing_depth
        if passage<=distance:
            raise ValueError('Rod passage must extend through the rear bearing face')
        if distance+rear_face_clearance>radius-join_width/2:
            raise ValueError('Perpendicular join blocks obstruct the rear bearing faces')
        curve_edge=math.sqrt(max(0,(radius+rail['rail_width_mm']/2)**2-distance**2))
        clearance=radius-join_width/2-curve_edge
        if clearance<rear_face_clearance:
            raise ValueError('Extend the join beyond the bend to expose the complete flat rear face')
        ddict_bearing_faces.append({'radius':radius,'length':length,'total_length':distance,
                                   'socket_depth':passage,'curve_clearance':clearance})
    relief_enabled=bool(corner_groove_relief and mode=='3dpr')
    if relief_enabled:
        values=(groove_relief_depth,groove_relief_pitch,groove_relief_land,groove_relief_width,groove_relief_end_margin)
        if any(not math.isfinite(v) or v<=0 for v in values):
            raise ValueError('Groove relief dimensions must be positive finite numbers')
        if not groove_relief_land<groove_relief_pitch or groove_relief_width>=2*rail['tangent_x']:
            raise ValueError('Relief needs running lands and must stay inside the rounded root')
        if groove_relief_depth>rail['web']-2:
            raise ValueError('Groove relief must retain at least 2 mm of rod web')
        if groove_relief_end_margin<nut_front+nut_depth+nut_rear_wall or 2*groove_relief_end_margin>=radius_inner*math.pi/2:
            raise ValueError('Relief must clear the join bosses and leave an active middle arc')
        if not 0<groove_relief_step_height<groove_relief_depth:
            raise ValueError('Cross-path relief needs two distinct bridge heights')
        if not 0<groove_relief_cross_width<groove_relief_cross_length<groove_relief_pitch-groove_relief_land<groove_relief_width:
            raise ValueError('Nested bridge openings must turn their short-span direction')
    if rail["end_keys"] and nut_front-rail["key_socket_depth"]<key_min_nut_wall-1e-6:
        raise ValueError("Key socket reaches the corner nut pocket; shorten key_depth")
    nut_af = nut_radius * math.sqrt(3)
    nut_roof = rail["groove_floor"] - rail["hole_centre_height"] - (nut_af+nut_loading_clearance) / 2
    if nut_roof < nut_min_roof - 1e-6:
        raise ValueError("Nut pocket leaves insufficient roof beneath the groove")
    if nut_front + nut_depth + 10 >= socket_depth:
        raise ValueError("Nut pocket and rod socket must fit behind the join face")
    if nut_front+nut_depth+nut_rear_wall>min(join_length,join_length_inner):
        raise ValueError("Join boss must extend past the nut pocket and its rear wall")
    if join_width <= 2 * nut_radius:
        raise ValueError("Connector boss must surround the nut")
    outer = radius_inner + track_spacing
    grid_centre = (base_units-1)*15/2
    # Global OOBB mounting lattice is x/y = 0,15,...,135.
    mount_midpoint = round((radius_inner + track_spacing/2)/15)*15
    mounting_holes = []
    mounting_holes.append([mount_midpoint, bridge_offset])
    mounting_holes.append([bridge_offset, mount_midpoint])
    mounting_holes.append([105,60])
    mounting_holes.append([60,105])
    from shapely.geometry import Polygon, box
    # End faces terminate inside the opposing rail walls. The 0.25 mm bond is
    # hidden within the 1 mm lip; no trestle crosses a groove or protrudes outside.
    gap_inner = radius_inner+7-brace_bond
    gap_outer = outer-7+brace_bond
    gap_points = []
    for index in range(65):
        angle=math.pi/2*index/64
        gap_points.append([gap_outer*math.cos(angle),gap_outer*math.sin(angle)])
    for index in range(64,-1,-1):
        angle=math.pi/2*index/64
        gap_points.append([gap_inner*math.cos(angle),gap_inner*math.sin(angle)])
    gap = Polygon(gap_points)
    ddict_braces = []
    for swapped in (False,True):
        raw=box(radius_inner-9,bridge_offset-bridge_width/2,outer+9,bridge_offset+bridge_width/2)
        if swapped:
            raw=box(bridge_offset-bridge_width/2,radius_inner-9,bridge_offset+bridge_width/2,outer+9)
        clipped=raw.intersection(gap)
        ddict_braces.append({"angle":90 if swapped else 0,"points":[list(point) for point in list(clipped.exterior.coords)[:-1]],"kind":"end"})
    for degrees in middle_brace_angles:
        angle = math.radians(degrees)
        points = []
        for radius,tangent in ((radius_inner-join_width/2,-bridge_width/2),
                               (outer+join_width/2,-bridge_width/2),
                               (outer+join_width/2,bridge_width/2),
                               (radius_inner-join_width/2,bridge_width/2)):
            points.append([radius*math.cos(angle)-tangent*math.sin(angle),radius*math.sin(angle)+tangent*math.cos(angle)])
        clipped=Polygon(points).intersection(gap)
        ddict_braces.append({"angle":degrees,"points":[list(point) for point in list(clipped.exterior.coords)[:-1]],"kind":"middle"})
    ddict_joins = []
    ddict_joins.append({"name": "inner_start", "position": [radius_inner, 0, 0], "rotation_z": 0, "loading_sign": -1})
    ddict_joins.append({"name": "outer_start", "position": [outer, 0, 0], "rotation_z": 0, "loading_sign": 1})
    ddict_joins.append({"name": "inner_finish", "position": [0, radius_inner, 0], "rotation_z": -90, "loading_sign": 1})
    ddict_joins.append({"name": "outer_finish", "position": [0, outer, 0], "rotation_z": -90, "loading_sign": -1})
    for join in ddict_joins:
        face=ddict_bearing_faces[0 if join['name'].startswith('inner') else 1]
        join.update(length=face['length'],total_length=face['total_length'],socket_depth=face['socket_depth'])
    plate_holes=[]
    if mount_style == "base_plate":
        for x in range(base_units):
            for y in range(base_units):
                plate_holes.append([15*x,15*y])
    # Select M6 points first, then put collinear runs on single OOBB plates.
    outside_holes = []
    inside_holes = []
    if outside_tabs or inside_tabs:
        extent = math.ceil((outer+7+tab_reach)/15)*15
        for x in range(15,extent+1,15):
            for y in range(15,extent+1,15):
                radial=math.hypot(x,y)
                if outside_tabs and 4.25 <= radial-(outer+7) <= tab_reach:
                    side="outside"
                    outside_holes.append([x,y])
                elif inside_tabs and 4.25 <= radius_inner-7-radial <= tab_reach:
                    side="inside"
                    inside_holes.append([x,y])
                else:
                    continue
                if [x,y] not in mounting_holes:
                    mounting_holes.append([x,y])
    ddict_tabs, m3_holes = mounting_plates(outside_holes=outside_holes,
        inside_holes=inside_holes, radius_inner=radius_inner, radius_outer=outer,
        tab_width=tab_width, tab_corner_radius=tab_corner_radius,
        tab_end_overlap=tab_end_overlap, m3_edge_wall=m3_edge_wall,
        m3_hole_ligament=m3_hole_ligament, m6_holes=mounting_holes+plate_holes)
    minimum=-7 if mount_style=="base_plate" else 0
    maximum=outer+join_width/2
    for tab in ddict_tabs:
        minimum=min(minimum,tab["bounds"][0],tab["bounds"][1])
        maximum=max(maximum,tab["bounds"][2],tab["bounds"][3])
    result = dict(rail)
    # The corner's wider nut boss must also open to both sides of the notch.
    result['key_socket_width']=max(rail['rail_width_mm'],join_width)+2*rail['key_clearance_actual']
    result.update(radius_inner=radius_inner, radius_outer=outer, track_spacing=track_spacing,
                  mount_style=mount_style, base_units=base_units, base_mm=base_units*15-1,
                  base_depth=base_depth, base_centre=grid_centre,
                  join_width=join_width, join_length=join_length, join_height=join_height,
                  join_length_inner=join_length_inner,join_total_length_inner=join_length_inner+rear_bearing_depth,
                  edge_radius=edge_radius,tab_corner_radius=tab_corner_radius,socket_depth_inner=socket_depth_inner,
                  rear_bearing_depth=rear_bearing_depth,rear_face_clearance=rear_face_clearance,
                  join_total_length=bearing_distance,rear_bearing_faces=ddict_bearing_faces,
                  socket_depth=socket_depth, nut_front=nut_front, nut_radius=nut_radius,
                  nut_rear_wall=nut_rear_wall,
                  nut_depth=nut_depth, nut_af=nut_af, nut_roof=nut_roof,
                  nut_loading_length=nut_loading_length, bridge_width=bridge_width,
                  nut_loading_clearance=nut_loading_clearance,
                  bridge_offset=bridge_offset, mounting_holes=mounting_holes,
                  braces=ddict_braces, outside_holes=outside_holes,
                  inside_holes=inside_holes,tabs=ddict_tabs,plate_holes=plate_holes,
                  m3_holes=m3_holes,tab_end_overlap=tab_end_overlap,
                  m3_edge_wall=m3_edge_wall,m3_hole_ligament=m3_hole_ligament,
                  tab_reach=tab_reach,brace_bond=brace_bond,bounds_xy=[minimum,maximum],
                  bounds_min_xy=[min(minimum,-rail["key_depth"]) if rail["end_keys"] else minimum,minimum],
                  key_to_nut_wall=nut_front-rail["key_socket_depth"],
                  joins=ddict_joins, mode=mode)
    result.update(corner_groove_relief=bool(corner_groove_relief),groove_relief_enabled=relief_enabled,
        groove_relief_depth=groove_relief_depth,groove_relief_pitch=groove_relief_pitch,
        groove_relief_land=groove_relief_land,groove_relief_width=groove_relief_width,
        groove_relief_end_margin=groove_relief_end_margin,
        groove_relief_step_height=groove_relief_step_height,
        groove_relief_cross_width=groove_relief_cross_width,
        groove_relief_cross_length=groove_relief_cross_length,
        groove_relief_min_web=rail['web']-(groove_relief_depth if relief_enabled else 0))
    return result


def groove_relief_cells(d,radius):
    """Repeated two-level cross slots, with radial ribs left between cells."""
    start=d['groove_relief_end_margin']
    length=radius*math.pi/2-2*start
    count=math.floor(length/d['groove_relief_pitch'])
    lead=(length-count*d['groove_relief_pitch'])/2
    ddict_cells=[]
    for index in range(count):
        along=start+lead+(index+.5)*d['groove_relief_pitch']
        angle=along/radius
        ddict_cells.append({'along':along,'angle':angle,
            'position':[radius*math.cos(angle),radius*math.sin(angle),0]})
    return ddict_cells


def mounting_plates(**kwargs):
    """Group grid runs into R7 OOBB rectangles, with safe half-grid M3 holes."""
    from oobb import gv
    outside_holes = kwargs.get("outside_holes", [])
    inside_holes = kwargs.get("inside_holes", [])
    radius_inner = kwargs.get("radius_inner", 90)
    radius_outer = kwargs.get("radius_outer", 150)
    tab_width = kwargs.get("tab_width", 29)
    radius = kwargs.get("tab_corner_radius", 7)
    end_overlap = kwargs.get("tab_end_overlap", 1)
    edge_wall = kwargs.get("m3_edge_wall", 3)
    ligament = kwargs.get("m3_hole_ligament", 2)
    m6_holes = kwargs.get("m6_holes", [])
    # Worst shared print allowances are used to select locations in BOTH modes.
    m3_radius = kwargs.get("m3_radius_print", gv("hole_radius_m3","3dpr"))
    m6_radius = kwargs.get("m6_radius_print", gv("hole_radius_m6","3dpr"))
    from shapely.geometry import Point, box
    from shapely.affinity import rotate, translate

    def units(span):
        return max(2, math.ceil((span+1-1e-8)/15))

    ddict_tabs = []
    m3_holes = []
    for side, holes in (("outside",outside_holes),("inside",inside_holes)):
        remaining = set(tuple(point) for point in holes)
        while remaining:
            # Prefer longest horizontal/vertical runs; diagonal runs handle the
            # inner corner pair. A grid point belongs to exactly one plate.
            runs = []
            axis_runs = []
            for step in ((15,0),(0,15),(15,15),(15,-15)):
                for start in sorted(remaining):
                    if (start[0]-step[0],start[1]-step[1]) in remaining:
                        continue
                    run = []
                    point = start
                    while point in remaining:
                        run.append(point)
                        point = (point[0]+step[0],point[1]+step[1])
                    runs.append(run)
                    if step in ((15,0),(0,15)) and len(run)>1:
                        axis_runs.append(run)
            run = max(axis_runs or runs,key=len)
            remaining.difference_update(run)
            if len(run)>1:
                dx,dy=run[-1][0]-run[0][0],run[-1][1]-run[0][1]
                magnitude=math.hypot(dx,dy)
                u=[dx/magnitude,dy/magnitude]
            else:
                x,y=run[0]
                magnitude=math.hypot(x,y)
                u=[y/magnitude,-x/magnitude]
            v=[-u[1],u[0]]
            if sum(v[axis]*sum(p[axis] for p in run) for axis in (0,1))<0:
                u=[-value for value in u]
                v=[-value for value in v]
            us=[x*u[0]+y*u[1] for x,y in run]
            vs=[x*v[0]+y*v[1] for x,y in run]
            centre_u=(min(us)+max(us))/2
            length_units=units(max(us)-min(us)+14)
            width_units=units(tab_width)
            length=15*length_units-1
            # Anchor the hole row 7 mm from the exposed plate edge. Increase
            # the transverse OOBB size until BOTH rounded end corners enter the
            # curved rail. The common groove cutter removes overlapping infill.
            while True:
                width=15*width_units-1
                low=min(vs)-7 if side=="inside" else max(vs)+7-width
                high=low+width
                cap_v=high-radius if side=="inside" else low+radius
                end_radii=[]
                for end_u in (centre_u-length/2,centre_u+length/2):
                    end_radii.append(math.hypot(end_u*u[0]+cap_v*v[0],end_u*u[1]+cap_v*v[1]))
                fits=min(end_radii)>=radius_inner-7+end_overlap if side=="inside" else max(end_radii)<=radius_outer+7-end_overlap
                if fits:
                    break
                width_units+=1
                if width_units>20:
                    raise ValueError("Mounting strip cannot overlap the curved rail")
            centre_v=(low+high)/2
            centre=[centre_u*u[i]+centre_v*v[i] for i in (0,1)]
            angle=math.degrees(math.atan2(u[1],u[0]))
            rounded=box(-length/2+radius,-width/2+radius,length/2-radius,width/2-radius).buffer(radius,quad_segs=32)
            rounded=translate(rotate(rounded,angle,origin=(0,0)),*centre)
            ddict_tabs.append({"holes":[list(p) for p in run],"side":side,
                "centre":centre,"length":length,"width":width,
                "width_units":length_units,"height_units":width_units,
                "corner_radius":radius,"angle":angle,
                "end_corner_radii":end_radii,"m3_holes":[],
                "points":[list(point) for point in list(rounded.exterior.coords)[:-1]],
                "bounds":list(rounded.bounds)})
            # Prefer the midpoint between each M6 pair, then search the global
            # 7.5 mm lattice for single-hole plates. Clearances use print sizes.
            candidates=[]
            for a,b in zip(run,run[1:]):
                candidates.append([(a[0]+b[0])/2,(a[1]+b[1])/2])
            x0,y0,x1,y1=rounded.bounds
            grid=[]
            for ix in range(math.ceil(x0/7.5),math.floor(x1/7.5)+1):
                for iy in range(math.ceil(y0/7.5),math.floor(y1/7.5)+1):
                    grid.append([ix*7.5,iy*7.5])
            grid.sort(key=lambda p:min(math.dist(p,h) for h in run))
            candidates.extend(grid)
            local_candidates=[]
            for x,y in run:
                for sign in (-1,1):
                    local_candidates.append([x+sign*7.5*u[0],y+sign*7.5*u[1]])
            local_candidates.sort(key=lambda point:abs(point[0]-point[1]))
            candidates.extend(local_candidates)
            for point in candidates:
                radial=math.hypot(*point)
                clear_rail=radial>=radius_outer+7+m3_radius+ligament if side=="outside" else radial<=radius_inner-7-m3_radius-ligament
                if not clear_rail or not rounded.contains(Point(point)):
                    continue
                if rounded.boundary.distance(Point(point))<m3_radius+edge_wall-1e-6:
                    continue
                if any(math.dist(point,h)<m3_radius+m6_radius+ligament-1e-6 for h in m6_holes):
                    continue
                if any(math.dist(point,h)<2*m3_radius+ligament for h in m3_holes):
                    continue
                ddict_tabs[-1]["m3_holes"].append(point)
                m3_holes.append(point)
                if len(ddict_tabs[-1]["m3_holes"])>=max(1,len(run)-1):
                    break
            if not ddict_tabs[-1]["m3_holes"]:
                raise ValueError(f"No safely enclosed M3 position for {side} plate {run}")
    return ddict_tabs,m3_holes


def profile(**kwargs):
    arc_segments = kwargs.get("profile_arc_segments", 32)
    options = dict(kwargs)
    options["width"] = 1
    options["height"] = 1
    options["arc_segments"] = arc_segments
    points = rail_outline(**options)
    if math.dist(points[0], points[-1]) < 1e-8:
        points.pop()  # Native sketches close the profile themselves.
    return points


def solid_profile(**kwargs):
    arc_segments = kwargs.get("profile_arc_segments",32)
    d = dimensions(**kwargs)
    half = d["width_mm"]/2
    radius = d["corner_radius"]
    points = []
    points.append([-half,radius])
    points.append([-half,d["body_height"]])
    points.append([half,d["body_height"]])
    points.append([half,radius])
    for index in range(1,2*arc_segments):
        angle = -math.pi*index/(2*arc_segments)
        points.append([radius*math.cos(angle),radius+radius*math.sin(angle)])
    return points


def register_scad(api):
    import importlib.util
    from pathlib import Path
    path = Path(__file__).parent / "components/corner_revolve/working.py"
    spec = importlib.util.spec_from_file_location("_corner_revolve_component", path)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.register(api)


def register_native():
    from oobb_solidcraft import api
    register_scad(api)
