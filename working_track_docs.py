"""Publish the build links and indexed inventory beside each track."""
import json

from working_navigation import relative
from working_track import ROOT, SITE, design


def actions(folder):
    canonical, _ = design()
    viewer = 'assembly/assembly_instructions.html'
    targets = (
        ('Complete kit', ''), ('Print all nine pieces', 'working.3mf'),
        ('Assembly PDF', 'assembly/assembly_instructions.pdf'), ('Offline guide', viewer),
        ('Cutting PDF', 'cutting.pdf'), ('Cut list CSV', 'cut_list.csv'))
    links = [f"[Open assembly guide]({SITE}parts/{canonical.name}/{viewer})"]
    for title, filename in targets:
        links.append(f"[{title}]({relative(canonical/filename,folder)}/)" if not filename
                     else f"[{title}]({relative(canonical/filename,folder)})")
    return ' · '.join(links)


def kit_readme(record, folder):
    from print_project_readmes import render_part_print_summary
    canonical, _ = design()
    manifest = json.loads((canonical/'assembly/assembly_manifest.json').read_bytes())
    parts = manifest['summary_inventory']
    images = ROOT/'presentation/images'

    def link(label, path):
        return f"[{label}]({relative(path, folder)})"

    def photo(label, name):
        return link('!'+link(label, images/'thumbnails'/name), images/name)

    lines = [f"# {record['label']}", actions(folder),
             photo('Assembled 64 mm track','hero_reel.png'),
             "Print the complete plate once. The five approach sections and three exit sections are identical. "
             "Use the numbered folders to print replacements. The reel is shown for scale.",
             render_part_print_summary(canonical,folder,ROOT),
             ' · '.join(link(label,canonical/file) for label,file in (
                 ('Plate STL','3dpr.stl'),('Plate OpenSCAD','3dpr.scad'),('Parts CSV','assembly/parts.csv'),
                 ('Assembly records','assembly/assembly_manifest.json'),('Piece codes','pieces.json'),
                 ('Build notes','README_AI.md'))),
             "## Printed parts",
             "Print the straights with their joined ends down and the corner with its track face down. "
             "Use the part names for direct file links. Short codes depend on the external oom.lt directory."]
    table = ['| Piece | Short code | Files |','| --- | --- | --- |']
    for item in parts['printed']:
        leaf = canonical/f"part_{item['index']}"
        label = f"{item['index']}. {item['name']}"
        table.append(f"| {link(label,leaf)} | [{item['md5_6_alpha']}]({item['short_url']}) | "
                     f"{link('STL',leaf/'3dpr.stl')} · {link('SCAD',leaf/'3dpr.scad')} · {link('Preview',leaf/'3dpr.png')} |")
    lines.extend(['\n'.join(table), '## Hardware and cuts'])
    for item in parts['hardware']:
        lines.append(f"- {item['quantity']} × [{item['name']}]({item['url']}). {item['use']}")
    cuts=[]
    for row in manifest['cut_list']:
        name = row['piece']
        cuts.append(link(f"{name} · {row['finished_length_mm']} mm",canonical/(name+'.svg')))
    lines.extend(['Full-size side views in SVG   ' + ' · '.join(cuts),
                  "Measure from a square end and deburr each cut. Leave 6 mm for the retaining nut at each free end.",
                  "## Assembly"])
    for number,(step,added) in enumerate(zip(manifest['steps'],manifest['step_inventory'],strict=True),1):
        lines.append(f"### Step {number}\n\n{step['action']}")
        links=[]
        for item in parts['printed']+parts['hardware']:
            if item['ref'] not in added:
                continue
            name=item['name']
            if 'index' in item:
                entry=link(name,canonical/f"part_{item['index']}")
            else:
                entry=f"{added[item['ref']]} × [{name}]({item['identity_source']})"
            links.append(f"{entry} ([{item['md5_6_alpha']}]({item['short_url']}))")
        if links:
            lines.append(' · '.join(links))
        lines.append(photo('Assembly step '+str(number),step['image']+'.png'))
    lines.extend(['Check that all the keys sit flush. Test rolling on the straight first. '
                  'Cornering, fit and load capacity still need a physical trial.',
                  link('Project catalogue',ROOT/'README.md'), 'AI-generated CAD images and instructions. Errors possible.'])
    return '\n\n'.join(lines)


def build_notes(folder, record=None):
    source = ROOT/'config/part_details'
    if record:
        source = source/record['id']/'working.yaml'
    text = f"""# Rebuilding the wheel rail

Start with the [editable declarations]({relative(source,folder)}) and the [environment notes]({relative(ROOT/'presentation/BUILDING.md',folder)}).
Run `python action_make_all.py --slice` at the repository root for the complete catalogue, then `python working_review.py` to check delivery.
For an individual print project, use `python working_3mf.py --filter {record['id'] if record else 'track_kit'} --slice` after the source meshes exist.

`working_oomp_populate.py` resolves the declarations and writes source metadata. `working_oomp.py` materialises the taxonomy folders.
The SCAD and SVG stages produce the geometry and drawings. `working_mesh.py` checks both recipe and output hashes.
The action stage verifies the meshes, builds printer projects, checks toolpaths and renders the guide and catalogue.

`working_track.py` packs eight length-5 straights and one tabbed corner. Preserve existing piece numbers when editing the kit.
`working_cut.py` checks rod engagement against the corner manifest before publishing the cut list.
Regenerate the complete catalogue after changing any component used by the kit.
"""
    (folder/'README_AI.md').write_text(text,encoding='utf8')
