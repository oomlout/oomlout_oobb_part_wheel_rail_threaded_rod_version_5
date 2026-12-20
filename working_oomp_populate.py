from pathlib import Path

from oomp_populate_helper import build_oomp_id, write_extras

from webserver.config_app import TAXONOMY_FIELD_COUNT, taxonomy_key
from webserver.services.source_writer import load_manual_options
from webserver.services.taxonomy_builder import slugify


def manual_part(option, index):
    part = dict(option)
    keys = [taxonomy_key(level) for level in range(1, TAXONOMY_FIELD_COUNT + 1)]
    # Taxonomy segments become folder names in write_extras.
    for key in keys:
        if part.get(key):
            part[key] = slugify(part[key])

    if not any(part.get(key) for key in keys):
        if part.get("type_name") == "hole_cover":
            segments = ["oobb", "part", "hole_cover"]
            for field in ("diameter", "depth", "hole_top_diameter"):
                if part.get(field) is not None:
                    segments.append(f"{slugify(part[field])}_mm_{field}")
        else:
            segments = ["manual", f"entry_{index}"]
        part.update(zip(keys, segments))

    if part.get("type_name") == "hole_cover":
        part.setdefault("oobb_type", "hole_cover")
    return part


def main(**kwargs):
    groove_depth = kwargs.get("groove_depth", 6)
    groove_radius = kwargs.get("groove_radius", 3.5)
    groove_mouth = kwargs.get("groove_mouth", 12)
    hole_centre_height = kwargs.get("hole_centre_height", 7.5)
    web = kwargs.get("web", 3)
    corner_radius = kwargs.get("corner_radius", 7)
    hole_diameter = kwargs.get("hole_diameter", 6)
    hole_diameter_print = kwargs.get("hole_diameter_print", None)
    corner_angle = kwargs.get("corner_angle", 90)
    corner_radius_inner = kwargs.get("corner_radius_inner", 90)
    corner_radius_candidates = kwargs.get("corner_radius_candidates", [60, 75, 90, 105, 120])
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
    nut_depth_extra = kwargs.get("nut_depth_extra", 1)
    nut_loading_length = kwargs.get("nut_loading_length", 24)
    corner_groove_relief = kwargs.get("corner_groove_relief", True)
    groove_relief_depth = kwargs.get("groove_relief_depth", .4)
    groove_relief_pitch = kwargs.get("groove_relief_pitch", 3.0)
    groove_relief_land = kwargs.get("groove_relief_land", 1.2)
    groove_relief_width = kwargs.get("groove_relief_width", 4.8)
    groove_relief_end_margin = kwargs.get("groove_relief_end_margin", 30)
    groove_relief_step_height = kwargs.get("groove_relief_step_height", .2)
    groove_relief_cross_width = kwargs.get("groove_relief_cross_width", .8)
    groove_relief_cross_length = kwargs.get("groove_relief_cross_length", 1.4)
    tab_reach = kwargs.get("tab_reach", 15)
    tab_width = kwargs.get("tab_width", 29)
    tab_corner_radius = kwargs.get("tab_corner_radius", 7)
    tab_end_overlap = kwargs.get("tab_end_overlap", 2.5)
    m3_edge_wall = kwargs.get("m3_edge_wall", 3)
    m3_hole_ligament = kwargs.get("m3_hole_ligament", 2)
    side_holes = kwargs.get("side_holes", True)
    rail_track_spacing = kwargs.get("rail_track_spacing", 60)
    rail_track_spacing_filament_reel = kwargs.get("rail_track_spacing_filament_reel", 64)
    beam_depth = kwargs.get("beam_depth", 3)
    beam_width = kwargs.get("beam_width", 14)
    native_intersecting_bores = kwargs.get("native_intersecting_bores", False)
    end_keys = kwargs.get("end_keys", True)
    key_width = kwargs.get("key_width", 14)
    key_height = kwargs.get("key_height", 3)
    key_bottom = kwargs.get("key_bottom", 0)
    key_depth = kwargs.get("key_depth", 3.5)
    key_tip_height = kwargs.get("key_tip_height", 1)
    key_anchor = kwargs.get("key_anchor", 2)
    key_print_clearance = kwargs.get("key_print_clearance", .2)
    native_keyed_rails = kwargs.get("native_keyed_rails", False)
    tall_track_increment = kwargs.get("tall_track_increment", 15)
    tall_cross_hole_height = kwargs.get("tall_cross_hole_height", 7.5)
    tall_key_z_offset = kwargs.get("tall_key_z_offset", tall_track_increment)
    end_length_units = kwargs.get("end_length_units", 1)
    turn_diameter = kwargs.get("turn_diameter", 200)
    turn_angles = kwargs.get("turn_angles", (45,90))
    turn_tangent = kwargs.get("turn_tangent", 30)
    turn_bearing = kwargs.get("turn_bearing", 60)
    turn_window = kwargs.get("turn_window", 10)
    turn_tread = kwargs.get("turn_tread", 2.2)
    turn_clearance = kwargs.get("turn_clearance", 0)

    from working_rail import dimensions

    common = {}
    common["width"] = 1
    common["groove_depth"] = groove_depth
    common["groove_radius"] = groove_radius
    common["groove_mouth"] = groove_mouth
    common["hole_centre_height"] = hole_centre_height
    common["web"] = web
    common["corner_radius"] = corner_radius
    common["hole_diameter"] = hole_diameter
    common["hole_diameter_print"] = hole_diameter_print
    common["oobb_type"] = "rail_length"
    common["oobb_name"] = "rail_length"
    common["run_scad"] = True
    native_allowed = not end_keys or native_keyed_rails
    common["run_solidcraft"] = "working_scad" if native_allowed else False
    common["native_export_status"] = "enabled" if native_allowed else "disabled_keyed_foot_boolean_failure"
    common["taxonomy_1"] = "oopp"
    common["taxonomy_2"] = "part"
    common["taxonomy_3"] = "wheel"
    common["taxonomy_4"] = "rail"
    common["taxonomy_5"] = "threaded_rod"
    common["taxonomy_6"] = "rail_length"
    common["taxonomy_7"] = "1_width"
    common["depth"] = dimensions(**common)["body_height"]
    common["side_holes"] = side_holes
    common["print_orientation"] = "end_on_bed"
    common["end_keys"] = end_keys
    common["key_width"] = key_width
    common["key_height"] = key_height
    common["key_tip_height"] = key_tip_height
    common["key_bottom"] = key_bottom
    common["key_depth"] = key_depth
    common["key_anchor"] = key_anchor
    common["key_print_clearance"] = key_print_clearance
    common["key_interface"] = "rounded_foot_notch_female_start_male_finish"

    ddict_parts = []
    ddict_parts.append({**common, "height": 1, "taxonomy_8": "1_height"})
    ddict_parts.append({**common, "height": 3, "taxonomy_8": "3_height"})
    complex_native={"run_solidcraft":"working_scad" if native_intersecting_bores and native_allowed else False,
                    "native_export_status":("experimental" if native_intersecting_bores else "disabled_intersecting_bore_native_failure") if native_allowed else "disabled_keyed_foot_boolean_failure"}
    ddict_parts.append({**common, **complex_native, "height": 5, "taxonomy_8": "5_height"})
    ddict_parts.append({**common, **complex_native, "height": 10, "taxonomy_8": "10_height"})
    ddict_parts.append({**common, **complex_native, "height": 15, "taxonomy_8": "15_height"})
    paired = dict(common)
    paired["width"] = 4
    paired["taxonomy_7"] = "4_width"
    paired["track_spacing"] = rail_track_spacing
    paired["track_family"] = "oobb"
    paired["track_spacing_datum"] = "groove_centre_to_groove_centre"
    paired["beam_depth"] = beam_depth
    paired["beam_width"] = beam_width
    paired["print_orientation"] = "end_on_bed"
    paired["beam_layout"] = "single_end"
    paired["beam_end"] = "negative_y"
    ddict_parts.append({**paired,"height":1,"taxonomy_8":"1_height"})
    ddict_parts.append({**paired,**complex_native,"height":3,"taxonomy_8":"3_height"})
    ddict_parts.append({**paired,**complex_native,"height":5,"taxonomy_8":"5_height"})
    ddict_parts.append({**paired,**complex_native,"height":10,"taxonomy_8":"10_height"})
    ddict_parts.append({**paired,**complex_native,"height":15,"taxonomy_8":"15_height"})
    paired_filament_reel = dict(paired)
    paired_filament_reel["track_spacing"] = rail_track_spacing_filament_reel
    paired_filament_reel["track_family"] = "filament_reel"
    paired_filament_reel["taxonomy_9"] = "filament_reel"
    paired_filament_reel["taxonomy_10"] = f"{rail_track_spacing_filament_reel:g}_mm_track_spacing"
    ddict_parts.append({**paired_filament_reel,"height":1,"taxonomy_8":"1_height"})
    ddict_parts.append({**paired_filament_reel,**complex_native,"height":3,"taxonomy_8":"3_height"})
    ddict_parts.append({**paired_filament_reel,**complex_native,"height":5,"taxonomy_8":"5_height"})
    ddict_parts.append({**paired_filament_reel,**complex_native,"height":10,"taxonomy_8":"10_height"})
    ddict_parts.append({**paired_filament_reel,**complex_native,"height":15,"taxonomy_8":"15_height"})

    # All fifteen straight sizes get a second, taller family. Only the upper row
    # runs lengthwise; the complete lower grid runs across each rail.
    tall = dict(common)
    tall["hole_centre_height"] = hole_centre_height+tall_track_increment
    tall["cross_hole_centre_height"] = tall_cross_hole_height
    tall["key_z_offset"] = tall_key_z_offset
    tall["key_alignment_datum"] = "running_groove_and_longitudinal_bore"
    tall["side_hole_layout"] = "all"
    tall["side_holes"] = True
    tall["run_solidcraft"] = False
    tall["depth"] = dimensions(**tall)["body_height"]
    tall["taxonomy_9"] = f"{tall['depth']:g}_mm_depth".replace('.','d')
    ddict_parts.append({**tall,"height":1,"taxonomy_8":"1_height"})
    ddict_parts.append({**tall,"height":3,"taxonomy_8":"3_height"})
    ddict_parts.append({**tall,"height":5,"taxonomy_8":"5_height"})
    ddict_parts.append({**tall,"height":10,"taxonomy_8":"10_height"})
    ddict_parts.append({**tall,"height":15,"taxonomy_8":"15_height"})
    tall_paired = {**paired,**{key:value for key,value in tall.items() if key not in ('width','taxonomy_7')}}
    ddict_parts.append({**tall_paired,"height":1,"taxonomy_8":"1_height"})
    ddict_parts.append({**tall_paired,"height":3,"taxonomy_8":"3_height"})
    ddict_parts.append({**tall_paired,"height":5,"taxonomy_8":"5_height"})
    ddict_parts.append({**tall_paired,"height":10,"taxonomy_8":"10_height"})
    ddict_parts.append({**tall_paired,"height":15,"taxonomy_8":"15_height"})
    tall_filament = dict(tall_paired)
    tall_filament["track_spacing"] = rail_track_spacing_filament_reel
    tall_filament["track_family"] = "filament_reel"
    tall_filament["taxonomy_9"] = "filament_reel"
    tall_filament["taxonomy_10"] = f"{rail_track_spacing_filament_reel:g}_mm_track_spacing"
    tall_filament["taxonomy_11"] = tall["taxonomy_9"]
    ddict_parts.append({**tall_filament,"height":1,"taxonomy_8":"1_height"})
    ddict_parts.append({**tall_filament,"height":3,"taxonomy_8":"3_height"})
    ddict_parts.append({**tall_filament,"height":5,"taxonomy_8":"5_height"})
    ddict_parts.append({**tall_filament,"height":10,"taxonomy_8":"10_height"})
    ddict_parts.append({**tall_filament,"height":15,"taxonomy_8":"15_height"})

    # End stops keep the existing section envelope but have a flat, solid top.
    end = dict(common)
    end["oobb_type"] = "rail_end"
    end["oobb_name"] = "rail_end"
    end["taxonomy_6"] = "rail_end"
    end["height"] = end_length_units
    end["taxonomy_8"] = f"{end_length_units:g}_height"
    end["groove_enabled"] = False
    end["side_holes"] = False
    end["run_solidcraft"] = False
    ddict_parts.append(dict(end))
    end_paired = {**paired,**{key:value for key,value in end.items() if key not in ('width','taxonomy_7')}}
    ddict_parts.append(dict(end_paired))
    ddict_parts.append({**end_paired,"track_spacing":rail_track_spacing_filament_reel,
        "track_family":"filament_reel","taxonomy_9":"filament_reel",
        "taxonomy_10":f"{rail_track_spacing_filament_reel:g}_mm_track_spacing"})

    # Four printable R90 corners, with either a full deck or two mounting bridges.
    corner = dict(common)
    corner["oobb_type"] = "corner_version_1"
    corner["oobb_name"] = "corner_version_1"
    corner["taxonomy_6"] = "corner_version_1"
    corner["run_scad"] = True
    # The native kernel currently fails Boolean cuts on these revolved sections.
    # SCAD/STL remains the production route; do not fail make-all on that backend.
    corner["run_solidcraft"] = False
    corner["native_export_status"] = "disabled_curved_boolean_failure"
    corner["status"] = "prototype"
    corner["width"] = base_units
    corner["height"] = base_units
    corner["base_units"] = base_units
    corner["base_depth"] = base_depth
    corner["join_width"] = join_width
    corner["join_length"] = join_length
    corner["join_length_inner"] = join_length_inner
    corner["edge_radius"] = edge_radius
    corner["socket_depth_inner"] = socket_depth_inner
    corner["rear_bearing_depth"] = rear_bearing_depth
    corner["rear_face_clearance"] = rear_face_clearance
    corner["join_height"] = join_height
    corner["socket_depth"] = socket_depth
    corner["nut_front"] = nut_front
    corner["nut_rear_wall"] = nut_rear_wall
    corner["nut_depth_extra"] = nut_depth_extra
    corner["nut_overhang"] = True
    corner["nut_access"] = "outside"
    corner["middle_brace_angles"] = [30,60]
    corner["outside_tabs"] = True
    corner["inside_tabs"] = True
    corner["tab_reach"] = tab_reach
    corner["tab_width"] = tab_width
    corner["tab_corner_radius"] = tab_corner_radius
    corner["tab_end_overlap"] = tab_end_overlap
    corner["tab_grouping"] = "collinear_oobb_plates"
    corner["m3_edge_wall"] = m3_edge_wall
    corner["m3_hole_ligament"] = m3_hole_ligament
    corner["full_plate_pattern"] = "10x10_m6"
    corner["nut_loading_length"] = nut_loading_length
    corner["corner_groove_relief"] = corner_groove_relief
    corner["groove_relief_depth"] = groove_relief_depth
    corner["groove_relief_pitch"] = groove_relief_pitch
    corner["groove_relief_land"] = groove_relief_land
    corner["groove_relief_width"] = groove_relief_width
    corner["groove_relief_end_margin"] = groove_relief_end_margin
    corner["groove_relief_step_height"] = groove_relief_step_height
    corner["groove_relief_cross_width"] = groove_relief_cross_width
    corner["groove_relief_cross_length"] = groove_relief_cross_length
    corner["mount_level"] = "rail_lips"
    corner["print_orientation"] = "track_face_down"
    corner["track_spacing_datum"] = "groove_centre_to_groove_centre"
    corner["corner_angle"] = corner_angle
    corner["corner_radius_inner"] = corner_radius_inner
    corner["corner_radius_reference"] = "inner_groove_centreline"
    corner["corner_radius_candidates"] = corner_radius_candidates
    corner["radius_selection_status"] = "r90_locked"
    corner["wheel_arrangement"] = "single_rigid_axle"
    corner["taxonomy_9"] = "90_mm_inner_radius"
    corner["taxonomy_10"] = "90_degree"
    corner["taxonomy_11"] = "10x10"
    ddict_parts.append({**corner, "track_family": "filament_reel", "track_spacing": 64, "mount_style": "base_plate", "taxonomy_7": "filament_reel", "taxonomy_8": "64_mm_track_spacing", "taxonomy_12": "base_plate"})
    ddict_parts.append({**corner, "track_family": "filament_reel", "track_spacing": 64, "mount_style": "mounting_tabs", "taxonomy_7": "filament_reel", "taxonomy_8": "64_mm_track_spacing", "taxonomy_12": "mounting_tabs"})
    ddict_parts.append({**corner, "track_family": "oobb", "track_spacing": 60, "mount_style": "base_plate", "taxonomy_7": "oobb", "taxonomy_8": "60_mm_track_spacing", "taxonomy_12": "base_plate"})
    ddict_parts.append({**corner, "track_family": "oobb", "track_spacing": 60, "mount_style": "mounting_tabs", "taxonomy_7": "oobb", "taxonomy_8": "60_mm_track_spacing", "taxonomy_12": "mounting_tabs"})

    # The diameter refers to the rolling surface at the edges of the rim tread.
    turn = dict(common)
    turn.update(oobb_type="rail_turn_up",oobb_name="rail_turn_up",taxonomy_6="rail_turn_up",
                turn_diameter=turn_diameter,turn_tangent=turn_tangent,turn_bearing=turn_bearing,
                turn_window=turn_window,turn_tread=turn_tread,turn_clearance=turn_clearance,
                nut_front=nut_front,nut_depth_extra=nut_depth_extra,nut_overhang=True,
                edge_radius=edge_radius,beam_depth=beam_depth,beam_width=beam_width,
                print_orientation="flat_base_down",run_solidcraft=False,
                native_export_status="scad_only_vertical_sweep",status="prototype",
                taxonomy_8=f"{turn_diameter:g}_mm_diameter".replace(".","d"))
    for angle in turn_angles:
        variant=dict(turn,turn_angle=angle,taxonomy_9=f"{angle:g}_degree".replace(".","d"))
        ddict_parts.append(dict(variant))
        ddict_parts.append({**variant,"width":4,"taxonomy_7":"4_width",
            "track_family":"filament_reel","track_spacing":rail_track_spacing_filament_reel,
            "track_spacing_datum":"groove_centre_to_groove_centre","taxonomy_10":"filament_reel",
            "taxonomy_11":f"{rail_track_spacing_filament_reel:g}_mm_track_spacing"})

    parts = ddict_parts
    options = load_manual_options(Path("working_manual.yaml"))
    parts.extend(manual_part(option, index) for index, option in enumerate(options, start=1))

    for part in parts:
        if part.get("oobb_type"):
            details = {"run_scad": True, "run_solidcraft": False}
            details.update({key: value for key, value in part.items() if key != "oobb_details"})
            details.update(part.get("oobb_details", {}))
            part["oobb_details"] = details

    import working_oomp_populate_extra_detail
    working_oomp_populate_extra_detail.main(extras=parts)
    write_extras(parts)
    write_presentation_config(parts,**kwargs)


