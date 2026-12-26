"""Render the project examples and publish images, thumbnails and a build guide."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parent
JOBS=('hero_reel','hero_car','printed_details','step_1_prepare','step_2_nuts','step_3_join','step_4_finished',
      'part_rail','part_corner','part_rod1000','part_rod300','part_nut')


def input_key(**kwargs):
    root=Path(kwargs.get('root',ROOT))
    paths=[root/'presentation/project.json',root/'presentation/scripts/render_project.py']
    data=json.loads(paths[0].read_text(encoding='utf-8'))
    for part_id in data['part_ids']:
        paths.append(root/'parts'/part_id/'3dpr.stl')
    paths.extend(sorted((root/'source_file/presentation').glob('*.stl')))
    result=hashlib.sha256()
    for path in paths:
        if path.is_file():
            result.update(path.relative_to(root).as_posix().encode())
            result.update(path.read_bytes())
    return result.hexdigest()


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size)


def publish_images(**kwargs):
    root=Path(kwargs.get('root',ROOT))
    data=json.loads((root/'presentation/project.json').read_text(encoding='utf8'))
    turns=data.get('turn_examples',{})
    directory=root/'presentation/images'
    thumbs=directory/'thumbnails'
    thumbs.mkdir(parents=True,exist_ok=True)
    labels={'hero_reel':'Bambu Lab RSP001 reel on the 64 mm track and R90 bend',
        'hero_car':'Four-wheel OOBB car on the 60 mm rail',
        'printed_details':'The example track - printed parts only',
        'step_1_prepare':'1. Prepare the printed pieces and rods',
        'step_2_nuts':'2. Seat the four captive M6 nuts',
        'step_3_join':'3. Join the keyed track and insert the rods',
        'step_4_finished':'4. Fit the retaining nuts and check the track'}
    for name in turns:
        labels[name]=f"Bambu Lab RSP001 on the {name.split('_')[-1]}° upturn · 64 mm rail spacing"
    for name,label in labels.items():
        with Image.open(root/'presentation/raw'/f'{name}.png') as source:
            source=source.convert('RGBA')
            canvas=Image.new('RGB',(source.width,source.height+108),'#f6f4ef')
            canvas.paste(source,(0,0),source)
            draw=ImageDraw.Draw(canvas)
            draw.text((35,source.height+12),label,fill='#243a3b',font=font(29))
            draw.text((35,source.height+61),'AI-generated CAD illustration. Errors possible.',fill='#616966',font=font(21))
            canvas.save(directory/f'{name}.png',optimize=True)
            canvas.thumbnail((480,480),Image.Resampling.LANCZOS)
            canvas.save(thumbs/f'{name}.png',optimize=True)
    for path in (root/'parts').glob('*/working.yaml'):
        folder=path.parent
        if folder.name == data['kit_id']:
            continue
        image=folder/('corner_presentation.png' if 'corner_version' in folder.name else 'rail_presentation.png')
        with Image.open(image) as source:
            source.thumbnail((480,480),Image.Resampling.LANCZOS)
            source.save(thumbs/f'{folder.name}.png',optimize=True)


def audit_scenes(**kwargs):
    root=Path(kwargs.get('root',ROOT))
    data=json.loads((root/'presentation/project.json').read_text())
    turns=data.get('turn_examples',{})
    reports={name:json.loads((root/'presentation/raw'/f'{name}.json').read_text()) for name in (*JOBS,*turns)}
    for name,report in reports.items():
        inventory=name.startswith('part_')
        settings=report.get('render_settings',{})
        if settings.get('samples')!=(20 if inventory else 40) or settings.get('resolution')!=([900,900] if inventory else [1800,1250]):
            raise ValueError('Scene render quality settings differ from the declared profile: '+name)
    p=data['scene_parameters']
    n=p['approach_sections']+p['exit_sections']+1
    expected={'hero_reel':(n,4,8),'printed_details':(n,0,0),'step_1_prepare':(n,4,0),
        'step_2_nuts':(n,4,4),'step_3_join':(n,4,4),'step_4_finished':(n,4,8)}
    for name,part_id in turns.items():
        expected[name]=(3,2,4)
        if reports[name]['counts'].get('catalogue_reel')!=1 or reports[name]['production_objects'][0]['part_id']!=part_id:
            raise ValueError('Missing catalogue reel or wrong upturn in '+name)
    for name,counts in expected.items():
        actual=reports[name]['counts']
        found=tuple(actual.get(key,0) for key in ('printed_track','hardware_rod','hardware_nut'))
        if found!=counts:
            raise ValueError(f'Wrong physical scene inventory {name}: {found} != {counts}')
    car=reports['hero_car']['counts']
    if car.get('printed_track')!=p['car_sections'] or car.get('illustrative_wheel')!=8:
        raise ValueError('Car scene must have the configured track sections and four hub/tyre pairs')
    if car.get('hardware_rod')!=2 or car.get('hardware_nut')!=4:
        raise ValueError('Car scene must include both track rods and all four end nuts')
    if reports['hero_reel']['counts'].get('catalogue_reel')!=1:
        raise ValueError('Reel scene must use one catalogue reel')
    report={'status':'PASS','scenes':reports,'contacts':{
        'reel_groove_centres_x_mm':[90,154],'car_groove_centres_x_mm':[-30,30],
        'groove_floor_mm':13.75,'reel_axle_z_mm':13.75+p['reel_diameter_mm']/2+3.5-(3.5**2-1.1**2)**.5,
        'reel_source_width_mm':67,'reel_flat_contact_width_mm':2.2,
        'car_axle_z_mm':13.75+p['wheel_rolling_radius_mm'],
        'car_wheel_centres_y_mm':[-30,30]},
        'scope':'Production rail meshes and unchanged OOMP Bambu RSP001 model; illustrative car. No physical rolling or cornering test.'}
    qa=root/'presentation/qa'
    qa.mkdir(exist_ok=True)
    (qa/'scene_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


def main(**kwargs):
    force=kwargs.get('force_render',False)
    render=kwargs.get('render_presentation',True)
    adopt_completed_render=kwargs.get('adopt_completed_render',False)
    raw=ROOT/'presentation/raw'
    key=input_key()
    cache=raw/'render_key.txt'
    turns=json.loads((ROOT/'presentation/project.json').read_text()).get('turn_examples',{})
    complete=all((raw/f'{name}.png').is_file() and (raw/f'{name}.json').is_file() for name in (*JOBS,*turns))
    if adopt_completed_render:
        if not complete: raise ValueError('Cannot adopt an incomplete render run')
        audit_scenes()
        cache.write_text(key)
    if force or not complete or not cache.exists() or cache.read_text()!=key:
        if not render: raise ValueError('Presentation inputs changed; render_presentation must be enabled')
        executable=shutil.which('blender')
        if not executable: raise FileNotFoundError('Blender is required to rebuild presentation scenes')
        subprocess.run([executable,'--background','--python-exit-code','1','--python',
                        str(ROOT/'presentation/scripts/render_project.py')],check=True)
        cache.write_text(key)
    audit_scenes()
    publish_images()
    if kwargs.get("write_guide", True):
        from working_guide import main as guide
        guide(**kwargs)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force-render',action='store_true')
    parser.add_argument('--adopt-completed-render',action='store_true')
    main(**vars(parser.parse_args()))
