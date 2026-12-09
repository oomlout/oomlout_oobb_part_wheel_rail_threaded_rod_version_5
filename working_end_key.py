"""One common underside interface for straight and curved rail ends."""
import copy
from pathlib import Path


def append_key(thing, api, **kwargs):
    d = kwargs.get("dimensions", {})
    female = kwargs.get("female", True)
    pos = kwargs.get("pos", [0,0,0])
    rotation_z = kwargs.get("rotation_z", 0)
    overcut = kwargs.get("overcut", .1)
    if not d["end_keys"]:
        return
    local={"components":[],"components_objects":[],"components_string":[]}
    p3={}
    p3["type"]="positive"
    p3["shape"]="cube"
    p3["rot"]=[0,0,0]
    p3["inclusion"]=d["mode"]
    if female:
        p3["size"]=[d["key_socket_width"],d["key_socket_depth"]+overcut,d["key_socket_top"]+overcut]
        p3["pos"]=[-d["key_socket_width"]/2,-overcut,-overcut]
    else:
        points=[]
        points.append([-d["key_depth"],d["key_bottom"]])
        points.append([d["key_anchor"],d["key_bottom"]])
        points.append([d["key_anchor"],d["key_bottom"]+d["key_height"]])
        points.append([0,d["key_bottom"]+d["key_height"]])
        p3["shape"]="polygon"
        p3["points"]=points
        p3["height"]=d["key_width"]
        p3["pos"]=[-d["key_width"]/2,0,0]
        p3["rot"]=[90,0,90]
    api.append_full(local,**p3)
    thing["components"].append({"type":"rotation","typetype":"negative" if female else "positive",
        "objects":local["components"],"rot":[0,0,rotation_z],"pos":copy.deepcopy(pos),"inclusion":d["mode"]})


def write_drawing(folder, d, **kwargs):
    scale = kwargs.get("key_drawing_scale", 26)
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
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="580" viewBox="0 0 1100 580"><rect width="1100" height="580" fill="#f6f4ef"/><g font-family="Segoe UI,Arial" fill="#243a3b">'
    svg+='<text x="40" y="50" font-size="28">Common rail end keys — underside centre section</text>'
    for low,high in ((0,bore_bottom),(bore_top,d["groove_floor"])):
        svg+=f'<rect x="{x(0)}" y="{y(high)}" width="{length*scale}" height="{(high-low)*scale}" fill="#00B1B7"/>'
    svg+=f'<rect x="{x(0)}" y="{y(d["key_socket_top"])}" width="{d["key_socket_depth"]*scale}" height="{d["key_socket_top"]*scale}" fill="#f6f4ef" stroke="#914e7d"/>'
    svg+=f'<polygon points="{x(length)},{y(d["key_bottom"])} {x(length+d["key_depth"])},{y(d["key_bottom"])} {x(length)},{y(d["key_bottom"]+d["key_height"])}" fill="#914e7d"/>'
    notes=[]
    notes.append(f"Tongue: {d['key_width']:g} wide × {d['key_height']:g} high × {d['key_depth']:g} projection")
    notes.append(f"Tongue bottom {d['key_bottom']:g} above the rail bottom")
    notes.append(f"Pocket: {d['key_socket_width']:g} wide × {d['key_socket_depth']:g} deep")
    notes.append(f"Open underneath; pocket roof at Z={d['key_socket_top']:g}")
    notes.append(f"Print clearance: {d['key_clearance_actual']:g} per side / above / behind")
    notes.append("Female at start; male at finish, on every rail")
    notes.append("M6 passage remains above the keyed foot")
    notes.append("Sloped upper tongue face: 45° at defaults")
    for index,note in enumerate(notes):
        svg+=f'<text x="575" y="{135+38*index}" font-size="18">{note}</text>'
    svg+='<text x="40" y="475" font-size="19">Reference 14 mm segment; rails and curves share this local end interface.</text>'
    svg+='<text x="40" y="520" font-size="18">Purple: projecting tongue and bottom-open socket. Nominal dimensions in mm; shown in print mode.</text>'
    svg+='<text x="40" y="560" font-size="16">AI-generated section drawing. Errors possible.</text></g></svg>'
    (Path(folder)/"end_key.svg").write_text(svg,encoding="utf-8")


def mating_samples(d, **kwargs):
    """Interior points of the tongue, mapped to an incoming female end frame."""
    points=[]
    for along in (.25,.5,.75):
        for across in (-.4,0,.4):
            for vertical in (.25,.75):
                points.append([across*d["key_width"],along*d["key_depth"],
                    d["key_bottom"]+vertical*d["key_height"]*(1-along)])
    return points
