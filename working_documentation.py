"""Generate the project and part documentation from populate data and build manifests."""
import hashlib
import json
import os
import shutil
from pathlib import Path
import re
import sys
from datetime import datetime,timezone
from urllib.parse import unquote,urlsplit

import yaml
from working_track_docs import actions, kit_readme, build_notes
from PIL import Image

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'components/print_profiles'))
from print_project_readmes import render_part_print_summary
from working_navigation import leaf_path,relative,main as navigation

NOTICE='AI-generated CAD images and instructions. Errors possible.'
ORIGIN='This is an entirely AI-generated coding project. The source code is largely unreadable by humans, but usable generated files are included. It is published so others can use their own AI tools to understand, modify and regenerate the design.'
START='<!-- oobb-presentation:start -->'
END='<!-- oobb-presentation:end -->'


def write_generated(path,text,**kwargs):
    root=Path(kwargs.get('root',ROOT))
    existing=path.read_text(encoding='utf-8') if path.exists() else ''
    block=START+'\n'+text.rstrip()+'\n'+END+'\n'
    if START in existing and END in existing:
        a,b=existing.index(START),existing.index(END)+len(END)
        content=existing[:a]+block.rstrip()+existing[b:]
    else:
        if existing:
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            saved=root/'.archives/readme_before_docs'/stamp/path.relative_to(root)
            saved.parent.mkdir(parents=True,exist_ok=True)
            saved.write_text(existing,encoding='utf-8')
        content=block
    path.write_text(content,encoding='utf-8')


def collect(**kwargs):
    root=Path(kwargs.get('root',ROOT))
    ddict_records=[]
    for part_id in (root/'parts_source/catalogue.txt').read_text().splitlines():
        folder=root/'parts'/part_id
        part=yaml.safe_load((folder/'working.yaml').read_text(encoding='utf-8'))
        details=part['oobb_details']
        corner=details['oobb_type']=='corner_version_1'
        manifest=json.loads((folder/('corner_manifest.json' if corner else 'rail_manifest.json')).read_text())
        d=manifest['printable']
        if corner:
            label=f"R90 corner · {details['track_spacing']} mm · {details['mount_style'].replace('_',' ')}"
        elif details['oobb_type']=='rail_turn_up':
            from working_turn_publish import label as turn_label
            label=turn_label(d)
        else:
            family='End stop' if details['oobb_type']=='rail_end' else 'Straight rail'
            label=f"{family} · {details['width']} × {details['height']}"
            if details['width']==4: label+=f" · {details['track_spacing']} mm"
            if d['hole_centre_height']>7.5: label+=f" · {d['body_height']:g} mm depth"
        ddict_records.append({'id':part_id,'label':label,'part':part,'corner':corner,'dimensions':d,
            'navigation':leaf_path(part).as_posix(),
            'stl_sha256':hashlib.sha256((folder/'3dpr.stl').read_bytes()).hexdigest()})
    from working_track import design
    folder,kit=design()
    ddict_records.append(dict(id=folder.name,label=kit['display_name'],part=kit,corner=False,dimensions={},
                              navigation=leaf_path(kit).as_posix(),
                              stl_sha256=hashlib.sha256((folder/'3dpr.stl').read_bytes()).hexdigest()))
    return ddict_records


def kit_name():
    return json.loads((ROOT/'presentation/project.json').read_bytes())['kit_id']


