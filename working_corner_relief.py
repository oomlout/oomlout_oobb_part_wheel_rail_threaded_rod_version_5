"""Draw the cross-path bridge cells and two closing heights in the trough."""
from pathlib import Path

def write_drawing(folder,d,**kwargs):
    scale=kwargs.get('relief_drawing_scale',33)
    bg='#f6f4ef'
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1220" height="760" viewBox="0 0 1220 760"><rect width="1220" height="760" fill="{bg}"/><g font-family="Segoe UI,Arial" fill="#243a3b">'
    svg+='<text x="35" y="48" font-size="28">Corner trough — cross-path stepped bridge relief</text>'
    svg+='<text x="35" y="82" font-size="18">Permanent recesses; the nominal running profile remains on the transverse lands</text>'
    svg+='<text x="65" y="125" font-size="21">Plan of the repeated bridge cells</text>'
    x0,y0=180,150
    svg+=f'<rect x="{x0-3*scale}" y="{y0}" width="{6*scale}" height="{12*scale}" fill="#00b1b7" stroke="#243a3b"/>'
    for i in range(4):
        centre=(i+.5)*d['groove_relief_pitch']
        gap=d['groove_relief_pitch']-d['groove_relief_land']
        svg+=f'<rect x="{x0-d["groove_relief_width"]*scale/2}" y="{y0+(centre-gap/2)*scale}" width="{d["groove_relief_width"]*scale}" height="{gap*scale}" fill="{bg}" stroke="#c47731" stroke-width="2"/>'
        svg+=f'<rect x="{x0-d["groove_relief_cross_width"]*scale/2}" y="{y0+(centre-d["groove_relief_cross_length"]/2)*scale}" width="{d["groove_relief_cross_width"]*scale}" height="{d["groove_relief_cross_length"]*scale}" fill="none" stroke="#914e7d" stroke-width="2"/>'
    svg+='<text x="315" y="220" font-size="18">Teal ribs bridge across</text><text x="315" y="247" font-size="18">the trough first</text>'
    svg+=f'<text x="315" y="325" font-size="18">Orange opening:</text><text x="315" y="352" font-size="18">{d["groove_relief_width"]:g} × {gap:g} mm</text>'
    svg+=f'<text x="315" y="430" font-size="18">Purple opening:</text><text x="315" y="457" font-size="18">{d["groove_relief_cross_width"]:g} × {d["groove_relief_cross_length"]:g} mm</text>'
    svg+='<text x="580" y="155" font-size="21">Centre section along the track</text>'
    svg+='<text x="580" y="188" font-size="17">Depth enlarged for clarity</text>'
    points=[]
    for i in range(4):
        centre=(i+.5)*d['groove_relief_pitch']
        a,b=centre-gap/2,centre+gap/2
        c,e=centre-d['groove_relief_cross_length']/2,centre+d['groove_relief_cross_length']/2
        points.extend([[i*d['groove_relief_pitch'],0],[a,0],[a,d['groove_relief_step_height']],
            [c,d['groove_relief_step_height']],[c,d['groove_relief_depth']],[e,d['groove_relief_depth']],
            [e,d['groove_relief_step_height']],[b,d['groove_relief_step_height']],[b,0],[(i+1)*d['groove_relief_pitch'],0]])
    verts=' '.join(f'{580+x*46},{310+z*260}' for x,z in points)
    svg+=f'<polygon points="{verts} 1132,500 580,500" fill="#00b1b7" stroke="#243a3b"/>'
    notes=[]
    notes.append(f"Step heights: {d['groove_relief_step_height']:g} and {d['groove_relief_depth']:g} mm")
    notes.append(f"Pitch {d['groove_relief_pitch']:g} mm; transverse lands {d['groove_relief_land']:g} mm")
    notes.append("The nested openings turn the short bridge axis 90°")
    notes.append(f"First/last {d['groove_relief_end_margin']:g} mm of each arc stay smooth")
    for i,note in enumerate(notes): svg+=f'<text x="570" y="{550+29*i}" font-size="18">{note}</text>'
    svg+='<text x="35" y="695" font-size="17">Print model only. Inspect actual sliced paths as well as geometry; physical print improvement remains untested.</text>'
    svg+='<text x="35" y="735" font-size="15">AI-generated CAD drawing. Errors possible.</text></g></svg>'
    (Path(folder)/'groove_relief.svg').write_text(svg,encoding='utf-8')
