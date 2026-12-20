"""Vertical bends. Y follows the entering straight, Z is up and X spans the gauge."""
import math

import oobb
from shapely.geometry import LineString, Point, Polygon

from working_rail import dimensions as rail_dimensions, outline
from working_corner_edges import append_plate
from working_end_key import append_key


def at_end(d, exit_end, along, height):
    """Map distance inward from a join and height above its foot into Y,Z."""
    if not exit_end:
        return [along,height]
    y,z=d['exit_foot']
    return [y-along*d['cos']-height*d['sin'],z-along*d['sin']+height*d['cos']]


def arc(d, degrees, height):
    t=math.radians(degrees)
    r=d['axis_height']-height
    return [d['turn_tangent']+r*math.sin(t),d['axis_height']-r*math.cos(t)]


def path(d, height, **kwargs):
    steps=kwargs.get('steps',128)
    return [[0,height]]+[arc(d,d['turn_angle']*i/steps,height) for i in range(steps+1)]+[at_end(d,True,0,height)]


def dimensions(**kwargs):
    width=kwargs.get('width',1)
    angle=kwargs.get('turn_angle',45)
    diameter=kwargs.get('turn_diameter',200)
    tread=kwargs.get('turn_tread',2.2)
    clearance=kwargs.get('turn_clearance',0)
    lead=kwargs.get('turn_tangent',30)
    seat=kwargs.get('turn_bearing',60)
    window=kwargs.get('turn_window',10)
    window_radius=kwargs.get('window_radius',6.25)
    nut_front=kwargs.get('nut_front',15)
    nut_extra=kwargs.get('nut_depth_extra',1)
    edge=kwargs.get('edge_radius',1.5)
    mode=kwargs.get('mode','true')
    pitch=kwargs.get('pitch',15)
    grid_wall=kwargs.get('grid_wall',2)
    d=rail_dimensions(**{**kwargs,'width':width,'height':1,'side_holes':False})
    for field in ('length_mm','total_length_mm','height','side_holes','side_hole_layout',
                  'side_hole_rows','cross_holes','cross_hole_centre_height','longitudinal_hole_heights'):
        d.pop(field,None)
    root=d['groove_radius']
    h=d['hole_centre_height']
    if not all(math.isfinite(v) for v in (angle,diameter,tread,clearance,lead,seat,window,edge)):
        raise ValueError('Turn dimensions must be finite')
    if not 0<angle<=90 or diameter<=2*d['groove_depth'] or clearance<0 or not 0<=tread/2<d['tangent_x']:
        raise ValueError('Use an upward angle through 90 degrees and a tread inside the groove root')
    lift=root-math.sqrt(root**2-(tread/2)**2)
    radius=diameter/2+lift+clearance
    axis=d['groove_floor']+radius
    a=math.radians(angle)
    c,s=math.cos(a),math.sin(a)
    y=lead+axis*s+lead*c
    z=axis*(1-c)+lead*s
    nr=oobb.gv('nut_radius_m6',mode)
    depth=oobb.gv('nut_depth_m6',mode)+nut_extra
    if not 0<edge<=min(d['beam_depth']/2,d['corner_radius']) or not nr<d['rail_width_mm']/2:
        raise ValueError('Check edge rounds and nut width')
    if not d['key_socket_depth']+3<=nut_front or nut_front+depth+3>lead or seat<=lead or window<8:
        raise ValueError('Provide room for the keys, nut pocket and rear nut')
    if not 5.8<window_radius<h or d['groove_floor']-h-nr*math.sqrt(3)/2-.05<.85:
        raise ValueError('Nut clearance or slot roof is insufficient')
    d.update(turn_angle=angle,turn_diameter=diameter,turn_tread=tread,turn_clearance=clearance,
             turn_tangent=lead,turn_bearing=seat,turn_window=window,window_radius=window_radius,
             floor_radius=radius,tread_lift=lift,axis_height=axis,exit_foot=[y,z],cos=c,sin=s,
             nut_front=nut_front,nut_depth=depth,nut_radius=nr,edge_radius=edge,
             nut_slot_height=nr*math.sqrt(3)+.1,side_m6=[],side_m3=[],windows=[],beam_rows=[],
             beam_holes=[],beam_m3=[],pitch=pitch)
    floor=LineString(path(d,d['groove_floor']))
    side=Polygon([[0,0],*path(d,d['groove_floor']),[y,z],[y,0]])
    if z<d['corner_radius'] or not side.is_valid:
        raise ValueError('Insufficient room for the rounded support')
    keepouts=[]
    for end in (False,True):
        points=[at_end(d,end,b,v) for b,v in ((seat,h-window_radius),(seat+window,h-window_radius),
                (seat+window,h+window_radius),(seat,h+window_radius))]
        opening=Polygon(points)
        if not side.contains(opening) or floor.distance(opening)<grid_wall:
            raise ValueError('Move the rear nut window farther under the rise or change its depth')
        if end and opening.distance(Polygon(d['windows'][0]))<1:
            raise ValueError('Rear windows overlap. Increase the angle or diameter, or shorten the joins')
        d['windows'].append(points)
        keepouts.append(opening)
        keepouts.append(LineString([at_end(d,end,b,h) for b in (0,seat)]).buffer(3.25))
        keepouts.append(Polygon([at_end(d,end,b,v) for b,v in ((nut_front,h-nr),(nut_front+depth,h-nr),
                       (nut_front+depth,h+nr),(nut_front,h+nr))]))
    # Use the printable clearance envelopes in both modes to keep common grid sites.
    for size,offset,holes in (('m6',pitch/2,d['side_m6']),('m3',pitch,d['side_m3'])):
        r=oobb.gv('hole_radius_'+size,'3dpr')
        d['grid_radius_'+size]=oobb.gv('hole_radius_'+size,mode)
        for iy in range(int(y/pitch)+1):
            for iz in range(int((z+d['body_height'])/pitch)+1):
                p=Point(offset+pitch*iy,offset+pitch*iz)
                if not side.contains(p) or p.distance(side.boundary)<r+grid_wall+.3:
                    continue
                if any(p.distance(obj)<r+grid_wall for obj in keepouts):
                    continue
                if p.x>y-2*d['corner_radius'] and p.y<2*d['corner_radius']:
                    continue
                holes.append([p.x,p.y])
    if d['width']==4:
        # Flat ties sit on the bed. Their rounded ends enter the inner sidewalls.
        d['beam_rows']=[2.5*pitch,(math.floor((y-1.5*pitch)/pitch)+.5)*pitch]
        d['beam_length']=5*pitch-1
        if d['beam_length']<=d['track_spacing'] or d['beam_length']>d['width_mm'] or d['beam_rows'][1]-d['beam_rows'][0]<pitch:
            raise ValueError('Choose a tie span and rows that fit the rail pair')
        for row in d['beam_rows']:
            for x in (-pitch,0,pitch):
                d['beam_holes'].append([x,row])
            for x in (-pitch/2,pitch/2):
                d['beam_m3'].append([x,row])
    return d


