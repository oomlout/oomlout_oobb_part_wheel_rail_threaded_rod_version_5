"""Inspect actual Bambu extrusion directions at the corner's stepped trough roof."""
import math
import re
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import trimesh
import yaml

ROOT=Path(__file__).resolve().parent


def read_extrusions(path,**kwargs):
    arc_segment=kwargs.get('arc_segment',.15)
    z_min=kwargs.get('z_min',5.4)
    z_max=kwargs.get('z_max',6.8)
    x=y=z=e=0.0
    absolute_xyz=True
    relative_e=False
    layer=0.0
    feature=''
    ddict_segments=[]
    with Path(path).open(encoding='utf-8',errors='replace') as stream:
        for raw in stream:
            if raw.startswith('; Z_HEIGHT:'):
                layer=float(raw.split(':')[1])
            if raw.startswith('; FEATURE:'):
                feature=raw.split(':',1)[1].strip()
            line=raw.split(';',1)[0].strip()
            command=line.split(' ',1)[0]
            if command in ('G90','G91'):
                absolute_xyz=command=='G90'
                continue
            if command in ('M82','M83'):
                relative_e=command=='M83'
                continue
            if command=='G92':
                values={key:float(value) for key,value in re.findall(r'([XYZE])(-?(?:\d+(?:\.\d*)?|\.\d+))',line)}
                x,y,z,e=(values.get(key,current) for key,current in zip('XYZE',(x,y,z,e)))
                continue
            if command not in ('G0','G1','G2','G3'): continue
            values={key:float(value) for key,value in re.findall(r'([XYZEIFJ])(-?(?:\d+(?:\.\d*)?|\.\d+))',line)}
            end=np.array([values.get(key,current) if absolute_xyz else current+values.get(key,0) for key,current in zip('XY',(x,y))])
            start=np.array([x,y])
            extrusion=values.get('E',0) if relative_e else values.get('E',e)-e
            if z_min<=layer<=z_max and extrusion>0 and ('X' in values or 'Y' in values):
                points=[start,end]
                if command in ('G2','G3') and ('I' in values or 'J' in values):
                    centre=start+np.array([values.get('I',0),values.get('J',0)])
                    radius=float(np.linalg.norm(start-centre))
                    a=math.atan2(*(start-centre)[::-1])
                    b=math.atan2(*(end-centre)[::-1])
                    delta=(b-a)%(2*math.pi) if command=='G3' else -((a-b)%(2*math.pi))
                    count=max(1,math.ceil(abs(delta)*radius/arc_segment))
                    points=[centre+radius*np.array([math.cos(a+delta*i/count),math.sin(a+delta*i/count)]) for i in range(count+1)]
                for p,q in zip(points,points[1:]):
                    if np.linalg.norm(q-p)>.005:
                        ddict_segments.append({'start':p,'end':q,'z':layer,'feature':feature})
            x,y=end
            z=values.get('Z',z) if absolute_xyz else z+values.get('Z',0)
            e=e+values.get('E',0) if relative_e else values.get('E',e)
    return ddict_segments


def root_segments(segments,offset,**kwargs):
    radii=kwargs.get('radii',(90,150))
    band=kwargs.get('band',2.1)
    margin=kwargs.get('margin',33)
    ddict_root=[]
    for item in segments:
        p=(item['start']-offset[:2])*np.array([1,-1])
        q=(item['end']-offset[:2])*np.array([1,-1])
        centre=(p+q)/2
        radius=float(np.linalg.norm(centre))
        if radius==0: continue
        rail=min(radii,key=lambda r:abs(r-radius))
        angle=math.atan2(centre[1],centre[0])
        if abs(radius-rail)>band or not margin/rail<angle<math.pi/2-margin/rail: continue
        vector=q-p
        length=float(np.linalg.norm(vector))
        cosine=abs(float(np.dot(vector,centre/radius)))/length
        direction='radial' if cosine>math.cos(math.pi/6) else 'tangent' if cosine<.5 else 'diagonal'
        ddict_root.append({**item,'p':p,'q':q,'rail':rail,'length':length,'direction':direction})
    return ddict_root


def sliced_gcode(project,directory,**kwargs):
    executable=kwargs.get('bambu_executable',shutil.which('bambu-studio') or 'C:/Program Files/Bambu Studio/bambu-studio.exe')
    directory.mkdir(parents=True,exist_ok=True)
    key=hashlib.sha256(project.read_bytes()).hexdigest()
    cache=directory/'input_sha256.txt'
    gcode=directory/'plate_1.gcode'
    if not gcode.is_file() or not cache.is_file() or cache.read_text()!=key:
        with (directory/'studio.log').open('wb') as stream:
            subprocess.run([str(executable),'--slice','0','--outputdir',str(directory.resolve()),str(project.resolve())],
                stdout=stream,stderr=subprocess.STDOUT,check=True)
        result=json.loads((directory/'result.json').read_text())
        if result['return_code'] or len(result['sliced_plates'])!=1 or result['sliced_plates'][0]['warning_message']:
            raise ValueError('Inspect corner bridge slicing: '+str(directory))
        cache.write_text(key)
    return gcode


