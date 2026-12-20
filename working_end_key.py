"""One groove-aligned key interface for standard, taller and curved rail ends."""
import copy
import math
from pathlib import Path


def foot_profile(d,**kwargs):
    segments=kwargs.get('key_arc_segments',128)
    radius=d['corner_radius']
    roof=d['key_height']
    half=min(d['key_width']/2,math.sqrt(2*radius*roof-roof*roof) if roof<radius else radius)
    bottom=radius-math.sqrt(radius*radius-half*half)
    start=math.atan2(bottom-radius,-half)
    finish=math.atan2(bottom-radius,half)
    points=[]
    for index in range(segments+1):
        angle=start+(finish-start)*index/segments
        points.append([radius*math.cos(angle),radius+radius*math.sin(angle)])
    if roof>bottom+1e-8:
        points.append([half,roof])
        points.append([-half,roof])
    return points


def roof_height(d,along):
    return d['key_height']-(d['key_height']-d['key_tip_height'])*min(along/d['key_depth'],1)


def key_volumes(d,section):
    """Integrate the rounded foot and matched notch, independently of the mesh."""
    import numpy as np
    from shapely.geometry import box
    nodes,weights=np.polynomial.legendre.leggauss(32)
    added=removed=0.0
    radius=d['corner_radius']
    for node,weight in zip(nodes,weights):
        along=(node+1)*d['key_depth']/2
        roof=roof_height(d,along)
        half=min(d['key_width']/2,math.sqrt(2*radius*roof-roof*roof) if roof<radius else radius)
        area=2*(roof-radius)*half+half*math.sqrt(radius*radius-half*half)+radius*radius*math.asin(half/radius)
        added+=weight*area*d['key_depth']/2
        removed+=weight*section.intersection(box(-d['key_socket_width']/2,d['key_socket_floor'],d['key_socket_width']/2,d['key_z_offset']+roof+d['key_clearance_actual'])).area*d['key_depth']/2
    removed+=d['key_clearance_actual']*section.intersection(box(-d['key_socket_width']/2,d['key_socket_floor'],d['key_socket_width']/2,d['key_z_offset']+d['key_tip_height']+d['key_clearance_actual'])).area
    return added,removed


def append_key(thing, api, **kwargs):
    d = kwargs.get("dimensions", {})
    female = kwargs.get("female", True)
    pos = kwargs.get("pos", [0,0,0])
    rotation_z = kwargs.get("rotation_z", 0)
    overcut = kwargs.get("overcut", .1)
    key_z_offset = d.get("key_z_offset", 0)
    if not d["end_keys"]:
        return
    local={"components":[],"components_objects":[],"components_string":[]}
    p3={}
    p3["type"]="positive"
    p3["shape"]="polygon"
    p3["rot"]=[0,0,0]
    p3["inclusion"]=d["mode"]
    if female:
        floor=-d['key_clearance_actual']-(overcut if key_z_offset==0 else 0)
        points=[]
        points.append([-overcut,floor])
        points.append([d['key_socket_depth'],floor])
        points.append([d['key_socket_depth'],d['key_tip_height']+d['key_clearance_actual']])
        points.append([d['key_depth'],d['key_tip_height']+d['key_clearance_actual']])
        points.append([0,d['key_socket_top']])
        points.append([-overcut,d['key_socket_top']+overcut])
        p3['points']=points
        p3['height']=d['key_socket_width']
        p3['pos']=[-d['key_socket_width']/2,0,0]
        p3['rot']=[90,0,90]
    else:
        p3['points']=foot_profile(d)
        p3['height']=d['key_depth']+d['key_anchor']
        p3['pos']=[0,d['key_anchor'],0]
        p3['rot']=[90,0,0]
        api.append_full(local,**p3)
        p3=copy.deepcopy(p3)
        p3['type']='negative'
        points=[]
        slope=(d['key_height']-d['key_tip_height'])/d['key_depth']
        points.append([-d['key_depth']-overcut,d['key_tip_height']-slope*overcut])
        points.append([0,d['key_height']])
        points.append([d['key_anchor']+overcut,d['key_height']])
        points.append([d['key_anchor']+overcut,d['key_height']+overcut])
        points.append([-d['key_depth']-overcut,d['key_height']+overcut])
        p3["points"]=points
        p3["height"]=d["key_width"]+2*overcut
        p3["pos"]=[-d["key_width"]/2-overcut,0,0]
        p3["rot"]=[90,0,90]
    api.append_full(local,**p3)
    placement=copy.deepcopy(pos)
    placement[2]+=key_z_offset
    thing["components"].append({"type":"rotation","typetype":"negative" if female else "positive",
        "objects":local["components"],"rot":[0,0,rotation_z],"pos":placement,"inclusion":d["mode"]})