def part_readme(record,folder):
    part=record['part']
    if part['oobb_type']=='rail_kit':
        return kit_readme(record,folder)
    d=record['dimensions']
    details=part['oobb_details']
    turn=details['oobb_type']=='rail_turn_up'
    canonical=ROOT/'parts'/record['id']
    def link(label,path): return f'[{label}]({relative(path,folder)})'
    def image(label,path): return '!'+link(label,path)
    render=canonical/('corner_presentation.png' if record['corner'] else 'rail_presentation.png')
    thumb=ROOT/'presentation/images/thumbnails'/f"{record['id']}.png"
    rows=[]
    rows.append(('Full OOMP ID',f"`{record['id']}`"))
    groove=(f"{d['groove_depth']:g} mm deep · R{d['groove_radius']:g} root · {d['groove_mouth']:g} mm mouth" if d.get('groove_enabled',True) else 'Solid flat top; no running groove')
    rows.append(('Groove / bore',groove+f" / Ø{d['hole_diameter_actual']:g} mm print clearance"))
    rows.append(('Rail height / bore axis',f"{d['body_height']:g} mm / {d['hole_centre_height']:g} mm from bottom"))
    rows.append(('Keys',f"Female at start, male at finish · R{d['corner_radius']:g} rounded-foot tongue · {d['key_depth']:g} mm projection · full-width open notch · {d['key_clearance_actual']:g} mm notch clearance"))
    if turn:
        rows.append(('Key position','Open notch at the foot of the horizontal inlet · tongue aligned with the raised outlet'))
    elif not record['corner']:
        rows.append(('Key position',f"Tongue bottom Z={d['key_bottom_height']:g} mm · notch Z={d['key_socket_floor']:g} to {d['key_socket_top_height']:g} mm · aligned to running groove"))
    if record['corner']:
        rows.append(('Groove spacing / radii',f"{d['track_spacing']:g} mm / R90 inner, R{d['radius_outer']:g} outer"))
        rows.append(('Mounting',details['mount_style'].replace('_',' ')+' · R7 added plates · 15 mm M6 grid'))
        rows.append(('Exposed edges',f"R{d['edge_radius']:g} upper/lower rounds; R{d['tab_corner_radius']:g} plate plan corners; mating faces square"))
        rows.append(('Nut pockets','Four outside-loading M6 pockets · front 15 mm behind join'))
        rows.append(('Rear nut bearing',f"Inner {d['join_total_length_inner']:g} mm / outer {d['join_total_length']:g} mm behind joins · {d['rear_bearing_depth']:g} mm rear pads"))
        rows.append(('Rod passages',f"Inner {d['socket_depth_inner']:g} mm / outer {d['socket_depth']:g} mm; through rear faces"))
        if d['groove_relief_enabled']:
            rows.append(('Trough print relief',f"Cross-path stepped recesses · {d['groove_relief_depth']:g} mm deep · {d['groove_relief_step_height']:g} mm first step · {d['groove_relief_pitch']:g} mm pitch · {d['groove_relief_land']:g} mm transverse ribs"))
            rows.append(('Protected join arcs',f"First/last {d['groove_relief_end_margin']:g} mm remain smooth; nut roofs unchanged"))
            rows.append(('Minimum rod web',f"{d['groove_relief_min_web']:g} mm conservative minimum under relief"))
        orientation='Track face down, as supplied. Inspect the groove bridges and key tongues after printing.'
        assembly='Slide four M6 nuts into the outside-loading corner pockets. Seat the adjacent straight rails on the underside keys, pass the rods through their bores and screw them into the captive nuts. Retain the free rod ends with nuts.'
        assembly+=f" Alternatively, pass longer rods through the corner and tighten nuts against the flat rear faces {d['join_total_length_inner']:g} mm behind inner joins or {d['join_total_length']:g} mm behind outer joins. Allow for nut thickness and rod protrusion. A mounting bolt cannot occupy a passage crossing an installed longitudinal rod."
    elif turn:
        seat=d['turn_bearing']
        limit=seat+d['turn_window']
        rows.append(('Rail arrangement',f"{d['width_mm']:g} mm overall · "+(f"{d['track_spacing']:g} mm between grooves" if d['width']==4 else "one flange")))
        rows.append(('Turn',f"{d['turn_angle']:g}° up · {d['turn_tangent']:g} mm of straight track at each end"))
        rows.append(('Reel fit',f"Ø{d['turn_diameter']:g} mm · {d['turn_tread']:g} mm tread · {d['turn_clearance']:g} mm added radial clearance · R{d['floor_radius']:.3f} groove floor"))
        rows.append(('Nut pockets',f"M6 · load from outside · {d['nut_depth']:g} mm deep starting {d['nut_front']:g} mm from each join"))
        rows.append(('Rear nut seats',f"Flat face {seat:g} mm in · {d['turn_window']:g} mm access window"))
        rows.append(('Side holes per rail',f"{len(d['side_m6'])} M6 and {len(d['side_m3'])} M3 on offset {d['pitch']:g} mm grids"))
        if d['beam_rows']:
            rows.append(('Base ties',f"{len(d['beam_rows'])} rounded plates with {len(d['beam_holes'])} M6 and {len(d['beam_m3'])} M3 holes in total"))
        rows.append(('Rounds',f"R{d['corner_radius']:g} heel and plate corners · R{d['edge_radius']:g} exposed plate edges"))
        orientation='Flat base on the bed, groove facing up. Check the access windows and nut pockets after printing.'
        assembly=(f"Seat the incoming tongue in the lower notch. Slide an M6 nut into the outside pocket and thread the approach rod into it. "
                  f"Alternatively, fit a nut through the side window against the flat face {seat:g} mm from the join. "
                  f"Allow for the nut and a little protrusion, keeping insertion below {limit:g} mm. "
                  f"To continue the track, fit another section to the raised tongue with a separate rod. "
                  f"The reel rests against the curve and can roll back. Trial-fit before relying on it as a stop.")
    else:
        rows.append(('Body / keyed length',f"{d['length_mm']:g} mm / {d['total_length_mm']:g} mm"))
        rows.append(('Width / track spacing',f"{d['width_mm']:g} mm / "+(f"{d['track_spacing']:g} mm between groove centres" if details['width']==4 else 'single rail')))
        relation='intersect the longitudinal bore' if d['cross_hole_centre_height']==d['hole_centre_height'] else 'perpendicular to, and below, the longitudinal bore'
        rows.append(('Side M6 holes per rail',f"{len(d['side_hole_rows'])} · Y = {d['side_hole_rows']} mm · Z = {d['cross_hole_centre_height']:g} mm · {relation}"))
        rows.append(('Connecting beam','One end only, at the female end' if details['width']==4 else 'None'))
        orientation='Female end down, with the male key at the top.'
        if details['width']==4: orientation+=' The joined end is on the bed; the opposite end is open.'
        assembly='Seat the male underside key in the next female pocket. Pass M6 threaded rod through each plain longitudinal bore. At a corner, screw the rod into its captive nut and fit a retaining nut at the free end.'
        if details['oobb_type']=='rail_end':
            assembly='Fit the stop at the end of a standard-height rail, seat the underside keys and secure it on the M6 threaded rod. The filled-in groove provides the wheel stop.'
        elif d['hole_centre_height']>7.5:
            assembly='The taller keys are raised 15 mm from their standard positions. Lift a standard-height rail, corner or stop by 15 mm to align its running groove, M6 passage and keys with this part. Either male/female mating direction is compatible. The lower cross-holes remain at Z=7.5 mm; the sole longitudinal passage remains at Z=22.5 mm.'
    table='| Property | Value |\n| --- | --- |\n'+'\n'.join(f'| {k} | {v} |' for k,v in rows)
    downloads=' · '.join(link(label,canonical/name) for label,name in (
        ('Printable STL','3dpr.stl'),('Print SCAD','3dpr.scad'),('Nominal STL','true.stl'),('Nominal SCAD','true.scad'),('Metadata','working.yaml'),('Key SVG','end_key.svg')))
    drawings=link('Mounting and joins SVG',canonical/('corner_plan.svg' if record['corner'] else 'rail_plan.svg'))
    if turn:
        drawings=link('Side section with reel and M6 joins',canonical/'rail_plan.svg')
        downloads+=' · '+link('Rounded-edge SCAD library',ROOT/'parts/scad_reference/oobb_rounded_rectangle_edges.scad')
        downloads+=' · '+link('Groove sweep SCAD library',ROOT/'parts/scad_reference/rail_turn_sweep.scad')
    if record['corner']:
        downloads+=' · '+link('Rounded-edge SCAD library',ROOT/'parts/scad_reference/oobb_rounded_rectangle_edges.scad')
        drawings+=' · '+link('Rear nut bearing SVG',canonical/'rear_bearing.svg')
    if record['corner'] and d['groove_relief_enabled']:
        drawings+=' · '+link('Cross-path trough section',canonical/'groove_relief.svg')
        orientation+=' The permanent two-step cross slots stay in the trough; no breakaway material is required. Transverse ribs retain the original running envelope between recesses.'
    metadata=(canonical/'working.yaml').read_text(encoding='utf-8').rstrip()
    return f'''# {record['label']}

{NOTICE}

{link('64 mm track kit and assembly guide',ROOT/'parts'/kit_name())} · {link('Build notes',canonical/'README_AI.md')}

## Summary

[{image('CAD views of this printable part',thumb)}]({relative(render,folder)})

Modular rail for M6 threaded-rod joins. {link('Canonical part folder',canonical)}/ · {link('Taxonomy navigation',ROOT/record['navigation'])}/ · {link('Project',ROOT/'README.md')}

## Details

{table}

{drawings}. Dimensions use the supplied printable mesh; nominal geometry has a Ø6 mm bore and {details['depth']:g} mm rail height. Groove depth is configurable in populate.

<details>
<summary>All original part metadata (YAML)</summary>

```yaml
{metadata}
```

</details>

## Parts

One connected printed piece. {downloads}

{render_part_print_summary(canonical,folder,ROOT)}

Teal PLA · 0.2 mm layers · 2 walls · 30% tri-hexagon infill · supports off. Print orientation: {orientation}

## Assembly

{assembly}

{link('Illustrated example guide',ROOT/'presentation/assembly-guide.pdf')} · {link('Offline page viewer',ROOT/'presentation/assembly_instructions.html')}. Trial-fit the rod, nut pockets and keys before a full run. Rolling and R90 cornering have not been physically tested.

Rebuild from the project root with `python action_make_all.py`. Edit the [part declaration]({relative(ROOT/'config/part_details'/record['id']/'working.yaml',folder)}) to change the inputs for `working_scad.get_{details['oobb_type']}`. Current outputs are SCAD/STL; native STEP exports are disabled for the keyed geometry.
'''


