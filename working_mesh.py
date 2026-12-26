"""Export regenerated rail sources in bounded batches with input and output checks."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import subprocess

from scad_help import clean_degenerate_stl_faces


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_digest(path):
    text = path.read_text(encoding="utf8")
    signature = hashlib.sha256(text.encode("utf8"))
    for name in re.findall(r"(?:use|include)\s*<([^>]+)>", text):
        signature.update((path.parent / name).read_text(encoding="utf8").encode("utf8"))
    return signature.hexdigest()


def export(**kwargs):
    workers = kwargs.get("export_workers", 3)
    force = kwargs.get("force_export", False)
    selection = kwargs.get("filter", "")
    index = Path("parts/mesh_checks.json")
    previous = json.loads(index.read_bytes()) if index.is_file() else {}
    tasks = []
    for part in kwargs["parts"]:
        if selection and selection not in part["id"] and selection not in part["oobb_name"]:
            continue
        for mode in kwargs["modes"]:
            tasks.append(Path("parts") / part["id"] / (mode + ".scad"))

    def build(path):
        import trimesh
        stl = path.with_suffix(".stl")
        key = stl.as_posix()
        source = input_digest(path)
        entry = previous.get(key, {})
        if not force and entry.get("source") == source and stl.is_file() and entry["mesh"] == digest(stl):
            print("Checked cached export", stl, flush=True)
            return key, entry
        with TemporaryDirectory() as tmp:
            fresh = Path(tmp) / stl.name
            result = subprocess.run(["openscad", "-o", str(fresh), str(path.resolve())],
                                    capture_output=True, text=True, timeout=1500)
            if result.returncode or not fresh.exists() or "Can't open" in result.stderr:
                raise RuntimeError(f"{path}: {result.stderr}")
            clean_degenerate_stl_faces(fresh)
            mesh = trimesh.load_mesh(fresh)
            if not mesh.is_volume or mesh.body_count != 1:
                raise ValueError(f"Expected one printable body in {path}")
            content = fresh.read_bytes()
            if not stl.exists() or content != stl.read_bytes():
                stl.write_bytes(content)
        print("Exported", stl, flush=True)
        return key, dict(source=source, mesh=digest(stl), extent_mm=mesh.extents.tolist())

    completed = dict(previous) if selection else {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for path, entry in pool.map(build, tasks):
            completed[path] = entry
    if tasks:
        index.write_text(json.dumps(completed, indent=2, sort_keys=True) + "\n", encoding="utf8")