def group():
    return dict(components=[],components_objects=[],components_string=[])


def place(parent, child, mode, pos, rot, negative=False):
    parent['components'].append(dict(type='rotation',typetype='negative' if negative else 'positive',
        objects=child['components'],inclusion=mode,pos=pos,rot=rot))


def append_sweep(rail,d,section,**kwargs):
    x=kwargs.get('x',0)
    overcut=kwargs.get('overcut',.1)
    # One ring shared at each transition avoids coplanar seams at inclined ends.
    source="""module rail_turn_sweep(section,lead,axis,angle,extra) {
        n=ceil(angle*2);
        m=len(section);
        points=[for(i=[-1:n+1], p=section)
            let(t=angle*max(0,min(n,i))/n, r=axis-p[1],
                b=i<0 ? -lead-extra : i>n ? lead+extra : 0)
            [p[0],lead+r*sin(t)+b*cos(t),axis-r*cos(t)+b*sin(t)]];
        sides=[for(i=[0:n+1],j=[0:m-1])
            let(a=i*m+j,b=i*m+(j+1)%m) [a,b,b+m,a+m]];
        polyhedron(points=points,faces=concat(
            [[for(j=[m-1:-1:0]) j]],sides,
            [[for(j=[0:m-1]) (n+2)*m+j]]),convexity=8);
    }"""
    oobb.append_full(rail,shape='raw_scad',type='negative',inclusion=d['mode'],
        pos=[x,0,0],source=source,module='rail_turn_sweep',
        module_kwargs=dict(section=section,lead=d['turn_tangent'],axis=d['axis_height'],
                           angle=d['turn_angle'],extra=overcut))