def write_drawing(folder, d, **kwargs):
    scale = kwargs.get("key_drawing_scale", 26)
    scale = min(scale,320/d['groove_floor'])
    if not d["end_keys"]:
        return
    def x(value):
        return 120+scale*value
    def y(value):
        return 410-scale*value
    # A 14 mm reference body shows the common interface independently of length.
    length=14
    bore_bottom=d["hole_centre_height"]-d["hole_diameter_actual"]/2
    bore_top=d["hole_centre_height"]+d["hole_diameter_actual"]/2
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="800" viewBox="0 0 1300 800"><rect width="1300" height="800" fill="#f6f4ef"/><g font-family="Segoe UI,Arial" fill="#243a3b">'
    svg+='<text x="40" y="50" font-size="28">Rounded-foot interlock — open notch and matching tongue</text>'
    for low,high in ((0,bore_bottom),(bore_top,d["groove_floor"])):
        svg+=f'<rect x="{x(0)}" y="{y(high)}" width="{length*scale}" height="{(high-low)*scale}" fill="#00B1B7"/>'
    lower_cross_row=d.get('side_hole_layout')=='all' and d.get('cross_hole_centre_height')!=d['hole_centre_height']
    if lower_cross_row:
        svg+=f'<circle cx="{x(length/2)}" cy="{y(d["cross_hole_centre_height"])}" r="{d["hole_diameter_actual"]*scale/2}" fill="#f6f4ef" stroke="#243a3b"/>'
    offset=d.get('key_z_offset',0)
    floor=d['key_socket_floor']
    roof=offset+d['key_socket_top']
    nose=offset+d['key_tip_height']+d['key_clearance_actual']
    socket_points=f'{x(0)},{y(floor)} {x(d["key_socket_depth"])},{y(floor)} {x(d["key_socket_depth"])},{y(nose)} {x(d["key_depth"])},{y(nose)} {x(0)},{y(roof)}'
    svg+=f'<polygon points="{socket_points}" fill="#f6f4ef" stroke="#914e7d"/>'
    tongue_points=f'{x(length)},{y(offset)} {x(length+d["key_depth"])},{y(offset)} {x(length+d["key_depth"])},{y(offset+d["key_tip_height"])} {x(length)},{y(offset+d["key_height"])}'
    svg+=f'<polygon points="{tongue_points}" fill="#914e7d"/>'
    notes=[]
    notes.append(f"R{d['corner_radius']:g} foot tongue; {d['key_depth']:g} mm projection")
    notes.append(f"Tongue bottom {offset+d['key_bottom']:g} above the rail bottom")
    notes.append(f"Full-width open notch: {d['key_socket_depth']:g} mm print depth")
    notes.append(f"Notch floor Z={floor:g}; front roof Z={roof:g}")
    notes.append(f"Print clearance: {d['key_clearance_actual']:g} above / below / behind")
    notes.append("Female at start; male at finish, on every rail")
    notes.append("M6 passage remains above the keyed foot")
    notes.append(f"Sloped upper tongue face: {math.degrees(math.atan2(d['key_height']-d['key_tip_height'],d['key_depth'])):.1f}°")
    if lower_cross_row:
        notes.append(f"Cross-hole row at Z={d['cross_hole_centre_height']:g}; lengthwise bore at Z={d['hole_centre_height']:g}")
    for index,note in enumerate(notes):
        svg+=f'<text x="700" y="{135+38*index}" font-size="18">{note}</text>'
    svg+='<text x="40" y="505" font-size="19">Reference 14 mm segment; rails and curves share this local end interface.</text>'
    front=' '.join(f'{235+px*16},{700-pz*16}' for px,pz in foot_profile(d))
    svg+='<text x="40" y="550" font-size="19">End view: tongue continues the R7 rounded underside</text>'
    svg+=f'<polygon points="{front}" fill="#914e7d" stroke="#243a3b"/>'
    svg+='<text x="420" y="650" font-size="18">The female notch opens across the rail.</text>'
    svg+='<text x="420" y="683" font-size="18">Taller parts keep the 15 mm raised mating datum.</text>'
    svg+='<text x="40" y="745" font-size="18">Purple: matching foot profile. Align running grooves when joining different-height rails.</text>'
    svg+='<text x="40" y="785" font-size="16">AI-generated section drawing. Errors possible.</text></g></svg>'
    (Path(folder)/"end_key.svg").write_text(svg,encoding="utf-8")


def mating_samples(d, **kwargs):
    """Interior points of the tongue, mapped to an incoming female end frame."""
    points=[]
    for along in (.25,.5,.75):
        roof=roof_height(d,along*d['key_depth'])
        radius=d['corner_radius']
        half=min(d['key_width']/2,math.sqrt(2*radius*roof-roof*roof))
        for fraction in (-.7,0,.7):
            across=fraction*half
            bottom=radius-math.sqrt(radius*radius-across*across)
            for vertical in (.25,.75):
                points.append([across,along*d["key_depth"],
                    d.get('key_z_offset',0)+bottom+vertical*(roof-bottom)])
    return points
