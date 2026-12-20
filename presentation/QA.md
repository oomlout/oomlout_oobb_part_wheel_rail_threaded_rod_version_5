# Digital validation and review

The catalogue contains 41 printable designs. The illustrated 64 mm example uses eight paired straight pieces and one tabbed R90 corner, with four M6 rods and eight nuts. Four nuts are captive in the corner; four retain the free ends.

- [Scene inventory and contact positions](qa/scene_validation.json)
- [Guide page order, text bounds and BOM totals](qa/guide_validation.json)
- [README targets, thumbnails and taxonomy STL hashes](qa/catalogue_validation.json)
- [Presentation package consistency](qa/validation.json)
- [Public OOMP hardware identities](qa/hardware_sources.json)
- [Desktop/mobile review and delivered-file hashes](qa/delivery_review.json)
- [Printer profiles, production source hashes and per-file slicing results](../output/main/plates.yaml)
- [Nominal and printable straight mesh probes](../build/rail_validation.json)
- [Mixed-height key mating checks in both directions](../build/key_alignment_validation.json)
- [Nominal and printable corner mesh probes](../build/corner_validation.json)
- [Upturn reel contact, key, nut and grid checks](../build/turn_validation.json)

Run `python -m unittest discover -s tests`, then `python action_make_all.py`. After changing geometry or print profiles, repeat `python working_3mf.py --slice`. Run `python working_review.py` for file/hash checks and desktop/mobile browser review captures.

Public hardware identities were checked against oomp_hardware_bolt on 2026-12-09: M6 threaded rod, 1000 mm and 300 mm stock, and M6 hex nuts. The stock is cut to 400 mm and 250 mm in the example. The Bambu RSP001 mesh is vendored unchanged from the local OOMP 3D-printer catalogue; its current per-record public URL was unavailable, so documentation links the verified catalogue root and the included source. Source hashes and coordinate conversions are in `source_file/presentation/provenance.json`.

The images use production rail meshes restored from their print poses, soft OOBB-style lighting, yellow wheel hubs and explicit rods/end nuts. The car is an illustrative assembly. The Bambu reel source models its outer envelope with illustrative internal details. Thread appearance is schematic. No physical trial, minimum rolling radius or load capacity is claimed. Native STEP exports are disabled for current keyed rails.

Corner print files use permanent cross-path, two-step roof relief. Mesh probes verify the slots, transverse ribs, retained web and protected joins. The make-all toolpath stage reads G1/G2/G3 extrusion paths and checks early radial extrusion coverage for all four corners, then compares one against a smooth model built from the same recipe and printer profile. See [actual paths](qa/corner_bridge_comparison.png) and [toolpath report](qa/corner_bridge_toolpaths.json). These checks do not establish physical surface quality; validate that with a trial print. Nominal models retain the smooth groove.

No hosted viewer or MakerWorld listing has been published. The offline viewer contains the same eight pages as the PDF. The README links thumbnails to full-size renders; editable Blender scenes are in `scenes/`.

AI-generated CAD images and instructions. Errors possible.