def smooth_reference(details,**kwargs):
    """Generate a smooth A/B reference from the same recipe, outside the catalogue."""
    import oobb
    import working_scad
    from scad_help import clean_degenerate_stl_faces
    from working_3mf import rail_template
    sys.path.insert(0,str(ROOT/'components/print_profiles'))
    from project_summary import SummaryPlate,publish_summary
    directory=ROOT/'build/corner_bridge_toolpaths/smooth_reference'
    directory.mkdir(parents=True,exist_ok=True)
    key=hashlib.sha256((json.dumps(details,sort_keys=True)+kwargs.get('reference_sha256','')+hashlib.sha256((ROOT/'working_scad.py').read_bytes()).hexdigest()).encode()).hexdigest()
    cache=directory/'recipe_sha256.txt'
    if not cache.is_file() or cache.read_text()!=key or not (directory/'working.3mf').is_file():
        options={**details,'corner_groove_relief':False,'corner_modes':['3dpr']}
        thing=oobb.get_default_thing(type='corner_version_1')
        working_scad.get_corner_version_1(thing,**options)
        scad=directory/'3dpr.scad'
        oobb.opsc_make_object(str(scad),thing['components'],mode='3dpr',save_type='none',resolution=256,overwrite=True)
        subprocess.run(['openscad','-o',str(directory/'3dpr.stl'),str(scad)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        clean_degenerate_stl_faces(directory/'3dpr.stl')
        mesh=trimesh.load_mesh(directory/'3dpr.stl')
        plates=[]
        plates.append(SummaryPlate(part_id='smooth_corner_reference',name='Smooth corner reference',pieces=[('Smooth corner reference',mesh)],
            source_stls=[(directory/'3dpr.stl').relative_to(ROOT).as_posix()],notes='QA reference only',filaments=[2]))
        publish_summary(plates=plates,template=rail_template(),repo_root=ROOT,folder=directory,title='Smooth roof reference',include_listing=False)
        cache.write_text(key)
    return directory/'working.3mf',directory/'3dpr.stl'


def nozzle_offset(gcode):
    """Bambu writes nozzle coordinates, offset from the model's bed coordinates."""
    with Path(gcode).open(encoding='utf-8',errors='replace') as stream:
        for line in stream:
            if not line.startswith('; extruder_offset = '): continue
            tools=line.split('=',1)[1].strip().split(',')
            if len(tools)!=1:
                raise ValueError('Corner toolpath inspection requires a single-nozzle profile')
            value=np.array([float(n) for n in tools[0].split('x')])
            if value.shape!=(2,): raise ValueError('Invalid extruder_offset in G-code')
            return value
    raise ValueError('G-code is missing the printer extruder_offset')


def analyse(project,source,gcode,d):
    offset=trimesh.load(project,force='scene').bounds[0]-trimesh.load_mesh(source).bounds[0]
    offset[:2]-=nozzle_offset(gcode)
    roof=d['groove_depth']
    layer=d.get('bridge_layer_height',.2)
    paths=root_segments(read_extrusions(gcode,z_min=roof-3*layer,z_max=roof+d['groove_relief_depth']+2*layer),offset,
        radii=(d['radius_inner'],d['radius_outer']),band=d['groove_relief_width']/2-.3,margin=d['groove_relief_end_margin']+3)
    totals={}
    for item in paths:
        row=totals.setdefault(f"{item['z']:.2f}",{'radial':0.0,'tangent':0.0,'diagonal':0.0})
        row[item['direction']]+=item['length']
    early={k:v for k,v in totals.items() if roof-2*layer-.01<=float(k)<=roof+.01}
    radial=sum(x['radial'] for x in early.values())
    total=sum(sum(x.values()) for x in early.values())
    report={'layers_mm':totals,'early_crosswise_mm':radial,'early_total_mm':total,'early_crosswise_fraction':radial/total if total else 0,
        'gcode_origin_mm':offset.tolist(),
        'project_sha256':hashlib.sha256(project.read_bytes()).hexdigest(),'gcode_sha256':hashlib.sha256(gcode.read_bytes()).hexdigest()}
    return report,paths


def plot_comparison(reference,cross,d):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    layer=d.get('bridge_layer_height',.2)
    heights=[d['groove_depth']-layer,d['groove_depth'],d['groove_depth']+d['groove_relief_step_height'],d['groove_depth']+d['groove_relief_depth']]
    fig,axes=plt.subplots(2,4,figsize=(13,7))
    palette={'radial':'#008a91','tangent':'#d77a2a','diagonal':'#a5adb1'}
    for row,(label,paths) in enumerate((('Original smooth roof',reference),('Cross-path stepped roof',cross))):
        for col,height in enumerate(heights):
            ax=axes[row,col]
            for direction,color in palette.items():
                lines=[]
                for item in paths:
                    if item['rail']!=90 or abs(item['z']-height)>.01 or item['direction']!=direction: continue
                    coords=[]
                    for p in (item['p'],item['q']):
                        coords.append([np.linalg.norm(p)-90,(math.atan2(p[1],p[0])-math.pi/4)*90])
                    if abs(sum(v[1] for v in coords)/2)<5.5: lines.append(coords)
                ax.add_collection(LineCollection(lines,colors=color,linewidths=1.2))
            ax.set_xlim(-3,3)
            ax.set_ylim(-5.5,5.5)
            ax.set_aspect('equal')
            ax.grid(alpha=.15)
            ax.set_title(f'Z = {height:g} mm',fontsize=10)
            if col==0: ax.set_ylabel(label+'\nAlong rail (mm)',fontsize=10)
            if row==1: ax.set_xlabel('Across trough (mm)',fontsize=9)
    fig.suptitle('Actual Bambu Studio toolpaths at the inverted trough roof',fontsize=15)
    fig.text(.5,.05,'Teal: across the trough     Orange: along the curve     Grey: diagonal',ha='center',fontsize=10)
    fig.text(.5,.018,'Same P1S 0.4 mm / 0.2 mm profile. Extrusion paths shown; physical print quality remains untested. AI-generated CAD analysis.',ha='center',fontsize=8)
    fig.tight_layout(rect=[0,.07,1,.95])
    fig.savefig(ROOT/'presentation/qa/corner_bridge_comparison.png',dpi=160)
    plt.close(fig)


def validate(**kwargs):
    enabled=kwargs.get('validate_bridge_toolpaths',True)
    if not enabled: return
    (ROOT/'presentation/qa').mkdir(parents=True,exist_ok=True)
    from working_corner_publish import parameters,parts
    ddict_reports=[]
    representative=None
    for entry in parts():
        details=entry['part']['oobb_details']
        d=parameters(details,mode='3dpr')
        if not d['groove_relief_enabled']: continue
        index=yaml.safe_load((entry['folder']/'plates.yaml').read_text(encoding='utf-8'))
        for plate in index['files'][0]['plates']:
            for source,digest in zip(plate['source_stls'],plate['source_sha256']):
                if hashlib.sha256((ROOT/source).read_bytes()).hexdigest()!=digest:
                    raise ValueError('Regenerate the stale printer project before toolpath analysis: '+entry['folder'].name)
        setup=index['print_setup']['print_settings']
        layer=setup['layer_height_mm']
        d['bridge_layer_height']=layer
        if any(not math.isclose(h/layer,round(h/layer)) for h in (d['groove_relief_step_height'],d['groove_relief_depth'])):
            raise ValueError('Set both groove bridge depths to multiples of the print layer height')
        project=entry['folder']/'working.3mf'
        if hashlib.sha256(project.read_bytes()).hexdigest()!=index['files'][0]['sha256']:
            raise ValueError('Printer project hash differs from its index: '+entry['folder'].name)
        directory=ROOT/'build/corner_bridge_toolpaths'/entry['folder'].name
        gcode=sliced_gcode(project,directory,**kwargs)
        report,paths=analyse(project,entry['folder']/'3dpr.stl',gcode,d)
        if report['early_crosswise_fraction']<.15:
            raise ValueError('Insufficient early crosswise extrusion in '+entry['folder'].name)
        ddict_reports.append({'part_id':entry['folder'].name,**report})
        if details['track_spacing']==60 and details['mount_style']=='mounting_tabs':
            representative=(details,d,report,paths)
    if representative:
        details,d,report,paths=representative
        project,source=smooth_reference(details,reference_sha256=report['project_sha256'])
        reference_gcode=sliced_gcode(project,project.parent/'sliced',**kwargs)
        baseline,reference_paths=analyse(project,source,reference_gcode,d)
        if report['early_crosswise_fraction']<=baseline['early_crosswise_fraction']+.1:
            raise ValueError('The revised geometry did not improve early cross-path coverage')
        plot_comparison(reference_paths,paths,d)
    else: baseline=None
    qa=ROOT/'presentation/qa'
    qa.mkdir(parents=True,exist_ok=True)
    result={'status':'PASS','corners_checked':len(ddict_reports),'corners':ddict_reports,'smooth_reference':baseline,
        'scope':'Actual extrusion direction and source-hash checks. This does not prove physical surface quality.'}
    (qa/'corner_bridge_toolpaths.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('PASS: cross-path roof toolpaths checked for',len(ddict_reports),'corners',flush=True)
    return result


def main(**kwargs):
    enabled=kwargs.get('validate_bridge_toolpaths',True)
    if not enabled: return
    from filelock import FileLock
    directory=ROOT/'build'
    directory.mkdir(parents=True,exist_ok=True)
    # Concurrent rebuilds share the G-code caches, reference and report images.
    with FileLock(str(directory/'corner_toolpaths.lock')):
        return validate(**kwargs)


if __name__=='__main__': main()
