"""Populate component and track records from the editable full-ID catalogue."""
from pathlib import Path
from collections import Counter

from oomp_populate_helper import build_oomp_id, write_extras
from part_details import definition_id, load_definitions

ROOT = Path(__file__).resolve().parent


def definitions(**kwargs):
    root = Path(kwargs.get("project_root", ROOT))
    manual = Path(kwargs.get("manual_path", "working_manual.yaml"))
    data = load_definitions(root, manual_path=manual)
    return sorted(data, key=lambda item: item.get("catalogue_order", 10**6))


def resolve(record, **kwargs):
    from working_rail import dimensions
    metadata = dict(record)
    metadata.pop("catalogue_order", None)
    if not metadata.get("oobb_type") or "assembly_required" not in metadata:
        return metadata
    details = dict(metadata.pop("oobb_details"))
    if details["oobb_type"] != metadata["oobb_type"]:
        raise ValueError("Conflicting rail types")
    if metadata["oobb_type"] != "rail_kit":
        for key in details:
            if key in kwargs and key not in ("run_scad","run_solidcraft","oobb_type","oobb_name"):
                details[key] = kwargs[key]
        if metadata["oobb_type"] in ("rail_length", "rail_end"):
            details["depth"] = dimensions(**details)["body_height"]
            if details.get("side_hole_layout") == "all":
                key = "taxonomy_11" if details.get("track_family") == "filament_reel" else "taxonomy_9"
                metadata[key] = f"{details['depth']:g}_mm_depth".replace(".","d")
        details.update({k:v for k,v in metadata.items() if k.startswith("taxonomy_")})
        metadata.update(details)
    metadata["oobb_details"] = details
    return metadata


def main(**kwargs):
    selection = kwargs.get("filter", "")
    records = definitions(**kwargs)
    parts = []
    for record in records:
        parts.append(resolve(record, **kwargs))
    import working_oomp_populate_extra_detail
    working_oomp_populate_extra_detail.main(extras=parts)
    selected = []
    for item in parts:
        if not selection or selection in build_oomp_id(dict(item)):
            selected.append(item)
    if not selected:
        raise ValueError(f"No rail design matches {selection!r}")
    write_extras(selected)
    write_presentation_config(parts, **kwargs)
    return selected


def write_presentation_config(parts,**kwargs):
    title = kwargs.get("project_title", "OOBB wheel rail for M6 threaded rod")
    reel_diameter = kwargs.get("render_reel_diameter", 200)
    wheel_radius = kwargs.get("render_wheel_radius", 18)
    kit = next((part for part in parts if part.get("oobb_type") == "rail_kit"), None)
    if kit is None:
        kit, = (item for item in definitions(**kwargs) if item.get("oobb_type") == "rail_kit")
    kit_id = definition_id(kit)
    layout = kit["oobb_details"]
    counts = Counter(piece["role"].split("_")[0] for piece in layout["printed_pieces"])
    approach_sections = kwargs.get("render_approach_sections", counts["approach"])
    exit_sections = kwargs.get("render_exit_sections", counts["exit"])
    car_sections = kwargs.get("render_car_sections", 5)
    import json
    ids=[]
    turn_examples={}
    for part in parts:
        if part.get("oobb_type") in ("rail_length","rail_end","corner_version_1","rail_turn_up"):
            ids.append(build_oomp_id(dict(part)))
            if (part['oobb_type']=='rail_turn_up' and part['width']==4 and part['track_spacing']==64
                    and part['turn_diameter']==200 and part['turn_tread']==2.2 and part['turn_clearance']==0):
                turn_examples[f"reel_upturn_{part['turn_angle']:g}"]=ids[-1]
    ddict_hardware=[]
    cuts = {}
    for row in kit["stock"]:
        run = row["run"]
        cuts[run] = row["length_mm"]
        ddict_hardware.append(dict(id=row["hardware"],name=f"M6 × {row['stock_mm']} mm threaded rod stock",
            quantity=row["quantity"],use=f"Cut {row['label']}1 and {row['label']}2 to {row['length_mm']} mm for the {run}."))
    ddict_hardware.append(dict(kit["hardware"]))
    for index,item in enumerate(ddict_hardware,1):
        item["ref"]=f"H{index}"
        item["oomp_id"]=item["id"]
        item["url"]="https://github.com/oomlout/oomp_hardware_bolt_version_5/tree/main/parts/"+item["id"]+"/"
    ddict_printed=[]
    for key,ref,label,quantity in (("rail","P1","64 mm straight, length 5",approach_sections+exit_sections),
                                   ("corner","P2","64 mm R90 corner, mounting tabs",counts["corner"])):
        component=layout["components"][key]
        ddict_printed.append(dict(ref=ref,name=label,quantity=quantity,key=key,oomp_id=component,
                                  stl=f"parts/{component}/3dpr.stl"))
    ddict_steps=[]
    for step in kit["guide"]["steps"]:
        ddict_steps.append(dict(step))
    data={"title":title,"creator":"Martin McDoozle","part_ids":ids,"kit_id":kit_id,"turn_examples":turn_examples,
        "description":"A modular 3D-printable two-track system for O-ring wheels, filament reels and small OOBB vehicles, joined with M6 threaded rod.",
        "hardware":ddict_hardware,"printed_parts":ddict_printed,"steps":ddict_steps,
        "geometry":{"printed_count":approach_sections+exit_sections+1},"readme":{"layout":"catalogue_with_print_projects"},
        "scene_parameters":{"reel_diameter_mm":reel_diameter,"reel_track_spacing_mm":64,
            "wheel_rolling_radius_mm":wheel_radius,"wheel_cord_diameter_mm":6,
            "car_track_spacing_mm":60,"car_wheelbase_mm":60,"approach_sections":approach_sections,
            "exit_sections":exit_sections,"car_sections":car_sections,
            "reel_position_y_mm":-190,"rod_approach_length_mm":cuts["approach"],"rod_exit_length_mm":cuts["exit"]},
        "assumptions":["The Bambu Lab RSP001 reel uses the unchanged OOMP 3D-printer catalogue model; its internal details are illustrative in that source.",
            "The four-wheel OOBB car is illustrative geometry, not an additional printable product.",
            "The reel is shown on the straight approach; R90 cornering with a rigid reel remains a prototype.",
            "CAD checks and slicer results do not establish physical rolling, load capacity or print fit."]}
    destination=Path("presentation/project.json")
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(data,indent=2),encoding="utf-8")
    import yaml
    listing={"design_type":"Original","description":data['description'],
        "credits":f"Design brief: {data['creator']}. OOBB and OOMP foundations: oomlout.",
        "tags":["OOBB","rail","M6","threaded rod","filament reel"],
        "notes":"Current keyed rails are prototypes. Illustration reel/car are excluded from the printable catalogue."}
    Path('working_makerworld.yaml').write_text(yaml.safe_dump(listing,sort_keys=False,allow_unicode=True),encoding='utf-8')
    catalogue=Path("parts_source/catalogue.txt")
    catalogue.parent.mkdir(parents=True,exist_ok=True)
    catalogue.write_text("\n".join(ids)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
