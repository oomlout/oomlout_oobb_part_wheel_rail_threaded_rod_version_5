"""Generate the project and part documentation from populate data and build manifests."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from datetime import datetime,timezone
from urllib.parse import unquote,urlsplit

import yaml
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
        else:
            family='End stop' if details['oobb_type']=='rail_end' else 'Straight rail'
            label=f"{family} · {details['width']} × {details['height']}"
            if details['width']==4: label+=f" · {details['track_spacing']} mm"
            if d['hole_centre_height']>7.5: label+=f" · {d['body_height']:g} mm depth"
        ddict_records.append({'id':part_id,'label':label,'part':part,'corner':corner,'dimensions':d,
            'navigation':leaf_path(part).as_posix(),
            'stl_sha256':hashlib.sha256((folder/'3dpr.stl').read_bytes()).hexdigest()})
    return ddict_records


def part_readme(record,folder):
    part=record['part']
    d=record['dimensions']
    details=part['oobb_details']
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
    rows.append(('Keys','Female at start, male at finish · 2 mm projection · 0.2 mm pocket clearance'))
    if not record['corner']:
        rows.append(('Key position',f"Tongue bottom Z={d['key_bottom_height']:g} mm · pocket Z={d['key_socket_floor']:g} to {d['key_socket_top_height']:g} mm · aligned to running groove"))
    if record['corner']:
        rows.append(('Groove spacing / radii',f"{d['track_spacing']:g} mm / R90 inner, R{d['radius_outer']:g} outer"))
        rows.append(('Mounting',details['mount_style'].replace('_',' ')+' · R7 added plates · 15 mm M6 grid'))
        rows.append(('Nut pockets','Four outside-loading M6 pockets · front 15 mm behind join · 30 mm bosses'))
        rows.append(('Rod passages','60 mm through-clearance beyond the nuts'))
        orientation='Track face down, as supplied. Inspect the groove bridges and key tongues after printing.'
        assembly='Slide four M6 nuts into the outside-loading corner pockets. Seat the adjacent straight rails on the underside keys, pass the rods through their bores and screw them into the captive nuts. Retain the free rod ends with nuts.'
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
    metadata=(canonical/'working.yaml').read_text(encoding='utf-8').rstrip()
    return f'''# {record['label']}

{NOTICE}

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

Rebuild from the project root with `python action_make_all.py`. Declarations: `working_oomp_populate.py`; geometry: `working_scad.get_{details['oobb_type']}`. Current outputs are SCAD/STL; native STEP exports are disabled for the keyed geometry.
'''


def root_readme(data,records):
    p='presentation/images'
    def shot(name,alt): return f'[![{alt}]({p}/thumbnails/{name}.png)]({p}/{name}.png)'
    representative=next(x for x in records if x['id']==data['printed_parts'][0]['oomp_id'])
    part='parts/'+representative['id']
    index=yaml.safe_load((ROOT/'output/main/plates.yaml').read_text(encoding='utf-8'))
    plate_split=', '.join(str(len(item['plates'])) for item in index['files'])
    sliced=all(any(proof['file']==volume['file'] and proof['sha256']==volume['sha256'] for proof in index.get('slice_validation',[])) for volume in index['files'])
    slice_note='Every delivered 3MF has passed Bambu Studio slicing.' if sliced else 'Slicing results are recorded beside each file; repeat slicing after geometry changes.'
    hardware='| Hardware | Quantity | Preparation |\n| --- | --- | --- |\n'
    for item in data['hardware']:
        hardware+=f"| [{item['name']}]({item['url']}) | {item['quantity']} | {item['use']} |\n"
    return f'''# {data['title']}

{data['description']}

{ORIGIN}

{NOTICE}

## Summary

{shot('hero_reel','Bambu Lab RSP001 reel on a long 64 mm track with an R90 bend and M6 end nuts')}

The 64 mm example uses five straight sections before the R90 bend and three after it. The reel is the unchanged **Bambu Lab RSP001** model from the [OOMP 3D-printer catalogue](https://github.com/oomlout/oomp_three_d_printer_version_5), included here with [its source and provenance](source_file/presentation/). Both runs contain M6 threaded rods and retaining nuts at their free ends.

{shot('hero_car','Four-wheel OOBB car with yellow hubs on a longer 60 mm track with end nuts')}

The 60 mm example shows an OOBB plate car with four black O-ring tyres and yellow hubs on five straight sections. The car illustrates the running arrangement; it is not an additional printable part in this catalogue.

## Details

Straight rails come in lengths **1, 3 and 5**: 14, 44 and 74 mm body lengths. Choose a single 14 mm rail, or a paired section at **60 mm (`oobb`)** or **64 mm (`filament_reel`)** groove-centre spacing. Paired sections have one connecting beam at the female end. Lengths 3 and 5 have one and three transverse M6 holes per rail.

**Taller tracks** are available in all nine straight sizes. Their nominal depth is **34.5 mm** (34.75 mm printable), 15 mm above the original. The sole longitudinal M6 passage is at **22.5 mm** from the bottom. Cross-holes at **7.5 mm** cover **every 15 mm position**, including the first and last: 1, 3 or 5 per rail. There are no upper cross-holes or lower longitudinal passage. Standard-height tracks keep their existing hole pattern.

**Solid-topped end stops** have the same standard rail envelope, foot, M6 passage and keys, with the groove filled in to stop the wheel. They are one unit long, in width 1 and width 4 at both 60 and 64 mm spacing. Raise standard rails, corners or stops by 15 mm when joining taller rails so their running grooves, bores and keys line up.

The running groove is **6 mm deep**, with an R3.5 root and 12 mm mouth, for wheels using **6 mm O-ring cord**. The M6 passage centre is 7.5 mm from the bottom; the web above the bore is 3 mm. Shared OOBB print clearance gives a Ø6.5 mm bore and 19.75 mm rail height. Lower corners and added mounting plates use R7 rounds.

Both gauges have an **R90 inner-radius 90° corner**, with either a full 10 × 10 OOBB plate or mounting tabs and internal braces. Tab M6 holes follow the 15 mm grid. Four outside-loading nut pockets start **15 mm behind the join faces**; their 60 mm rod-clearance passages continue beyond the nuts.

All rails share female/male keys aligned to the running groove, with 2 mm projection and 0.2 mm print-pocket allowance. Taller rails translate the complete key interface up 15 mm: the tongue starts 16 mm above their bottom and the pocket spans Z=15–18.2 mm. Material below the raised pocket is retained. The keyed lengths are 16, 46 and 76 mm; mounting-grid positions are unchanged. Straight sections print female/joined end down; corners print track-face-down.

The reel is shown on the straight approach. Smooth R90 cornering of a rigid reel, physical fits and load capacity remain to be tested.

{shot('printed_details','Printed pieces for the 64 mm example track')}

Design brief: **Martin McDoozle**. CAD foundations, palette and presentation guidance: [OOBB by oomlout](https://github.com/oomlout/oomlout_oobb_version_5). Reel: OOMP `three_d_printer_filament_empty_bambu_lab_rsp001`; its source uses the Bambu envelope with illustrative internal details. Car deck: [OOBB 3 × 5 plate](https://github.com/oomlout/oomlout_oobb_part_plate_version_5/tree/main/parts/oobb_part_plate_basic_3_width_5_height_3_depth/). [Asset credits and hashes](source_file/presentation/provenance.json).

## Parts

[**Browse the printable rail catalogue**](navigation_oobb/oopp/part/wheel/rail/threaded_rod/). {len(records)} designs, each with its full taxonomy ID, printable and nominal files, drawings, metadata and its own printer project.

[![Paired straight rail, length 5]({p}/thumbnails/{representative['id']}.png)]({part}/)

For the pictured **64 mm example**, print **eight [length-5 paired straights]({part}/)** and **one [tabbed R90 corner](parts/{data['printed_parts'][1]['oomp_id']}/)**. These are existing printable designs repeated into longer runs.

{hardware}

Hardware links point to **[oomp_hardware_bolt](https://github.com/oomlout/oomp_hardware_bolt_version_5)**. [Complete example BOM (CSV)](presentation/parts.csv) · [Illustrated Parts sheet](presentation/pages/page-3.png).

## 3D Print

[**Open the printer-project catalogue**](output/main/). All {len(records)} designs have individual `working.3mf` files; the combined catalogue has **{len(index['files'])} files with {plate_split} plates**. Each plate contains one selectable physical printed piece; print the example quantities above separately.

Bambu Lab P1S · 0.4 mm nozzle · teal PLA · 0.2 mm layers · 2 walls · 30% tri-hexagon infill · supports off. The supplied STL orientation is retained. {slice_note} Inspect bridge quality and trial-fit the rod, nut pockets and keys.

[Plate/source/slicing records](output/main/plates.yaml) · [MakerWorld draft metadata](output/main/makerworld.yaml). Individual STL, SCAD, SVG and 3MF files are published in the part folders. Native STEP exports are currently disabled for the keyed geometry; prior native exports are historical.

Rebuild everything with:

```powershell
python action_make_all.py
```

Edit `working_oomp_populate.py` declarations, then rebuild through `working_oomp` → `working_scad` / `working_svg` → print projects → renders → documentation and taxonomy navigation. Dimensions, example quantities and render-run lengths are source-controlled inputs. Blender renders are cached by input hashes; editable scenes are in `presentation/scenes/`.

To repeat printer slicing after changing geometry or profiles, run `python working_3mf.py --slice`. [Build dependencies and stages](presentation/BUILDING.md) · [Digital validation and review](presentation/QA.md).

## Assembly

Build the pictured 64 mm track using the illustrated example guide.

| Layout and files | Browser guide | Printable PDF |
| --- | --- | --- |
| [64 mm straight-and-bend example](presentation/) | [Offline page viewer](presentation/assembly_instructions.html) | [Eight-page guide](presentation/assembly-guide.pdf) |
'''


def validate(records):
    errors=[]
    readmes=[ROOT/'README.md',ROOT/'presentation/README.md']+[ROOT/'parts'/r['id']/'README.md' for r in records]
    readmes.extend((ROOT/'navigation_oobb').rglob('README.md'))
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

[Offline page viewer](assembly_instructions.html) · [Printable eight-page PDF](assembly-guide.pdf) · [Page overview](contact_sheet.png).

'''+ '\n\n'.join(step_text)+'\n'
    write_generated(root/'presentation/README.md',example,root=root)
    catalogue_count=len(data['part_ids'])
    (root/'presentation/QA.md').write_text(f'''# Digital validation and review

The catalogue contains {catalogue_count} printable designs. The illustrated 64 mm example uses eight paired straight pieces and one tabbed R90 corner, with four M6 rods and eight nuts. Four nuts are captive in the corner; four retain the free ends.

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

Run `python -m unittest discover -s tests`, then `python action_make_all.py`. After changing geometry or print profiles, repeat `python working_3mf.py --slice`. Run `python working_review.py` for file/hash checks and desktop/mobile browser review captures.

Public hardware identities were checked against oomp_hardware_bolt on 2026-12-09: M6 threaded rod, 1000 mm and 300 mm stock, and M6 hex nuts. The stock is cut to 400 mm and 250 mm in the example. The Bambu RSP001 mesh is vendored unchanged from the local OOMP 3D-printer catalogue; its current per-record public URL was unavailable, so documentation links the verified catalogue root and the included source. Source hashes and coordinate conversions are in `source_file/presentation/provenance.json`.

The images use production rail meshes restored from their print poses, soft OOBB-style lighting, yellow wheel hubs and explicit rods/end nuts. The car is an illustrative assembly. The Bambu reel source models its outer envelope with illustrative internal details. Thread appearance is schematic. No physical trial, minimum rolling radius or load capacity is claimed. Native STEP exports are disabled for current keyed rails.

No hosted viewer or MakerWorld listing has been published. The offline viewer contains the same eight pages as the PDF. The README links thumbnails to full-size renders; editable Blender scenes are in `scenes/`.

AI-generated CAD images and instructions. Errors possible.
''',encoding='utf-8')
    records=collect(root=root)
    for record in records:
        folder=root/'parts'/record['id']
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
