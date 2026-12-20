"""Regenerable detail of the tangent extension and exposed rear nut face."""
import math

from working_corner_plan import header, text


def write_drawing(folder, d, **kwargs):
    scale = kwargs.get('scale', 4)
    face_scale = kwargs.get('face_scale', 14)
    radius = d['radius_outer']
    rear = d['join_total_length']
    svg = header(width=1100, height=690, title='Corner rear nut bearing face')
    svg += text(35,45,'Flat rear nut bearing — R90 corner',30,weight=600)
    svg += text(35,80,f"{d['track_spacing']:g} mm groove spacing · {d['mount_style']} · dimensions in mm",19)

    for inner,ox in ((False,200),(True,520)):
        radius=d['radius_inner'] if inner else d['radius_outer']
        rear=d['join_total_length_inner'] if inner else d['join_total_length']
        passage=d['socket_depth_inner'] if inner else d['socket_depth']
        def plan(a,b):
            return ox+a*scale,545-b*scale
        points=[]
        end=min(int(rear+15),int(radius-8))
        for edge,values in ((radius+7,range(end+1)),(radius-7,range(end,-1,-1))):
            for b in values:
                a=math.sqrt(edge*edge-b*b)-radius
                px,py=plan(a,b)
                points.append(f'{px},{py}')
        svg+=f'<polygon points="{" ".join(points)}" fill="#c6e9e5" stroke="#4b7773"/>'
        a,b=plan(-d['join_width']/2,rear)
        svg+=f'<rect x="{a}" y="{b}" width="{d["join_width"]*scale}" height="{rear*scale}" rx="{d["edge_radius"]*scale}" fill="#00B1B7" fill-opacity=".5" stroke="#4b7773"/>'
        a,b=plan(-d['join_width']/2+d['edge_radius'],rear)
        c,e=plan(d['join_width']/2-d['edge_radius'],rear)
        svg+=f'<path d="M{a},{b} L{c},{e}" stroke="#914e7d" stroke-width="5"/>'
        a,b=plan(-5.77,rear+5.2)
        svg+=f'<rect x="{a}" y="{b}" width="{11.54*scale}" height="{5.2*scale}" fill="#d0d0d0" stroke="#555"/>'
        a,b=plan(0,0)
        c,e=plan(0,passage)
        svg+=f'<path d="M{a},{b+15} L{c},{e}" stroke="#914e7d" stroke-width="3" stroke-dasharray="7 4"/>'
        svg+=text(330 if inner else 40,130,'Inner tangent' if inner else 'Outer tangent',22,weight=600)
    svg+=text(40,598,f"Inner {d['join_length_inner']:g} + {d['rear_bearing_depth']:g} = {d['join_total_length_inner']:g}; outer {d['join_length']:g} + {d['rear_bearing_depth']:g} = {d['join_total_length']:g}",20)
    svg+=text(40,630,f"Rod passages: inner {d['socket_depth_inner']:g} / outer {d['socket_depth']:g}",18)

    fx,fy=815,545
    width=(d['join_width']-2*d['edge_radius'])*face_scale
    svg+=text(610,130,'Looking at the rear face',22,weight=600)
    svg+=f'<rect x="{fx-width/2}" y="{fy-(d["join_height"]-d['edge_radius'])*face_scale}" width="{width}" height="{(d["join_height"]-2*d['edge_radius'])*face_scale}" fill="#00B1B7" stroke="#4b7773"/>'
    cy=fy-d['hole_centre_height']*face_scale
    svg+=f'<circle cx="{fx}" cy="{cy}" r="{d["hole_diameter_actual"]*face_scale/2}" fill="white" stroke="#914e7d" stroke-width="2"/>'
    points=[]
    for degrees in range(0,360,60):
        angle=math.radians(degrees)
        points.append(f'{fx+5.77*face_scale*math.cos(angle)},{cy+5.77*face_scale*math.sin(angle)}')
    svg+=f'<polygon points="{" ".join(points)}" fill="none" stroke="#555" stroke-width="3" stroke-dasharray="6 4"/>'
    svg+=text(610,590,f"{d['join_width']-2*d['edge_radius']:g} wide flat bearing area; bore Ø{d['hole_diameter_actual']:g}",19)
    svg+=text(610,622,'Dashed hex: nominal M6 nut bearing footprint',18)
    svg+=text(35,670,'Exposed edges R1.5; plate plan corners R7. Mating faces stay square. Select rod length for the chosen rear face.',17)
    (folder/'rear_bearing.svg').write_text(svg+'</svg>',encoding='utf-8')
