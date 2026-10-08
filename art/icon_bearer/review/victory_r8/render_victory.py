"""Fixed multi-angle production-material review; source scenes remain read only."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'art/tools'))
import anim_cookbook as ac
ap=argparse.ArgumentParser()
ap.add_argument('--out', required=True)
ap.add_argument('--probe', action='store_true')
ap.add_argument('--body-only', action='store_true')
ap.add_argument('--step', type=int, default=2)
ap.add_argument('--settle', type=int, default=45)
ap.add_argument('--banner-close', action='store_true')
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
OUT=Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
folder=Path(bpy.data.filepath).parent
rep=json.loads((folder/('body_receipt.json' if a.body_only else 'receipt.json')).read_text(encoding='utf-8'))
expected=rep['body_sha256'] if a.body_only else rep['candidate_sha256']
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==expected
sc=bpy.context.scene; rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
ac.play(rig,bpy.data.actions[rep['action']])
names=set() if a.body_only else {r['object'] for r in rep['native_cloths']}
for o in bpy.data.objects:
    if o.get('collision_source'): o.hide_viewport=True
    for m in o.modifiers:
        if m.type=='CLOTH': m.show_viewport=m.show_render=o.name in names
    if o.hide_render and any(m.type=='CLOTH' for m in o.modifiers): o.hide_viewport=True
    if a.body_only and any(s in o.name for s in ('Cape_Display','IB_R85_Cape','IB_R84_Native_', 'Conforming_Eagle_Print')):
        o.hide_render=True
sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True;sc.cycles.use_animated_seed=False
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
assert any(d.type=='OPTIX' for d in prefs.devices), 'No OptiX device'
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU'
# Approved R96 game multiply, mask1.0 and .374 linear team albedo scale.
lin=lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
k=[.374*lin(c) for c in (.800,.109,.219)]
for n in ('IB_Skirt_Solid_Team','IB_Banner_Team','IB_R41_Team_Wool'):
    bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*(0.42*x for x in k),1)
for n in ('IB_R35_Team_Lower_Sleeves','IB_R35_Team_Upper_Sleeves'):
    m=bpy.data.materials[n];m.node_tree.nodes[m['team_tint_node']].inputs[1].default_value=k
m=bpy.data.materials['IB_Plume_Team_Horsehair'];nt=m.node_tree
tex=nt.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node
tex.image=bpy.data.images[dict(m['team_images'])['neutral']]
mul=nt.nodes.new('ShaderNodeMix');mul.data_type='RGBA';mul.blend_type='MULTIPLY';mul.inputs['Factor'].default_value=1
mul.inputs[7].default_value=(*k,1);nt.links.new(tex.outputs['Color'],mul.inputs[6]);nt.links.new(mul.outputs[2],nt.nodes['Principled BSDF'].inputs['Base Color'])
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=360,480,100
sc.render.image_settings.file_format='PNG'
TARGET,ORTHO=Vector((.10,-.02,1.50)),3.7
views=[('quarter',-35,8),('side',-90,4),('rear',160,8),('game',-35,30)]
if a.banner_close:
    TARGET,ORTHO=Vector((.40,.03,2.20)),1.65
    sc.render.resolution_x,sc.render.resolution_y=432,576
    views=[('banner',-35,8)]
first,last=rep['frames']['review'] if a.body_only else rep['frames']['review_cycle']
if not a.body_only:last+=a.settle
frames=[first,first+18,first+36,first+54,first+72,last] if a.probe else list(range(first,last+1,a.step))
if frames[-1]!=last:frames.append(last)
for name,az,el in views:
    az,el=math.radians(az),math.radians(el)
    sc.camera.location=TARGET+12*Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
    sc.camera.rotation_euler=(TARGET-sc.camera.location).to_track_quat('-Z','Y').to_euler()
    sc.camera.data.type='ORTHO';sc.camera.data.ortho_scale=ORTHO
    for i,f in enumerate(frames):
        sc.frame_set(f);bpy.context.view_layer.update()
        sc.render.filepath=str(OUT/f'{name}_{i:03}.png');bpy.ops.render.render(write_still=True)
    print('## victory rendered',name,flush=True)
(OUT/'render_receipt.json').write_text(json.dumps({'candidate_sha256':expected,'action':rep['action'],'frames':frames,'fps':30,'step':a.step,
    'views':views,'body_only':a.body_only,'method':'Cycles OptiX12 samples/source production lighting, approved R96 full-mask red multiply .374; no source save.'},indent=2),encoding='utf-8')