def root_readme(data,records):
    def values(items):
        text=[f'{value:g}' for value in items]
        return ', '.join(text[:-1])+' and '+text[-1] if len(text)>1 else text[0]
    ddict_standard=[]
    ddict_taller=[]
    for record in records:
        details=record['part']['oobb_details']
        if details['oobb_type']!='rail_length': continue
        if details.get('side_hole_layout')=='all': ddict_taller.append(record)
        elif details['width']==1: ddict_standard.append(record)
    ddict_standard.sort(key=lambda record:record['part']['oobb_details']['height'])
    lengths=values(record['part']['oobb_details']['height'] for record in ddict_standard)
    bodies=values(record['dimensions']['length_mm'] for record in ddict_standard)
    keyed_lengths=values(record['dimensions']['total_length_mm'] for record in ddict_standard)
    cross_counts=values(len(record['dimensions']['side_hole_rows']) for record in ddict_standard)
    key=ddict_standard[0]['dimensions']
    corner=next(record['dimensions'] for record in records if record['corner'])
    p='presentation/images'
    turn_rows=[]
    turn=next(record['dimensions'] for record in records if record['part']['oobb_details']['oobb_type']=='rail_turn_up')
    for record in records:
        if record['part']['oobb_details']['oobb_type']!='rail_turn_up': continue
        folder='parts/'+record['id']
        turn_rows.append(f"| [{record['label']}]({folder}/) | [Side view]({folder}/rail_plan.svg) | [3MF]({folder}/working.3mf) · [STL]({folder}/3dpr.stl) |")
    turn_table='\n'.join(turn_rows)
    def shot(name,alt): return f'[![{alt}]({p}/thumbnails/{name}.png)]({p}/{name}.png)'
    turn_views=' '.join(shot(name,f"Bambu reel in the {name.split('_')[-1]}° upturn") for name in data.get('turn_examples',{}))
    representative=next(x for x in records if x['id']==data['printed_parts'][0]['oomp_id'])
    part='parts/'+representative['id']
    index=yaml.safe_load((ROOT/'output/main/plates.yaml').read_text(encoding='utf-8'))
    plate_split=', '.join(str(len(item['plates'])) for item in index['files'])
    sliced=all(any(proof['file']==volume['file'] and proof['sha256']==volume['sha256'] for proof in index.get('slice_validation',[])) for volume in index['files'])
    slice_note='Every delivered 3MF has passed Bambu Studio slicing.' if sliced else 'Slicing results are recorded beside each file; repeat slicing after geometry changes.'
    hardware='| Hardware | Quantity | Preparation |\n| --- | --- | --- |\n'
    for item in data['hardware']:
        hardware+=f"| [{item['name']}]({item['url']}) | {item['quantity']} | {item['use']} |\n"
    catalogue=['| Design | Preview | Print |','| --- | --- | --- |']
    for record in records:
        name=record['id']
        catalogue.append(f"| [{record['label']}](parts/{name}/) | [<img src=\"{p}/thumbnails/{name}.png\" alt=\"{record['label']}\" width=\"135\">](parts/{name}/) | [3MF](parts/{name}/working.3mf) · [STL](parts/{name}/3dpr.stl) |")
    catalogue_table='\n'.join(catalogue)
    return f'''# {data['title']}

{data['description']}

{actions(ROOT)}

{ORIGIN}

{NOTICE}

## Summary

{shot('hero_reel','Bambu Lab RSP001 reel on a long 64 mm track with an R90 bend and M6 end nuts')}

The 64 mm example uses five straight sections before the R90 bend and three after it. The reel is the unchanged **Bambu Lab RSP001** model from the [OOMP 3D-printer catalogue](https://github.com/oomlout/oomp_three_d_printer_version_5), included here with [its source and provenance](source_file/presentation/). Both runs contain M6 threaded rods and retaining nuts at their free ends.

{shot('hero_car','Four-wheel OOBB car with yellow hubs on a longer 60 mm track with end nuts')}

The 60 mm example shows an OOBB plate car with four black O-ring tyres and yellow hubs on five straight sections. The car illustrates the running arrangement; it is not an additional printable part in this catalogue.

## Details

Straight rails come in lengths **{lengths}**: {bodies} mm body lengths. Choose a single 14 mm rail, or a paired section at **60 mm (`oobb`)** or **64 mm (`filament_reel`)** groove-centre spacing. Paired sections have one connecting beam at the female end. Standard-height tracks have {cross_counts} transverse M6 holes per rail respectively, on the internal rows.

**Taller tracks** are available in all {len(ddict_taller)} straight sizes. Their nominal depth is **34.5 mm** (34.75 mm printable), 15 mm above the original. The sole longitudinal M6 passage is at **22.5 mm** from the bottom. Cross-holes at **7.5 mm** cover **every 15 mm position**, including the first and last: {lengths} holes per rail respectively. There are no upper cross-holes or lower longitudinal passage. Standard-height tracks keep their existing hole pattern.

**Solid-topped end stops** have the same standard rail envelope, foot, M6 passage and keys, with the groove filled in to stop the wheel. They are one unit long, in width 1 and width 4 at both 60 and 64 mm spacing. Raise standard rails, corners or stops by 15 mm when joining taller rails so their running grooves, bores and keys line up.

The running groove is **6 mm deep**, with an R3.5 root and 12 mm mouth, for wheels using **6 mm O-ring cord**. The M6 passage centre is 7.5 mm from the bottom; the web above the bore is 3 mm. Shared OOBB print clearance gives a Ø6.5 mm bore and 19.75 mm rail height. Lower corners and added mounting plates use R7 rounds.

Both gauges have an **R90 inner-radius 90° corner**, with either a full 10 × 10 OOBB plate or mounting tabs and internal braces. Tab M6 holes follow the 15 mm grid. Four outside-loading nut pockets start **15 mm behind the join faces**; their inner/outer rod passages run {corner['socket_depth_inner']:g}/{corner['socket_depth']:g} mm through flat rear nut faces {corner['join_total_length_inner']:g}/{corner['join_total_length']:g} mm behind the joins. Inner straight blocks are {corner['join_length_inner']:g} mm and outer blocks {corner['join_length']:g} mm, each with a {corner['rear_bearing_depth']:g} mm rear pad. Exposed block and plate edges have R{corner['edge_radius']:g} upper/lower rounding; plate plan corners use R{corner['tab_corner_radius']:g}. Rail mating planes remain square. The blocks reach the rail lips for face-down printing. Rear nuts can clamp against these faces as an alternative to the captive pockets; cut rods long enough to reach the rear faces and allow for the nut thickness. Selected mounting holes remain on their original grid, but a vertical bolt cannot share a crossing with an installed longitudinal rod. The illustrated 400/250 mm rods use the captive pockets.

The corner **print models** include permanent **cross-path stepped relief** in the inverted trough. Repeated transverse ribs remain at 3 mm pitch, with 1.2 mm lands. A broad 4.8 × 1.8 mm recess closes at the first 0.2 mm step; a narrower 0.8 × 1.4 mm recess closes at 0.4 mm total depth. The openings change the short-span direction between steps. The first/last 30 mm of each arc remain smooth over the joins and nut pockets. Nominal `true` models retain the original groove. Each make-all run checks the actual Bambu extrusion directions against a smooth reference. [Toolpath comparison](presentation/qa/corner_bridge_comparison.png) · [Detailed checks](presentation/qa/corner_bridge_toolpaths.json) · [Reusable design and research notes](PRINTING_CROSS_PATH_RELIEF.md). Physical surface quality and running still require a trial print. Each corner includes `groove_relief.svg`; tune the `groove_relief_*` defaults or disable `corner_groove_relief` in populate.

All rails share female/male keys aligned to the running groove, with an R{key['corner_radius']:g} rounded-foot tongue projecting {key['key_depth']:g} mm into a matching full-width, open notch. Printable notch depth is {key['key_socket_depth']:g} mm, including {key['key_clearance_actual']:g} mm clearance. Taller rails translate the complete key interface up 15 mm: the tongue starts 15 mm above their bottom and the notch spans Z=14.8–18.2 mm at the front. This raised notch opens to both sides; material below it is retained. The keyed lengths are {keyed_lengths} mm; mounting-grid positions are unchanged. Use matching regenerated notches with the rounded-foot tongues. Straight sections print female/joined end down; corners print track-face-down.

The reel is shown on the straight approach. Smooth R90 cornering of a rigid reel, physical fits and load capacity remain to be tested.

{shot('printed_details','Printed pieces for the 64 mm example track')}

Design brief: **Martin McDoozle**. CAD foundations, palette and presentation guidance: [OOBB by oomlout](https://github.com/oomlout/oomlout_oobb_version_5). Reel: OOMP `three_d_printer_filament_empty_bambu_lab_rsp001`; its source uses the Bambu envelope with illustrative internal details. Car deck: [OOBB 3 × 5 plate](https://github.com/oomlout/oomlout_oobb_part_plate_version_5/tree/main/parts/oobb_part_plate_basic_3_width_5_height_3_depth/). [Asset credits and hashes](source_file/presentation/provenance.json).

## Parts

[**Browse the printable rail catalogue**](navigation_oobb/oopp/part/wheel/rail/threaded_rod/). {len(records)-1} components and one complete track kit. Each has its own taxonomy folder and printer project.

{catalogue_table}

### Upward turns for the Bambu Lab reel

{turn_views}

The groove rises to cradle a Ø{turn['turn_diameter']:g} mm reel. Its {turn['turn_tread']:g} mm tread bears on both sides of the groove, giving a {turn['floor_radius']-turn['tread_lift']:g} mm contact radius with a {turn['floor_radius']:.3f} mm floor radius. Choose the paired rails for a complete reel or one rail per flange for a custom mount. The reel can roll back. The upper end accepts another track section.

| Upturn | Reel fit and joins | Print |
| --- | --- | --- |
{turn_table}

Print flat base down. Both ends have {turn['turn_tangent']:g} mm of straight track. Each takes a separate M6 rod with a side-loaded captive nut {turn['nut_front']:g} mm inside, or a nut against the flat seat {turn['turn_bearing']:g} mm inside. Keep insertion below {turn['turn_bearing']+turn['turn_window']:g} mm. Tune `turn_angle`, `turn_diameter`, `turn_tread` and `turn_clearance` in the [part declarations](config/part_details/) for other rolling surfaces. The generator checks that the rear nut windows fit.

### Example track

[![Paired straight rail, length 5]({p}/thumbnails/{representative['id']}.png)]({part}/)

For the pictured **64 mm example**, print **eight [length-5 paired straights]({part}/)** and **one [tabbed R90 corner](parts/{data['printed_parts'][1]['oomp_id']}/)**. The [complete plate](parts/{data['kit_id']}/working.3mf) includes all nine pieces.

{hardware}

Hardware links point to **[oomp_hardware_bolt](https://github.com/oomlout/oomp_hardware_bolt_version_5)**. [Complete example BOM (CSV)](presentation/parts.csv) · [Illustrated Parts sheet](presentation/pages/page-3.png).

## 3D Print

[**Open the printer-project catalogue**](output/main/). All {len(records)} designs have individual `working.3mf` files; the combined catalogue has **{len(index['files'])} files with {plate_split} plates**. The component plates contain one piece each. The kit plate contains nine selectable pieces. Print the kit once for the pictured track.

Bambu Lab P1S · 0.4 mm nozzle · teal PLA · 0.2 mm layers · 2 walls · 30% tri-hexagon infill · supports off. The supplied STL orientation is retained. {slice_note} Inspect bridge quality and trial-fit the rod, nut pockets and keys.

[Plate/source/slicing records](output/main/plates.yaml) · [MakerWorld draft metadata](output/main/makerworld.yaml). Individual STL, SCAD, SVG and 3MF files are published in the part folders. Native STEP exports are currently disabled for the keyed geometry; prior native exports are historical.

Run the full build from the repository root.

```powershell
python action_make_all.py --slice
```

Edit the [part declarations](config/part_details/), then rebuild through `working_oomp` → `working_scad` / `working_svg` → print projects → renders → documentation and taxonomy navigation. Dimensions, example quantities and render-run lengths are source-controlled inputs. Blender renders are cached by input hashes; editable scenes are in `presentation/scenes/`.

To repeat printer slicing after changing geometry or profiles, run `python working_3mf.py --slice`. [Build dependencies and stages](presentation/BUILDING.md) · [Digital validation and review](presentation/QA.md).

## Assembly

Build the pictured 64 mm track using the illustrated example guide.

| Layout and files | Browser guide | Printable PDF |
| --- | --- | --- |
| [64 mm straight-and-bend example](presentation/) | [Offline page viewer](presentation/assembly_instructions.html) | [12-page guide](presentation/assembly-guide.pdf) |
'''


