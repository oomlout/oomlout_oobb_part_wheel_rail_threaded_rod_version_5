"""Resolve the complete 64 mm kit from its two production component exports."""
from pathlib import Path
import json
import shutil

import numpy as np
import trimesh
import yaml

import working_printed_pieces as indexed

ROOT = Path(__file__).resolve().parent
REPO = "oomlout_oobb_part_wheel_rail_threaded_rod_version_5"
PROJECT = "https://github.com/oomlout/" + REPO
SITE = "https://oomlout.github.io/" + REPO + "/"


def design():
    data = json.loads((ROOT / "presentation/project.json").read_bytes())
    folder = ROOT / "parts" / data["kit_id"]
    kit = yaml.safe_load((folder / "working.yaml").read_bytes())
    if kit["id"] != folder.name or not kit["assembly_required"] or not kit["cut_stock"]:
        raise ValueError("The complete track needs a full ID, stock and assembly instructions")
    return folder, kit


def standalone(component):
    source = (component / "3dpr.scad").read_text(encoding="utf8")
    helper = "oobb_rounded_rectangle_edges.scad"
    reference = f"use <../scad_reference/{helper}>;"
    if reference in source:
        module = (component.parent / "scad_reference" / helper).read_text(encoding="utf8")
        source = source.replace(reference, module.strip())
    if "use <" in source or "include <" in source:
        raise ValueError(f"Unresolved OpenSCAD dependency in {component}")
    return source


def packed(folder, layout, **kwargs):
    """Two straights sit above the corner. Three columns of two run beside it."""
    gap = kwargs.get("gap", layout["plate_gap_mm"])
    components = layout["components"]
    meshes = {}
    scad = []
    for key, component_id in components.items():
        source = ROOT / "parts" / component_id
        part = yaml.safe_load((source / "working.yaml").read_bytes())
        details = part["oobb_details"]
        if details["track_spacing"] != 64 or not details["end_keys"]:
            raise ValueError(f"Wrong gauge or key profile for {source}")
        if key == "rail" and (details["height"] != 5 or details.get("side_hole_layout") == "all"):
            raise ValueError("The kit takes a standard five-unit rail")
        if key == "corner" and (details["corner_radius_inner"], details["mount_style"]) != (90, "mounting_tabs"):
            raise ValueError("The kit takes the tabbed R90 corner")
        mesh = trimesh.load_mesh(source / "3dpr.stl")
        if mesh.body_count != 1 or not mesh.is_volume or abs(mesh.bounds[0, 2]) > .001:
            raise ValueError(f"Invalid production mesh in {source}")
        meshes[key] = mesh
        code = standalone(source)
        scad.append(f"module {key}() {{\n{code}\n}}")
        (folder / f"3dpr_{key}.scad").write_text(code, encoding="utf8")
        shutil.copyfile(source / "3dpr.stl", folder / f"3dpr_{key}.stl")
    width, depth = meshes["corner"].extents[:2]
    length, thickness = meshes["rail"].extents[:2]
    specs = layout["printed_pieces"]
    if [s["component"] for s in specs] != ["rail"] * 8 + ["corner"] or gap < 3:
        raise ValueError("This print layout needs eight straights, a corner and at least 3 mm spacing")
    bodies = []
    for number, spec in enumerate(specs):
        key = spec["component"]
        mesh = meshes[key].copy()
        angle = 0
        x, y = 0, 0
        if number < 6:
            angle = 90
            mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [0, 0, 1]))
            x = width + gap + (number // 2) * (thickness + gap)
            y = (number % 2) * (length + gap)
        elif number < 8:
            x = (number - 6) * (length + gap)
            y = depth + gap
        shift = np.array([x, y, 0]) - mesh.bounds[0]
        mesh.apply_translation(shift)
        scad.append(f"translate({shift.round(6).tolist()}) rotate([0,0,{angle}]) {key}();")
        bodies.append((spec["name"], mesh))
    combined = trimesh.util.concatenate([mesh for _, mesh in bodies])
    if combined.body_count != len(specs) or not combined.is_volume:
        raise ValueError("Expected nine closed print bodies")
    combined.export(folder / "3dpr.stl")
    (folder / "3dpr.scad").write_text("\n".join(scad)+"\n", encoding="utf8")
    return bodies


def make_plate(**kwargs):
    from project_summary import SummaryPlate
    folder, kit = design()
    layout = kit["oobb_details"]
    specs = layout["printed_pieces"]
    rows = indexed.describe(folder, specs)
    bodies = packed(folder, layout, **kwargs)
    sources = {}
    paths = []
    for row, spec in zip(rows, specs, strict=True):
        leaf = folder / row["folder"]
        leaf.mkdir(exist_ok=True)
        (leaf / "piece.yaml").write_text(yaml.safe_dump(row, sort_keys=False, allow_unicode=True), encoding="utf8")
        sources[row["index"]] = "3dpr_" + spec["component"]
        paths.append((leaf / "3dpr.stl").relative_to(ROOT).as_posix())
    indexed.write_exports(folder, rows, sources)
    return SummaryPlate(part_id=folder.name, name=kit["display_name"], pieces=bodies,
                        source_stls=paths, filaments=[2]*len(rows), keep_layout=True,
                        notes="Print all nine pieces once. Use two pairs of cut M6 rods and eight M6 nuts.")


def pictures(**kwargs):
    folder, kit = design()
    raw = ROOT / "presentation/raw"
    for spec in kit["oobb_details"]["printed_pieces"]:
        shutil.copyfile(raw / ("part_" + spec["component"] + ".png"),
                        folder / f"part_{spec['index']}" / "3dpr.png")
    shutil.copyfile(ROOT / "presentation/images/printed_details.png", folder / "rail_presentation.png")
    shutil.copyfile(ROOT / "presentation/images/thumbnails/printed_details.png",
                    ROOT / "presentation/images/thumbnails" / (folder.name + ".png"))