def write_presentation_config(parts,**kwargs):
    title = kwargs.get("project_title", "OOBB wheel rail for M6 threaded rod")
    reel_diameter = kwargs.get("render_reel_diameter", 200)
    wheel_radius = kwargs.get("render_wheel_radius", 18)
    approach_sections = kwargs.get("render_approach_sections", 5)
    exit_sections = kwargs.get("render_exit_sections", 3)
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
    ddict_hardware.append({"id":"hardware_threaded_rod_m6_1000_mm_length","name":"M6 × 1000 mm threaded rod stock","quantity":2,"use":"Cut to 400 mm for the five-section straight approach."})
    ddict_hardware.append({"id":"hardware_threaded_rod_m6_300_mm_length","name":"M6 × 300 mm threaded rod stock","quantity":2,"use":"Cut to 250 mm for the three-section exit and nut overrun."})
    ddict_hardware.append({"id":"hardware_nut_m6","name":"M6 hex nut","quantity":8,"use":"Four captive nuts in the corner and four retaining nuts at the free ends."})
    for index,item in enumerate(ddict_hardware,1):
        item["ref"]=f"H{index}"
        item["oomp_id"]=item["id"]
        item["url"]="https://github.com/oomlout/oomp_hardware_bolt_version_5/tree/main/parts/"+item["id"]+"/"
    prefix="oopp_part_wheel_rail_threaded_rod_"
    ddict_printed=[]
    ddict_printed.append({"ref":"P1","name":"64 mm straight, length 5","quantity":approach_sections+exit_sections,"key":"rail",
        "oomp_id":prefix+"rail_length_4_width_5_height_filament_reel_64_mm_track_spacing",
        "stl":"parts/"+prefix+"rail_length_4_width_5_height_filament_reel_64_mm_track_spacing/3dpr.stl"})
    ddict_printed.append({"ref":"P2","name":"64 mm R90 corner, mounting tabs","quantity":1,"key":"corner",
        "oomp_id":prefix+"corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs",
        "stl":"parts/"+prefix+"corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs/3dpr.stl"})
    ddict_steps=[]
    ddict_steps.append({"id":"prepare","action":"Print eight straight sections and one corner in their supplied orientations. Cut and deburr two rods to 400 mm and two to 250 mm.","image":"step_1_prepare"})
    ddict_steps.append({"id":"nuts","action":"Slide four M6 nuts into the corner's outside-loading pockets, 15 mm behind the join faces.","image":"step_2_nuts"})
    ddict_steps.append({"id":"join","action":"Seat the matching underside keys. Pass the rods through the straight bores and into the captive corner nuts.","image":"step_3_join"})
    ddict_steps.append({"id":"retain","action":"Fit the four retaining nuts at the free ends. Check the joints and try the chosen reel or wheels by hand.","image":"step_4_finished"})
    data={"title":title,"creator":"Martin McDoozle","part_ids":ids,"turn_examples":turn_examples,
        "description":"A modular 3D-printable two-track system for O-ring wheels, filament reels and small OOBB vehicles, joined with M6 threaded rod.",
        "hardware":ddict_hardware,"printed_parts":ddict_printed,"steps":ddict_steps,
        "geometry":{"printed_count":approach_sections+exit_sections+1},"readme":{"layout":"catalogue_with_print_projects"},
        "scene_parameters":{"reel_diameter_mm":reel_diameter,"reel_track_spacing_mm":64,
            "wheel_rolling_radius_mm":wheel_radius,"wheel_cord_diameter_mm":6,
            "car_track_spacing_mm":60,"car_wheelbase_mm":60,"approach_sections":approach_sections,
            "exit_sections":exit_sections,"car_sections":car_sections,
            "reel_position_y_mm":-190,"rod_approach_length_mm":400,"rod_exit_length_mm":250},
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