def validate(records):
    errors=[]
    readmes=[ROOT/'README.md',ROOT/'presentation/README.md']+[ROOT/'parts'/r['id']/'README.md' for r in records]
    readmes.extend((ROOT/'navigation_oobb').rglob('README.md'))
    readmes.append(ROOT/'presentation/QA.md')
    readmes.extend(ROOT.glob('parts/*/part_*/README.md'))
    readmes.extend(ROOT.glob('parts/*/README_AI.md'))
    readmes.append(ROOT/'README_AI.md')
    checked=0
    for path in readmes:
        text=path.read_text(encoding='utf-8')
        # YAML is shown verbatim and may contain historic URLs; only prose links are checked.
        text=re.sub(r'```.*?```','',text,flags=re.S)
        for target in re.findall(r'\]\(([^)]+)\)',text):
            if urlsplit(target).scheme or target.startswith('#'): continue
            target=unquote(target.split('#')[0])
            if not (path.parent/target).exists(): errors.append(f'{path.relative_to(ROOT)}: {target}')
            checked+=1
    for record in records:
        canonical=ROOT/'parts'/record['id']/'3dpr.stl'
        copy=ROOT/record['navigation']/'3dpr.stl'
        if canonical.read_bytes()!=copy.read_bytes(): errors.append('Different navigation mesh '+record['id'])
    for path in (ROOT/'presentation/images/thumbnails').glob('*.png'):
        with Image.open(path) as im:
            if max(im.size)>480: errors.append('Oversize thumbnail '+path.name)
    report={'status':'PASS' if not errors else 'FAIL','canonical_parts':len(records),
        'readmes_checked':len(readmes),'local_links_checked':checked,'navigation_hashes_match':not errors,'errors':errors}
    (ROOT/'presentation/qa/catalogue_validation.json').write_text(json.dumps(report,indent=2))
    if errors: raise ValueError(errors)
    return report


