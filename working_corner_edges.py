"""Rounded corner plates and joins, built from shared OOBB primitives."""
import math

import oobb


def append_plate(thing, **kwargs):
    size = kwargs.get('size', [29,29,3])
    radius = kwargs.get('radius', 7)
    edge_radius = kwargs.get('edge_radius', 1.5)
    pos = kwargs.get('pos', [0,0,0])
    rot = kwargs.get('rot', [0,0,0])
    mode = kwargs.get('mode', 'true')
    oobb.append_full(thing,shape='oobb_rounded_rectangle_rounded',type='positive',
        size=size,radius=radius,radius_top=edge_radius,radius_bottom=edge_radius,
        pos=pos,rot=rot,inclusion=mode)


def append_brace(thing, d, brace, **kwargs):
    mode = kwargs.get('mode', 'true')
    overcut = kwargs.get('overcut', .1)
    angle = math.radians(brace['angle'])
    middle = (d['radius_inner']+d['radius_outer'])/2
    # End ties use a 15 mm offset; middle ties lie on a radial line.
    if brace['kind']=='end':
        centre=[middle,d['bridge_offset']] if brace['angle']==0 else [d['bridge_offset'],middle]
    else:
        centre=[middle*math.cos(angle),middle*math.sin(angle)]
    group={'components':[],'components_objects':[],'components_string':[]}
    append_plate(group,size=[d['track_spacing']+18,d['bridge_width'],d['base_depth']],
        radius=min(d['tab_corner_radius'],d['bridge_width']/2),edge_radius=d['edge_radius'],
        pos=[*centre,d['body_height']-d['base_depth']],rot=[0,0,brace['angle']],mode=mode)
    # A - (box - polygon) clips the rounded plate to the rail gap. Clipping
    # leaves the hidden rail-contact ends square and rounds exposed edges only.
    mask={'components':[],'components_objects':[],'components_string':[]}
    limit=d['radius_outer']+30
    oobb.append_full(mask,shape='cube',type='positive',size=[2*limit,2*limit,d['base_depth']+2*overcut],
        pos=[-limit,-limit,d['body_height']-d['base_depth']-overcut],inclusion=mode)
    oobb.append_full(mask,shape='polygon',type='negative',points=brace['points'],
        height=d['base_depth']+4*overcut,pos=[0,0,d['body_height']-d['base_depth']-2*overcut],inclusion=mode)
    group['components'].append(dict(type='rotation',typetype='negative',pos=[0,0,0],rot=[0,0,0],objects=mask['components'],inclusion=mode))
    thing['components'].append(dict(type='rotation',typetype='positive',pos=[0,0,0],rot=[0,0,0],objects=group['components'],inclusion=mode))


def append_join(thing, d, join, **kwargs):
    mode = kwargs.get('mode', 'true')
    overcut = kwargs.get('overcut', .1)
    extra = 2*d['edge_radius']
    append_plate(thing,size=[d['join_width'],join['total_length']+extra,d['join_height']],
        radius=d['edge_radius'],edge_radius=d['edge_radius'],
        pos=[0,(join['total_length']-extra)/2,0],mode=mode)
    # Trim off the rounded front so the mating plane stays square.
    oobb.append_full(thing,shape='cube',type='negative',
        size=[d['join_width']+2*overcut,extra+overcut,d['join_height']+2*overcut],
        pos=[-d['join_width']/2-overcut,-extra-overcut,-overcut],inclusion=mode)
