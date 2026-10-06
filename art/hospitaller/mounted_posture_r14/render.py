"""Production-material static mounted fit from fixed, matched review cameras."""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here));sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import appearance
import selection
import fit
source,out=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:2]]
mode=sys.argv[sys.argv.index('--')+3]
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
for o in scene.objects:
    o.hide_viewport=False;o.hide_set(False)
bpy.context.view_layer.update()
bank=json.loads(scene['r12_bank'])
scene.cycles.device='CPU';scene.cycles.samples=32
scene.render.film_transparent=True;scene.render.dither_intensity=0
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
assert scene.render.engine=='CYCLES' and scene.view_settings.view_transform=='Standard'
assert scene.view_settings.look=='None' and scene.view_settings.exposure==0
views={
    'mounted':(.72,(0,-.2,1.4),3.15,18,850,'equipped'),
    'front':(0,(0,-.2,1.4),3.15,8,850,'equipped'),
    'left':(math.pi/2,(0,-.2,1.4),3.15,8,850,'equipped'),
    'right':(-math.pi/2,(0,-.2,1.4),3.15,8,850,'equipped'),
    'back':(math.pi,(0,-.2,1.4),3.15,8,850,'equipped'),
    'right_arm':(-.9,(0,-.13,1.75),1.48,8,850,'equipped'),
    'shield_back':(-2.42,(.26,-.12,1.67),1.5,12,850,'equipped'),
    'legs':(-1.35,(0,-.12,1.17),1.43,8,850,'equipped'),
    'legs_left':(1.35,(0,-.12,1.17),1.43,8,850,'equipped'),
    'shield_attachment':(2.80,(.36,-.20,1.70),1.06,28,850,'shield_attachment'),
    'unobstructed':(-.72,(0,-.13,1.65),1.9,8,850,'cutaway'),
    'head':(1.35,(0,-1.03,1.48),1.02,5,850,'horse_head'),
    'native':(math.pi/4,(0,-.2,1.7),300/57.37,30,300,'equipped'),
    'native_side':(math.pi/2,(0,-.2,1.7),300/57.37,30,300,'equipped'),
}
jobs={'smoke':['mounted','right','shield_back','legs'],
      'attachment':['mounted','left','legs','shield_attachment'],
      'attachment_detail':['shield_attachment'],
      'review':['mounted','front','left','right','back','right_arm','shield_back','legs','legs_left','unobstructed','head','shield_attachment'],
      'native':['native','native_side']}[mode]
base={o.name:o.hide_render for o in scene.objects}
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
_,_,regions=fit.body_regions(body)
arm,unused=fit.freeze_copy(body,'R14 review only | actual left arm cutaway')
body.hide_render=base[body.name]
import bmesh
bm=bmesh.new();bm.from_mesh(arm.data);bm.verts.ensure_lookup_table()
keep=regions['Left_arm']|regions['Left_hand']
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS')
bm.to_mesh(arm.data);bm.free();arm.data.update()
arm.hide_render=True;base[arm.name]=True


def render(name,stage,visibility):
    angle,target,scale,elevation,size,scope=views[name]
    body=bank['copies']['Hospitaller R11 | rider body']
    mantle=bank['copies']['Hospitaller R11 | shoulder mantle']
    cape=bank['copies']['Hospitaller R11 | back cape']
    for obj in scene.objects:
        obj.hide_render=visibility[obj.name]
        if scope=='cutaway' and (obj.name in [mantle,cape] or obj.name in bank['shields'].values() or 'enarme' in obj.name):
            obj.hide_render=True
        if scope=='shield_attachment' and obj.type=='MESH':
            obj.hide_render=obj.name not in [arm.name,bank['shields']['heater'],*json.loads(scene.get('r14_straps','[]'))]
        if scope=='horse_head' and obj.type=='MESH' and (
            obj.name in [body,mantle,cape,bank['helmet'],'Belt_Buckle']
            or obj.name in bank['shields'].values() or 'lance' in obj.name.lower() or 'enarme' in obj.name):
            obj.hide_render=True
    target=Vector(target)
    direction=Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(elevation)))).normalized()
    if scope=='shield_attachment':
        rear=bpy.data.objects[bank['shields']['heater']].matrix_world.to_3x3().col[1].normalized()
        direction=(rear+Vector((0,0,math.tan(math.radians(elevation))))).normalized()
    scene.camera.location=target+direction*16
    scene.camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=scale
    scene.render.resolution_x=scene.render.resolution_y=size
    scene.render.filepath=str(out/f'{stage}_{name}.png')
    bpy.ops.render.render(write_still=True)


for name in jobs:
    for obj in scene.objects:
        obj.hide_render=base[obj.name]
    selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
    visibility={o.name:o.hide_render for o in scene.objects}
    render(name,'neutral',visibility)
    saved=[]
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        output=next((n for n in nodes if n.type=='OUTPUT_MATERIAL'),None)
        if not output or not output.inputs['Surface'].is_linked:
            continue
        original=output.inputs['Surface'].links[0].from_socket
        emission=nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=(0,0,0,1)
        if mat.get('r11_team_mask_node'):
            links.new(nodes[mat['r11_team_mask_node']].outputs[0],emission.inputs['Color'])
        links.new(emission.outputs[0],output.inputs['Surface']);saved.append((mat,output,original,emission))
    render(name,'mask',visibility)
    for mat,output,original,emission in saved:
        mat.node_tree.links.new(original,output.inputs['Surface']);mat.node_tree.nodes.remove(emission)
(out/'render_receipt.json').write_text(json.dumps(dict(state='PROPOSED',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    engine='CYCLES',device='CPU',samples=32,view_transform='Standard',look='None',exposure=0,
    inherited_lighting=True,paired_jobs=len(jobs),jobs=jobs,views=views,native_pixels_per_metre=57.37),indent=2))
print(json.dumps(dict(jobs=jobs,mode=mode)),flush=True)
