"""Rebuild the rail demonstration scenes from unchanged production STL meshes."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
DATA=json.loads((ROOT/'presentation/project.json').read_text(encoding='utf-8'))
P=DATA['scene_parameters']
RAW=ROOT/'presentation/raw'
SCENES=ROOT/'presentation/scenes'
RAW.mkdir(parents=True,exist_ok=True)
SCENES.mkdir(parents=True,exist_ok=True)
PREFIX='oopp_part_wheel_rail_threaded_rod_'
STRAIGHT64=PREFIX+'rail_length_4_width_5_height_filament_reel_64_mm_track_spacing'
STRAIGHT60=PREFIX+'rail_length_4_width_5_height'
CORNER=PREFIX+'corner_version_1_filament_reel_64_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_mounting_tabs'
OBJECTS=[]


def configure_render_device(scene,**kwargs):
    render_device=kwargs.get('render_device','OPTIX')
    scene.cycles.device='CPU'
    try:
        preferences=bpy.context.preferences.addons['cycles'].preferences
        preferences.compute_device_type=render_device
        preferences.get_devices()
        for device in preferences.devices:
            device.use=device.type==render_device
        if any(device.use for device in preferences.devices):
            scene.cycles.device='GPU'
    except Exception as error:
        print('GPU selection unavailable; using CPU:',error,flush=True)
    print('Scene render device:',scene.cycles.device,flush=True)


def material(name,hexcolour,metallic=0,roughness=.4):
    rgb=[int(hexcolour[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    value=bpy.data.materials.new(name)
    value.diffuse_color=(*rgb,1)
    value.use_nodes=True
    shader=value.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Metallic'].default_value=metallic
    shader.inputs['Roughness'].default_value=roughness
    return value


def setup():
    global TEAL,BLACK,STEEL,FILAMENT,YELLOW
    bpy.ops.wm.read_factory_settings(use_empty=True)
    OBJECTS.clear()
    TEAL=material('OOBB teal PLA #00B1B7','#00B1B7')
    BLACK=material('Satin black PLA','#121212')
    STEEL=material('Satin steel','#A7ACB2',.85,.27)
    FILAMENT=material('Neutral illustrative filament','#B9B5AA')
    YELLOW=material('User-requested yellow hubs and indexes','#FEC601')


def record(obj,name,mat,role,**extra):
    obj.name=name
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj['role']=role
    for key,value in extra.items(): obj[key]=value
    OBJECTS.append(obj)
    return obj


def mesh(path,name,mat,role):
    bpy.ops.wm.stl_import(filepath=str(path))
    return record(bpy.context.object,name,mat,role,source=str(path.relative_to(ROOT)))


def production(part_id,name,pos=(0,0,0),yaw=0):
    obj=mesh(ROOT/'parts'/part_id/'3dpr.stl',name,TEAL,'printed_track')
    import_transform=Matrix.Rotation(math.pi,4,'X') if 'corner_version' in part_id else Matrix.Rotation(math.pi/2,4,'X')
    filename='corner_manifest.json' if 'corner_version' in part_id else 'rail_manifest.json'
    dimensions=json.loads((ROOT/'parts'/part_id/filename).read_text())['printable']
    import_transform.translation=Vector((0,0,dimensions['body_height'] if 'corner_version' in part_id else dimensions['length_mm']/2))
    obj.data.transform(import_transform.inverted())
    obj.location=pos
    obj.rotation_euler[2]=yaw
    obj['part_id']=part_id
    return obj


def cylinder(name,radius,depth,centre,mat,axis=(0,0,1),role='illustrative'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=radius,depth=depth,location=centre)
    obj=bpy.context.object
    obj.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return record(obj,name,mat,role)


def box(name,size,centre,mat,role='illustrative'):
    bpy.ops.mesh.primitive_cube_add(size=1,location=centre)
    obj=bpy.context.object
    obj.scale=size
    return record(obj,name,mat,role)


def nut(name,pos,yaw=0):
    obj=mesh(ROOT/'source_file/presentation/m6_nut_display.stl',name,STEEL,'hardware_nut')
    obj.rotation_euler=(-math.pi/2,0,yaw)
    obj.location=pos
    return obj


def rod(name,start,direction,length):
    direction=Vector(direction)
    start=Vector(start)
    obj=cylinder(name,2.64,length,start+direction*length/2,STEEL,axis=direction,role='hardware_rod')
    # A schematic 1 mm-pitch external thread, with the correct 6 mm envelope.
    curve=bpy.data.curves.new(name+' 1 mm pitch','CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=.23
    curve.bevel_resolution=1
    line=curve.splines.new('POLY')
    count=int(length*12)+1
    line.points.add(count-1)
    rotation=direction.to_track_quat('Z','Y')
    for index,point in enumerate(line.points):
        z=length*index/(count-1)
        angle=2*math.pi*z
        xyz=start+rotation@Vector((2.76*math.cos(angle),2.76*math.sin(angle),z))
        point.co=(*xyz,1)
    thread=bpy.data.objects.new(name+' schematic thread',curve)
    bpy.context.collection.objects.link(thread)
    thread.data.materials.append(STEEL)
    thread['role']='thread_detail'
    OBJECTS.append(thread)
    return obj


def track(exploded=False):
    production(CORNER,'R90 64 mm corner')
    for index in range(P['approach_sections']):
        offset=(index+1)*16 if exploded else 0
        production(STRAIGHT64,f'Approach rail {index+1}',(122,-37-index*74-offset,0))
    for index in range(P['exit_sections']):
        production(STRAIGHT64,f'Exit rail {index+1}',(-37-index*74-((index+1)*18 if exploded else 0),122,0),math.pi/2)


def hardware(captive=True,rods=True,retainers=True,prepared=False):
    if captive:
        for radius in (90,154):
            nut(f'Start captive nut R{radius}',(radius,15.4,7.5))
            nut(f'Finish captive nut R{radius}',(15.4,radius,7.5),-math.pi/2)
    if rods:
        shift=45 if prepared else 0
        for radius in (90,154):
            rod(f'Approach M6 rod R{radius}',(radius,-P['approach_sections']*74-6-shift,7.5),(0,1,0),P['rod_approach_length_mm'])
            rod(f'Exit M6 rod R{radius}',(-P['exit_sections']*74-6-shift,radius,7.5),(1,0,0),P['rod_exit_length_mm'])
    if retainers:
        for radius in (90,154):
            nut(f'Approach retaining nut R{radius}',(radius,-P['approach_sections']*74-5.2,7.5))
            nut(f'Exit retaining nut R{radius}',(-P['exit_sections']*74-5.2,radius,7.5),-math.pi/2)


def reel():
    # Source model: 200 mm OD, 67 mm overall; 3 mm flanges with 0.4 mm edge chamfers.
    # Flange centre planes are 64 mm apart. Raise its 2.2 mm flat running edge to
    # the R3.5 groove at x=+/-1.1 mm, without altering the catalogue geometry.
    lift=3.5-math.sqrt(3.5**2-1.1**2)
    obj=mesh(ROOT/'source_file/presentation/bambu_rsp001_working.stl',
        'Bambu Lab RSP001 - OOMP catalogue geometry',material('Bambu reusable spool ABS','#E3E1DB'),'catalogue_reel')
    obj.rotation_euler[1]=math.pi/2
    obj.location=(122-33.5,P['reel_position_y_mm'],13.75+100+lift)
    obj['oomp_id']='three_d_printer_filament_empty_bambu_lab_rsp001'
    return obj


def upturn(part_id,**kwargs):
    run=kwargs.get('straight_count',2)
    folder=ROOT/'parts'/part_id
    d=json.loads((folder/'rail_manifest.json').read_text())['printable']
    bend=mesh(folder/'3dpr.stl','Upturn',TEAL,'printed_track')
    bend['part_id']=part_id
    length=json.loads((ROOT/'parts'/STRAIGHT64/'rail_manifest.json').read_text())['printable']['length_mm']
    for i in range(run):
        production(STRAIGHT64,f'Approach {i+1}',(0,-(i+.5)*length,0))
    for x in d['rail_centres']:
        h=d['hole_centre_height']
        nut(f'Captive nut {x:g}',(x,d['nut_front']+.4,h))
        nut(f'Retaining nut {x:g}',(x,-length*run-5.2,h))
        rod(f'M6 rod {x:g}',(x,-length*run-7,h),(0,1,0),length*run+7+d['nut_front']+d['nut_depth']+2)
    reel().location=(-33.5,d['turn_tangent'],d['axis_height'])


def ring(name,inner,outer,width,centre,mat):
    vertices=[]
    faces=[]
    segments=128
    for x,radius in ((-width/2,outer),(width/2,outer),(-width/2,inner),(width/2,inner)):
        for index in range(segments):
            angle=index*math.tau/segments
            vertices.append((x,radius*math.cos(angle),radius*math.sin(angle)))
    for index in range(segments):
        j=(index+1)%segments
        faces.extend([(index,j,segments+j,segments+index),
            (2*segments+j,2*segments+index,3*segments+index,3*segments+j),
            (j,index,2*segments+index,2*segments+j),
            (segments+index,segments+j,3*segments+j,3*segments+index)])
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.update()
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location=centre
    return record(obj,name,mat,'illustrative_reel')


def car():
    for index in range(P['car_sections']):
        production(STRAIGHT60,f'60 mm straight {index+1}',(0,(index-(P['car_sections']-1)/2)*74,0))
    for x in (-30,30):
        end=P['car_sections']*74/2
        rod(f'Car track M6 rod {x}',(x,-end-6,7.5),(0,1,0),2*end+12)
        nut(f'Car track front nut {x}',(x,-end-5.2,7.5))
        nut(f'Car track rear nut {x}',(x,end,7.5))
    floor=13.75
    radius=P['wheel_rolling_radius_mm']
    axle_z=floor+radius
    for y in (-30,30):
        cylinder(f'Car axle {y}',3,72,(0,y,axle_z),STEEL,(1,0,0),'illustrative_car')
        bar=box(f'Car axle bearer {y}',(38,10,9),(0,y,axle_z+2),BLACK,'illustrative_car')
        for x in (-30,30):
            cylinder(f'Wheel hub {x} {y}',14,6,(x,y,axle_z),YELLOW,(1,0,0),'illustrative_wheel')
            bpy.ops.mesh.primitive_torus_add(major_segments=96,minor_segments=20,
                major_radius=radius-3,minor_radius=3,location=(x,y,axle_z),rotation=(0,math.pi/2,0))
            record(bpy.context.object,f'6 mm O-ring tyre {x} {y}',BLACK,'illustrative_wheel')
            cylinder(f'Small wheel index {x} {y}',1.1,.2,(x+(3.1 if x>0 else -3.1),y+8,axle_z+4),YELLOW,(1,0,0),'index')
    plate=mesh(ROOT/'source_file/presentation/oobb_plate_3x5x3.stl','OOBB 3 x 5 chassis',TEAL,'illustrative_car')
    plate.location.z=axle_z+6.5
    plate['source_credit']='oomlout/oomlout_oobb_part_plate_version_5'


def aim(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()


def finish(name,inventory=False,**kwargs):
    key_power=kwargs.get('key_power',16)
    fill_power=kwargs.get('fill_power',9)
    rim_power=kwargs.get('rim_power',16)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    corners=[obj.matrix_world@Vector(vertex) for obj in OBJECTS if obj.type=='MESH' for vertex in obj.bound_box]
    low=Vector([min(v[i] for v in corners) for i in range(3)])
    high=Vector([max(v[i] for v in corners) for i in range(3)])
    midpoint=(low+high)/2
    span=max(high-low)
    # One uniform mm-to-m conversion, preserving production mesh vertices.
    for obj in OBJECTS:
        obj.location*=.001
        obj.scale*=.001
    midpoint*=.001
    span*=.001
    scene.render.engine='CYCLES'
    scene.cycles.samples=20 if inventory else 40
    scene.cycles.use_denoising=True
    configure_render_device(scene)
    scene.render.resolution_x=900 if inventory else 1800
    scene.render.resolution_y=900 if inventory else 1250
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.film_transparent=True
    scene.view_settings.view_transform='AgX'
    scene.world=bpy.data.worlds.new('Warm studio')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.8,.8,.8,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.35
    if not inventory:
        floor=box('Studio floor',(max(span*30,5),)*2+(.002,),(midpoint.x,midpoint.y,-.001),material('Warm white background','#F6F4EF'),'setting')
        floor.is_shadow_catcher=True
    for label,offset,power in (('Key',(-2,-3,4),key_power),('Fill',(3,-1,2),fill_power),('Rim',(0,3,4),rim_power)):
        data=bpy.data.lights.new(label,'AREA')
        data.energy=power*(span/.35)**2
        data.shape='DISK'
        data.size=span*2.8
        obj=bpy.data.objects.new(label,data)
        scene.collection.objects.link(obj)
        obj.location=midpoint+Vector(offset)*span
        aim(obj,midpoint)
    data=bpy.data.cameras.new('Orthographic camera')
    data.type='ORTHO'
    data.clip_start=.0001
    cam=bpy.data.objects.new('Camera',data)
    scene.collection.objects.link(cam)
    scene.camera=cam
    view=(1.5,-2.2,1.5) if name=='hero_reel' else (1.35,-1.7,1.8)
    if name.startswith('reel_upturn_'):
        view=(3,-1.25,1.12)
    cam.location=midpoint+Vector(view)*span
    aim(cam,midpoint)
    bpy.context.view_layer.update()
    inv=cam.matrix_world.inverted()
    projected=[inv@(obj.matrix_world@Vector(v)) for obj in OBJECTS if obj.type=='MESH' and obj.get('role')!='setting' for v in obj.bound_box]
    sx=max(v.x for v in projected)-min(v.x for v in projected)
    sy=max(v.y for v in projected)-min(v.y for v in projected)
    cx=(max(v.x for v in projected)+min(v.x for v in projected))/2
    cy=(max(v.y for v in projected)+min(v.y for v in projected))/2
    cam.location+=cam.matrix_world.to_quaternion()@Vector((cx,cy,0))
    data.ortho_scale=max(sx,sy*scene.render.resolution_x/scene.render.resolution_y)*1.18
    counts={}
    for obj in OBJECTS:
        role=obj.get('role','other')
        counts[role]=counts.get(role,0)+1
    ddict_production_objects=[]
    for obj in OBJECTS:
        if obj.get('role')=='printed_track':
            ddict_production_objects.append({'name':obj.name,'part_id':obj.get('part_id'),'source':obj.get('source')})
    manifest={'name':name,'counts':counts,'bounds_mm':[list(low),list(high)],
        'render_settings':{'device':scene.cycles.device,'samples':scene.cycles.samples,
            'resolution':[scene.render.resolution_x,scene.render.resolution_y]},
        'production_objects':ddict_production_objects}
    (RAW/f'{name}.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    scene.render.filepath=str(RAW/f'{name}.png')
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENES/f'{name}.blend'))
    bpy.ops.render.render(write_still=True)
    print('Rendered rail scene '+name,flush=True)


def main():
    jobs=['hero_reel','hero_car','printed_details','step_1_prepare','step_2_nuts','step_3_join','step_4_finished',
          'part_rail','part_corner','part_rod1000','part_rod300','part_nut']
    turns=DATA.get('turn_examples',{})
    jobs.extend(turns)
    if '--' in sys.argv:
        requested=sys.argv[sys.argv.index('--')+1:]
        if requested: jobs=requested
    for name in jobs:
        setup()
        if name=='hero_car': car()
        elif name in turns: upturn(turns[name])
        elif name=='hero_reel': track();hardware();reel()
        elif name=='printed_details': track()
        elif name=='step_1_prepare': track(True);hardware(False,True,False,True)
        elif name=='step_2_nuts': track(True);hardware(True,True,False,True)
        elif name=='step_3_join': track();hardware(True,True,False)
        elif name=='step_4_finished': track();hardware()
        elif name=='part_rail': production(STRAIGHT64,'64 mm straight')
        elif name=='part_corner': production(CORNER,'64 mm R90 corner')
        elif name=='part_rod1000': rod('M6 x 1000 stock',(0,0,0),(0,1,0),1000)
        elif name=='part_rod300': rod('M6 x 300 stock',(0,0,0),(0,1,0),300)
        elif name=='part_nut': nut('M6 hex nut',(0,0,0))
        else: raise ValueError(name)
        finish(name,inventory=name.startswith('part_'))


if __name__=='__main__': main()
