"""Make the side elevations, verify real upturn meshes and publish each part."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh
import yaml

from working_end_key import mating_samples, write_drawing
from working_turn_up import arc, at_end, dimensions, path

ROOT=Path(__file__).resolve().parent


def parts(**kwargs):
    project=Path(kwargs.get('project',ROOT))
    ddict_parts=[]
    for file in sorted((project/'parts').glob('*_rail_turn_up_*/working.yaml')):
        part=yaml.safe_load(file.read_text(encoding='utf-8'))
        if part['oobb_details']['oobb_type']=='rail_turn_up':
            ddict_parts.append(dict(folder=file.parent,part=part))
    return ddict_parts


def label(d):
    gauge=f"{d['track_spacing']:g} mm pair" if d['width']==4 else "single rail"
    return f"Upturn {d['turn_angle']:g}° · Ø{d['turn_diameter']:g} mm · {gauge}"


def verify_mesh(file,d,**kwargs):
    tolerance=kwargs.get('mesh_tolerance',.015)
    mesh=trimesh.load_mesh(file)
    if not mesh.is_volume or mesh.body_count!=1 or len(mesh.split(only_watertight=False))!=1:
        raise ValueError(f'Upturn must be a single closed solid in {file}')
    if abs(mesh.bounds[0,2])>tolerance or abs(mesh.extents[0]-d['width_mm'])>tolerance:
        raise ValueError(f'Incorrect upturn bed or width in {file}')
    ddict_checks=[]
    def check(name,point,solid):
        ddict_checks.append(dict(name=name,point=point,solid=solid))
    contacts=[]
    center=np.array([d['turn_tangent'],d['axis_height']])
    for x in d['rail_centres']:
        # The innermost point on each STL section must coincide with the seating
        # circle. Include the interiors of triangle edges in this comparison.
        for offset in (-d['turn_tread']/2,0,d['turn_tread']/2):
            lines=trimesh.intersections.mesh_plane(mesh,[1,0,0],[x+offset,0,0])[:,:,1:]-center
            a=lines[:,0]
            v=lines[:,1]-a
            t=np.clip(-(a*v).sum(axis=1)/np.maximum((v*v).sum(axis=1),1e-20),0,1)
            radius=float(np.min(np.linalg.norm(a+t[:,None]*v,axis=1)))
            expected=d['floor_radius'] if offset==0 else d['turn_diameter']/2+d['turn_clearance']
            if abs(radius-expected)>tolerance:
                raise ValueError(f'Rim section at {x+offset} measured {radius}, expected {expected}')
            if offset: contacts.append(radius)
        for t in np.linspace(0,d['turn_angle'],31):
            for across in (0,-d['turn_tread']/2,d['turn_tread']/2):
                floor=d['groove_floor']+(d['tread_lift'] if across else 0)
                for delta in (-.08,.08):
                    check('groove contact',[x+across,*arc(d,t,floor+delta)],delta<0)
            for sign in (-1,1):
                check('lip',[x+sign*6.5,*arc(d,t,d['body_height']-.25)],True)
        for end in (False,True):
            def point(across,b,v):
                return [x+across,*at_end(d,end,b,v)]
            h=d['hole_centre_height']
            seat=d['turn_bearing']
            sign=1 if x>=0 else -1
            for b in np.linspace(.25,seat+1,16):
                check('rod passage',point(0,b,h),False)
            for b in (1,12,d['turn_tangent']-.1):
                for delta in (-.15,.15):
                    check('straight groove',point(0,b,d['groove_floor']+delta),delta<0)
            for across,along,z in mating_samples(d):
                check('key',point(across,-along if end else along,z),end)
            for across in (0,sign*4,sign*6.75):
                check('outside nut entry',point(across,d['nut_front']+d['nut_depth']/2,h),False)
            check('nut front',point(-sign*4.5,d['nut_front']-.2,h),True)
            check('pocket',point(-sign*4.5,d['nut_front']+.2,h),False)
            for degrees in range(0,360,15):
                t=math.radians(degrees)
                for r in (4,5.78):
                    for b in (seat-.15,seat+.15,seat+5.5):
                        check('flat nut seat',point(r*math.cos(t),b,h+r*math.sin(t)),b<seat)
            for across in (-6.75,6.75):
                check('window access',point(across,seat+3,h),False)
        for y,z in d['side_m6']+d['side_m3']:
            for across in (-6,0,6):
                check('side grid',[x+across,y,z],False)
        check('flat foot',[x,8,.25],True)
        check('rounded edge',[x+6.8,8,.2],False)
    for px,py in d['beam_holes']+d['beam_m3']:
        check('tie grid',[px,py,d['beam_depth']/2],False)
    for row in d['beam_rows']:
        check('tie web',[4.5,row,1.5],True)
    actual=mesh.contains(np.array([item['point'] for item in ddict_checks]))
    errors=[item for item,found in zip(ddict_checks,actual) if bool(found)!=item['solid']]
    if errors:
        raise ValueError(f'{file} failed {len(errors)} probes, first errors {errors[:3]}')
    return dict(file=file.name,solid=True,bounds=mesh.bounds.tolist(),volume_mm3=float(mesh.volume),
                probes=len(ddict_checks),tread_section_radii_mm=contacts,
                sha256=hashlib.sha256(file.read_bytes()).hexdigest())


def prepare(**kwargs):
    project=Path(kwargs.get('project',ROOT))
    ddict_results=[]
    entries=parts(**kwargs)
    for entry in entries:
        folder=entry['folder']
        details=entry['part']['oobb_details']
        manifest=dict(id=folder.name)
        for mode,key in (('true','nominal'),('3dpr','printable')):
            d=dimensions(**{**details,'mode':mode})
            result=verify_mesh(folder/(mode+'.stl'),d)
            ddict_results.append(dict(id=folder.name,**result))
            manifest[key]=d
            manifest[key+'_checks']=result
        (folder/'rail_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        entry['dimensions']=manifest['nominal']
        entry['extents']=np.ptp(manifest['nominal_checks']['bounds'],axis=0).tolist()
    (project/'build').mkdir(exist_ok=True)
    (project/'build/turn_validation.json').write_text(json.dumps(ddict_results,indent=2),encoding='utf-8')
    print('Verified',len(ddict_results),'upturn meshes with',sum(r['probes'] for r in ddict_results),'probes')
    return entries


def render_sheets(entries,**kwargs):
    render=kwargs.get('render_presentation',True)
    project=Path(kwargs.get('project',ROOT))
    from working_publish import render_parts
    if render and entries:
        style=render_parts(entries,**kwargs)
        for entry in entries:
            folder=entry['folder']
            style.sheet(project/'build/presentation'/folder.name,folder/'rail_presentation.png',
                        label(entry['dimensions']),entry['extents'])


def elevation(d,**kwargs):
    paper=kwargs.get('paper','#f6f4ef')
    ink=kwargs.get('ink','#243a3b')
    teal=kwargs.get('teal','#00b1b7')
    orange=kwargs.get('orange','#c25423')
    y,z=d['exit_foot']
    lead=d['turn_tangent']
    h=d['hole_centre_height']
    radius=d['turn_diameter']/2
    seat=d['turn_bearing']
    length=seat+d['turn_window']
    scale=min(640/(y+d['key_depth']),636/max(d['axis_height']+15,z+d['body_height']))
    def points(pairs):
        return ' '.join(f'{a:.4f},{b:.4f}' for a,b in pairs)
    def line(pairs,color,width=.4,extra=''):
        return f'<polyline points="{points(pairs)}" fill="none" stroke="{color}" stroke-width="{width}" {extra}/>'
    def shape(pairs,fill):
        return f'<polygon points="{points(pairs)}" fill="{fill}" stroke="{ink}" stroke-width=".38"/>'
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1340" height="874" viewBox="0 0 1340 874">
<title>{label(d)} — printable centre section</title>
<rect width="1340" height="874" fill="{paper}"/>
<defs><clipPath id="frame"><rect x="36" y="120" width="820" height="678" rx="18"/></clipPath></defs>
<g font-family="Segoe UI,Arial,sans-serif" fill="{ink}">
<text x="46" y="61" font-size="35" font-weight="700">{label(d)}</text>
<text x="48" y="97" font-size="20">SIDE SECTION    /    PRINT DIMENSIONS IN MM    /    TRAVEL FROM LEFT</text>
<g clip-path="url(#frame)"><rect x="36" y="120" width="820" height="678" fill="white"/>
<g transform="translate(181 771) scale({scale} {-scale})" stroke-linejoin="round">
<circle cx="{lead}" cy="{d['axis_height']}" r="{radius}" fill="#fff1dc" stroke="{orange}" stroke-width=".7"/>
<circle cx="{lead}" cy="{d['axis_height']}" r="1.5" fill="{orange}"/>'''
    for angle in (0,d['turn_angle']):
        svg+=line([[lead,d['axis_height']],arc(d,angle,d['axis_height']-radius)],orange,.45,'stroke-dasharray="2 1"')
    r=d['corner_radius']
    heel=[[y-r+r*math.cos(i*math.pi/48),r-r*math.sin(i*math.pi/48)] for i in range(25)]
    outline=path(d,d['groove_floor'])
    outline.extend(at_end(d,True,b,u) for b,u in ((0,d['key_height']),(-d['key_depth'],d['key_tip_height']),(-d['key_depth'],0),(0,0)))
    outline.extend(heel)
    nose=d['key_tip_height']+d['key_clearance_actual']
    outline.extend([[d['key_socket_depth'],0],[d['key_socket_depth'],nose],[d['key_depth'],nose],[0,d['key_socket_top']]])
    svg+=shape(outline,teal)
    svg+=line(path(d,d['body_height']),ink,.45,'stroke-dasharray="1.4 1.1"')
    for end in (False,True):
        def opening(start,stop,half,fill):
            return shape([at_end(d,end,b,v) for b,v in ((start,h-half),(stop,h-half),(stop,h+half),(start,h+half))],fill)
        svg+=opening(0,seat,d['hole_diameter_actual']/2,'#d4eef0')
        svg+=opening(d['nut_front'],d['nut_front']+d['nut_depth'],d['nut_slot_height']/2,'#ffcc74')
        svg+=shape(d['windows'][int(end)],'white')
        svg+=line([at_end(d,end,b,h) for b in (-5,length)],ink,.3,'stroke-dasharray="2 1"')
    for size,holes in (('m6',d['side_m6']),('m3',d['side_m3'])):
        for a,b in holes:
            svg+=f'<circle cx="{a}" cy="{b}" r="{d["grid_radius_"+size]}" fill="white" stroke="{ink}" stroke-width=".38"/>'
    svg+='</g></g>'
    svg+=f'<text x="{181+lead*scale-17}" y="{771-d["axis_height"]*scale-20}" text-anchor="end" fill="{orange}" font-size="25" font-weight="600">Ø{2*radius:g} rim</text>'
    notes=[
        ('Running surface',f'R{radius:g} reel on a {d["turn_tread"]:g} mm tread',f'R{d["floor_radius"]:.3f} groove floor',f'{lead:g} mm straight at both ends','Dashed line shows the raised lips.'),
        ('M6 joins',f'Gold pocket starts {d["nut_front"]:g} mm inside.',f'Flat seat at {seat:g} mm in each window.',f'Keep rod insertion below {length:g} mm.','Use a separate rod at each end.'),
        ('OOBB mounting',f'{len(d["side_m6"])} M6 and {len(d["side_m3"])} M3 holes per side web',f'{d["pitch"]:g} mm pitch along both axes',f'R{r:g} heel and R{d["edge_radius"]:g} edge rounds',
         f'{len(d["beam_rows"])} base ties with M6 and M3 holes' if d['beam_rows'] else 'Single rail for one reel flange')]
    for i,group in enumerate(notes):
        top=166+i*225
        svg+=f'<text x="896" y="{top}" font-size="27" font-weight="700">{group[0]}</text>'
        for j,item in enumerate(group[1:]):
            svg+=f'<text x="896" y="{top+42+j*33}" font-size="21">{item}</text>'
    return svg+f'<text x="46" y="842" font-size="20">Print flat base down. The reel can roll back onto the approach. Test the fit before use.</text></g></svg>'


def write_drawings(**kwargs):
    for entry in parts(**kwargs):
        d=dimensions(**{**entry['part']['oobb_details'],'mode':'3dpr'})
        folder=entry['folder']
        write_drawing(folder,d)
        (folder/'rail_plan.svg').write_text(elevation(d,**kwargs),encoding='utf-8')


def main(**kwargs):
    entries=prepare(**kwargs)
    write_drawings(**kwargs)
    render_sheets(entries,**kwargs)


if __name__=='__main__':
    main()