def main(**kwargs):
    root=Path(kwargs.get('root',ROOT))
    data=json.loads((root/'presentation/project.json').read_text(encoding='utf-8'))
    listing=yaml.safe_load((root/'output/main/plates.yaml').read_text(encoding='utf-8'))['makerworld']
    listing.update(status='Draft - not published',description=data['description'],
        tags=['OOBB','rail','M6','threaded rod','filament reel'],
        credits='Design brief: Martin McDoozle. OOBB and OOMP foundations: oomlout.',
        notes='The reel and car are illustration assets, excluded from the print catalogue. Physical fits and rolling remain untested.')
    (root/'output/main/makerworld.yaml').write_text(yaml.safe_dump(listing,sort_keys=False,allow_unicode=True),encoding='utf-8')
    step_text=[]
    for index,step in enumerate(data['steps'],1):
        step_text.append(f"{index}. {step['action']}\n\n   [![Step {index}](images/thumbnails/{step['image']}.png)](images/{step['image']}.png)")
    example=f'''# 64 mm straight-and-bend example

{actions(root/'presentation')}

{NOTICE}

## Summary

[![Track with Bambu Lab RSP001 reel](images/thumbnails/hero_reel.png)](images/hero_reel.png)

Eight length-5 paired straights and one tabbed R90 corner form the pictured track. The unchanged OOMP reel mesh is a scene reference and is excluded from the track BOM. [Project README](../README.md).

## Details

64 mm between groove centres. Five 74 mm body-length sections form the approach; three form the exit. Four rods join the runs to the corner's captive M6 nuts. Underside keys align the joins. Four more nuts retain the free ends.

The reel is on the straight approach. Cornering, physical fit and load capacity remain untested. The supplied orientations are female/joined end down for straights, track-face-down for corners.

## Parts

[Complete BOM (CSV)](parts.csv) · [Illustrated Parts sheet](pages/page-3.png) · [Printable catalogue](../navigation_oobb/oopp/part/wheel/rail/threaded_rod/) · [Printer projects](../output/main/).

## Assembly

[Offline page viewer](assembly_instructions.html) · [Printable 12-page PDF](assembly-guide.pdf) · [Page overview](contact_sheet.png).

'''+ '\n\n'.join(step_text)+'\n'
    write_generated(root/'presentation/README.md',example,root=root)
    for stem in ('rail','key_alignment','corner','turn'):
        report=stem+'_validation.json'
        source=root/'build'/report
        if source.is_file():
            shutil.copyfile(source,root/'presentation/qa'/report)
    catalogue_count=len(data['part_ids'])+1
    (root/'presentation/QA.md').write_text(f'''# Digital validation and review

The catalogue contains {catalogue_count} printable designs. The illustrated 64 mm example uses eight paired straight pieces and one tabbed R90 corner, with four M6 rods and eight nuts. Four nuts are captive in the corner; four retain the free ends.

- [Scene inventory and contact positions](qa/scene_validation.json)
- [Guide page order, text bounds and BOM totals](qa/guide_validation.json)
- [README targets, thumbnails and taxonomy STL hashes](qa/catalogue_validation.json)
- [Presentation package consistency](qa/validation.json)
- [Public OOMP hardware identities](qa/hardware_sources.json)
- [Desktop/mobile review and delivered-file hashes](qa/delivery_review.json)
- [Printer profiles, production source hashes and per-file slicing results](../output/main/plates.yaml)
- [Nominal and printable straight mesh probes](qa/rail_validation.json)
- [Mixed-height key mating checks in both directions](qa/key_alignment_validation.json)
- [Nominal and printable corner mesh probes](qa/corner_validation.json)
- [Upturn reel contact, key, nut and grid checks](qa/turn_validation.json)

Run `python -m unittest discover -s tests`, then `python action_make_all.py`. After changing geometry or print profiles, repeat `python working_3mf.py --slice`. Run `python working_review.py` for file/hash checks and desktop/mobile browser review captures.

Public hardware identities were checked against oomp_hardware_bolt on 2026-12-09: M6 threaded rod, 1000 mm and 300 mm stock, and M6 hex nuts. The stock is cut to 400 mm and 250 mm in the example. The Bambu RSP001 mesh is vendored unchanged from the local OOMP 3D-printer catalogue; its current per-record public URL was unavailable, so documentation links the verified catalogue root and the included source. Source hashes and coordinate conversions are in `source_file/presentation/provenance.json`.

The images use production rail meshes restored from their print poses, soft OOBB-style lighting, yellow wheel hubs and explicit rods/end nuts. The car is an illustrative assembly. The Bambu reel source models its outer envelope with illustrative internal details. Thread appearance is schematic. No physical trial, minimum rolling radius or load capacity is claimed. Native STEP exports are disabled for current keyed rails.

Corner print files use permanent cross-path, two-step roof relief. Mesh probes verify the slots, transverse ribs, retained web and protected joins. The make-all toolpath stage reads G1/G2/G3 extrusion paths and checks early radial extrusion coverage for all four corners, then compares one against a smooth model built from the same recipe and printer profile. See [actual paths](qa/corner_bridge_comparison.png) and [toolpath report](qa/corner_bridge_toolpaths.json). These checks do not establish physical surface quality; validate that with a trial print. Nominal models retain the smooth groove.

The hosted and offline viewers contain the same 12 pages as the PDF. The MakerWorld listing remains a draft. The README links thumbnails to full-size renders; editable Blender scenes are in `scenes/`.

AI-generated CAD images and instructions. Errors possible.
''',encoding='utf-8')
    records=collect(root=root)
    build_notes(root)
    for record in records:
        folder=root/'parts'/record['id']
        build_notes(folder,record)
        write_generated(folder/'README.md',part_readme(record,folder),root=root)
    navigation(root=root,records=records,render_leaf=part_readme)
    ddict_catalogue=[]
    for record in records:
        ddict_catalogue.append({k:v for k,v in record.items() if k not in ('part','dimensions')})
    (root/'presentation/catalogue.json').write_text(json.dumps(ddict_catalogue,indent=2),encoding='utf-8')
    write_generated(root/'README.md',root_readme(data,records),root=root)
    validate(records)
    sys.path.insert(0,str(root/'presentation/scripts/lib'))
    from validate_presentation import validate as validate_presentation
    report=validate_presentation(root)
    if report['errors']: raise ValueError(report['errors'])


if __name__=='__main__': main()