def build(thing, **kwargs):
    mode=kwargs.get('mode','true')
    pos=kwargs.get('pos',[0,0,0])
    overcut=kwargs.get('overcut',.1)
    segments=kwargs.get('profile_arc_segments',48)
    d=dimensions(**kwargs)
    width=d['rail_width_mm']
    half=width/2
    angle=d['turn_angle']
    y,z=d['exit_foot']
    H=d['body_height']
    h=d['hole_centre_height']
    body=group()
    def add(target,shape,position,rotation=(0,0,0),negative=True,**options):
        oobb.append_full(target,type='negative' if negative else 'positive',shape=shape,
            pos=position,rot=list(rotation),inclusion=mode,**options)
    # A rounded upright OOBB plate supplies the foot, outer back and side web.
    # Square cuts at the two tangent planes leave the end interfaces unchanged.
    margin=2*d['corner_radius']
    section=outline(**{**d,'arc_segments':segments})[2:segments+5]
    # Cut both lips and groove together. A separate cut at the lip height
    # would leave two independent tessellations meeting at the running edge.
    section.insert(0,[-half-1,H])
    section.extend([[half+1,H],[half+1,H+3],[-half-1,H+3]])
    for x in d['rail_centres']:
        rail=group()
        blank_height=z+H+margin
        append_plate(rail,size=[y+margin,blank_height,width],radius=d['corner_radius'],
                     edge_radius=d['edge_radius'],pos=[x-half,(y-margin)/2,blank_height/2],
                     rot=[90,0,90],mode=mode)
        add(rail,'cube',[x-width,-margin-1,-1],size=[2*width,margin+1,blank_height+2])
        top=path(d,H+1)
        top.extend([[y,z],[y+2,z],[y+2,blank_height+1],[-1,blank_height+1],[-1,H+1]])
        add(rail,'polygon',[x-half-overcut,0,0],[90,0,90],points=top,height=width+2*overcut)
        append_sweep(rail,d,section,x=x,overcut=overcut)
        for end in (False,True):
            # Both local systems face inward. At the exit local X is reversed.
            frame=group()
            tools=group()
            add(tools,'cylinder',[0,-overcut,h],[-90,0,0],negative=False,
                r=d['hole_diameter_actual']/2,h=d['turn_bearing']+2*overcut)
            add(tools,'oobb_nut',[0,d['nut_front'],h],[-90,0,0],negative=False,
                radius_name='m6',depth=d['nut_depth'],mode=mode,hole=False,overhang=True)
            sign=(1 if x>=0 else -1)*(-1 if end else 1)
            add(tools,'cube',[0 if sign>0 else -width,d['nut_front'],h-d['nut_slot_height']/2],
                negative=False,size=[width,d['nut_depth'],d['nut_slot_height']])
            add(tools,'cube',[-half-overcut,d['turn_bearing'],h-d['window_radius']],
                negative=False,size=[width+2*overcut,d['turn_window'],2*d['window_radius']])
            origin=[x,*at_end(d,end,0,0)]
            rot=[-angle,0,180] if end else [0,0,0]
            place(rail,tools,mode,origin,rot,negative=True)
            if not end:
                append_key(rail,oobb,dimensions=d,female=True,pos=origin)
            else:
                append_key(frame,oobb,dimensions=d,female=False)
                place(body,frame,mode,origin,rot)
        for size,holes in (('m6',d['side_m6']),('m3',d['side_m3'])):
            for py,pz in holes:
                add(rail,'cylinder',[x-half-overcut,py,pz],[0,90,0],
                    r=oobb.gv('hole_radius_'+size,mode),h=width+2*overcut)
        place(body,rail,mode,[0,0,0],[0,0,0])
    for row in d['beam_rows']:
        append_plate(body,size=[d['beam_length'],d['beam_width'],d['beam_depth']],
            radius=d['corner_radius'],edge_radius=d['edge_radius'],pos=[0,row,0],mode=mode)
    for size,holes in (('m6',d['beam_holes']),('m3',d['beam_m3'])):
        for px,py in holes:
            add(body,'cylinder',[px,py,-overcut],r=oobb.gv('hole_radius_'+size,mode),h=d['beam_depth']+2*overcut)
    place(thing,body,mode,pos,[0,0,0])
