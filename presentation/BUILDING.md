# Rebuilding the project

Use the existing project_base/OOBB Python environment and shared OOBB checkout. OpenSCAD and Blender must be on PATH. Bambu Studio is required for slicer verification; the shared print-profile writer locates the installed Windows executable. The browser review uses installed Microsoft Edge through Playwright. Segoe UI and Consolas are used when available; the booklet has standard-font fallbacks. PyMuPDF renders the offline pages directly from the final PDF. Install Chromium for the isolated offline check.

Install additional dependencies from the project root:

```powershell
python -m pip install -r requirements_presentation.txt
python -m playwright install chromium
python action_make_all.py --slice
```

The build resolves the declarations in `config/part_details/<id>/working.yaml` through `working_oomp_populate.py`, materialises full IDs through `working_oomp.py`, then builds geometry in `working_scad.py` and the OOBB routines. Geometry checks, individual CAD sheets and drawings are followed by editable 3MFs, project scenes, the PDF/viewer, READMEs and full-depth taxonomy navigation. Current keyed parts explicitly disable the native STEP backend.

The render stage imports the current production STLs and restores their print poses before assembling them. No production mesh is changed for presentation. The Bambu reel and OOBB car deck are vendored unchanged; the M6 nut display mesh has a recorded units/axis conversion. Source provenance is in `../source_file/presentation/provenance.json`. Rod threads and the car mechanism are illustrative geometry. Teal track, black tyres, user-requested yellow hubs and physical metal/reel materials stay consistent across scenes.

Renders are cached using the source meshes, render recipe and populate presentation inputs. `python working_presentation.py --force-render` rebuilds them explicitly. Editable Blender files are in `scenes/`; published images and 480 px thumbnails are in `images/`. `working_guide.py` rebuilds the 12-page PDF, rod drawings, cut sheets, identical offline HTML viewer, page images and example BOM. `working_documentation.py` rebuilds README blocks, preserving text outside its generated markers.

`working_navigation.py` preserves every taxonomy segment, including corner mount style. Each leaf contains its canonical ID and an identical copy of the canonical printable STL. A previously generated or manually changed navigation tree is preserved with a verified hash inventory in the ignored `.archives/` directory before replacement.

After changing printable geometry or the print preset:

```powershell
python working_3mf.py --slice
python working_documentation.py
python working_review.py
```

The review verifies source/3MF hashes against slicing proofs and captures desktop/mobile README, part and guide layouts. Run `python -m unittest discover -s tests` for geometry, build-contract and presentation-inventory tests. See [review notes](QA.md).

Hardware is excluded from the printable catalogue. The combined 3MFs contain one sample of each active design, in files of at most nine plates. Print the nine-piece kit plate once, then cut the four rods to the lengths listed in the [guide](assembly-guide.pdf). No AI service or network request is needed to regenerate the supplied outputs.
