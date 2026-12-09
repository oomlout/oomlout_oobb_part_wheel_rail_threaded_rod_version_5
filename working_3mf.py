"""Project adapter for catalogues with one print-ready solid per design."""
import argparse
from pathlib import Path
import sys
import json
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

import trimesh
import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "components/print_profiles"))
from print_projects import publish_print_projects, slice_print_projects
from print_project_readmes import update_print_links
from project_summary import SummaryPlate


def main(**kwargs):
    kwargs.setdefault("filter", "")
    kwargs.setdefault("slice_profiles", False)
    update_readmes = kwargs.get("update_readmes", False)
    plates = []
    # Replace this list reader with the project's active populate definitions if needed.
    for part_id in (ROOT / "parts_source/catalogue.txt").read_text(encoding="utf-8").splitlines():
        if not part_id or kwargs["filter"] not in part_id:
            continue
        source = Path("parts") / part_id / "3dpr.stl"
        mesh = trimesh.load_mesh(ROOT / source)
        if mesh.body_count != 1:
            raise ValueError(f"Map the separate physical pieces and quantities for {part_id} in working_3mf.py")
        details=yaml.safe_load((ROOT / "parts" / part_id / "working.yaml").read_text(encoding="utf-8"))["oobb_details"]
        if details["oobb_type"]=="rail_length":
            gauge=f" - {details['track_spacing']} mm" if details['width']==4 else ""
            name=f"Straight {details['width']} x {details['height']}{gauge}"
            note="Female/joined end down; male keys at the top. One connected printed piece."
        else:
            name=f"R90 corner {details['track_spacing']} mm - {details['mount_style'].replace('_',' ')}"
            note="Track face down, as supplied. Outside-load M6 nuts; inspect bridges before use."
        plates.append(SummaryPlate(
            part_id=part_id,
            name=name,
            pieces=[(name, mesh)],
            source_stls=[source.as_posix()],
            notes=note,
            filaments=[2],
        ))
    indexes = publish_print_projects(
        repo_root=ROOT, title=ROOT.name.replace("_", " "), plates=plates,
        template=rail_template(), full_catalogue=not kwargs["filter"],
    )
    if kwargs["slice_profiles"]:
        slice_print_projects(indexes)
    if update_readmes:
        update_print_links(ROOT, indexes)
    return indexes


def rail_template(**kwargs):
    supports = kwargs.get("supports", False)
    source=ROOT/"source_file/print_profiles/default.3mf"
    target=ROOT/"source_file/print_profiles/rails_p1s.3mf"
    with ZipFile(source) as original,ZipFile(target,"w",ZIP_DEFLATED) as output:
        for name in original.namelist():
            payload=original.read(name)
            if name=="Metadata/project_settings.config":
                settings=json.loads(payload)
                settings["enable_support"]="1" if supports else "0"
                payload=json.dumps(settings,ensure_ascii=False).encode()
            info=ZipInfo(name)
            info.compress_type=ZIP_DEFLATED
            output.writestr(info,payload)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filter", default="")
    parser.add_argument("--slice", action="store_true", dest="slice_profiles")
    main(**vars(parser.parse_args()))
