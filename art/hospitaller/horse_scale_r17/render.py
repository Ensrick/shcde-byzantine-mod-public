"""Fixed world-scale cameras for honest rider/horse proportion comparisons."""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'));sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import selection
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2]);mode=sys.argv[sys.argv.index('--')+3]
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
scene.cycles.device='CPU';scene.cycles.samples=32;scene.cycles.use_adaptive_sampling=False;scene.cycles.seed=0
scene.render.film_transparent=True;scene.render.dither_intensity=0
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
assert scene.render.engine=='CYCLES' and scene.view_settings.view_transform=='Standard'
assert scene.view_settings.look=='None' and scene.view_settings.exposure==0
bank=json.loads(scene['r12_bank']);base={o.name:o.hide_render for o in scene.objects}
views={
    'mounted':(math.pi/4,(0,-.22,1.82),4.4,18,900,'equipped'),
    'front':(0,(0,-.22,1.82),4.4,8,900,'equipped'),
    'left':(math.pi/2,(0,-.22,1.82),4.4,8,900,'equipped'),
    'right':(-math.pi/2,(0,-.22,1.82),4.4,8,900,'equipped'),
    'back':(math.pi,(0,-.22,1.82),4.4,8,900,'equipped'),
    'saddle':(1.35,(0,-.15,1.42),2.3,12,900,'cutaway'),
    'feet_left':(math.pi/2,(.32,-.15,1.00),1.55,8,900,'cutaway'),
    'feet_right':(-math.pi/2,(-.32,-.15,1.00),1.55,8,900,'cutaway'),
    'native':(math.pi/4,(0,-.2,1.85),300/57.37,30,300,'equipped'),
    'native_side':(math.pi/2,(0,-.2,1.85),300/57.37,30,300,'equipped'),
}
jobs={'smoke':['mounted','left','feet_left','feet_right'],'review':list(views)}[mode]


def render(name,stage):
    angle,target,scale,elev,size,scope=views[name];target=Vector(target)
    direction=Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(elev)))).normalized()
    scene.camera.location=target+direction*16;scene.camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=scale;scene.render.resolution_x=scene.render.resolution_y=size
    scene.render.filepath=str(out/f'{stage}_{name}.png');bpy.ops.render.render(write_still=True)


for name in jobs:
    for obj in scene.objects:
        obj.hide_render=base[obj.name]
    selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
    if views[name][-1]=='cutaway':
        for key in ('Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape'):
            bpy.data.objects[bank['copies'][key]].hide_render=True
        for shield in bank['shields'].values():
            bpy.data.objects[shield].hide_render=True
        for strap in json.loads(scene['r14_straps']):
            bpy.data.objects[strap].hide_render=True
    render(name,'neutral');saved=[]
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
    render(name,'mask')
    for mat,output,original,emission in saved:
        mat.node_tree.links.new(original,output.inputs['Surface']);mat.node_tree.nodes.remove(emission)
(out/'render_receipt.json').write_text(json.dumps(dict(state='PROPOSED',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    engine='CYCLES',device='CPU',samples=32,adaptive_sampling=False,seed=0,view_transform='Standard',look='None',exposure=0,
    inherited_lighting=True,paired_jobs=len(jobs),jobs=jobs,views=views,fixed_world_scale=True,native_pixels_per_metre=57.37,
    cutaways='Hide cloak, mantle and shield only for saddle/boot diagnostics; not the equipped look.'),indent=2))
print(json.dumps(dict(mode=mode,jobs=len(jobs))),flush=True)
