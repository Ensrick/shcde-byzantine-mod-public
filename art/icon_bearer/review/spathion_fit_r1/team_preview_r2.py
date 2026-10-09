"""3D palette preview, using the established .94 mask/.374 cloth scale.

Temporary presentation changes only; never save over the neutral fit scene.
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent/'r2'
receipt=json.loads((HERE/'receipt.json').read_text())
SOURCE=Path(receipt['candidate'])
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==receipt['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
sc=bpy.context.scene;sc.frame_set(265)
mats=bpy.data.materials
rgb=np.array((.800,.109,.219))
srgb=(1-.94)+.94*rgb
factor=np.where(srgb>.04045,((srgb+.055)/1.055)**2.4,srgb/12.92)*.374
for name in ('IB_Skirt_Solid_Team','IB_Banner_Team','IB_R41_Team_Wool'):
    mats[name].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=tuple(.42*factor)+(1,)
for name in ('IB_R35_Team_Lower_Sleeves','IB_R35_Team_Upper_Sleeves'):
    mats[name].node_tree.nodes[mats[name]['team_tint_node']].inputs[1].default_value=tuple(factor)
plume=mats['IB_Plume_Team_Horsehair'];nt=plume.node_tree
bs=nt.nodes['Principled BSDF'];tex=bs.inputs['Base Color'].links[0].from_node
tex.image=bpy.data.images[dict(plume['team_images'])['sample']]
dark=nt.nodes.new('ShaderNodeMix');dark.data_type='RGBA';dark.blend_type='MULTIPLY'
dark.inputs['Factor'].default_value=1.;dark.inputs[7].default_value=(.374,.374,.374,1)
nt.links.new(tex.outputs['Color'],dark.inputs[6]);nt.links.new(dark.outputs[2],bs.inputs['Base Color'])
sc.cycles.samples=24;sc.render.threads_mode='FIXED';sc.render.threads=4
cam=sc.camera
def render(name,az,el=12):
    a,e=math.radians(az),math.radians(el);target=Vector((.08,0,1.30))
    cam.location=target+12*Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=3.50
    sc.render.filepath=str(HERE/(name+'.png'));bpy.ops.render.render(write_still=True)
    print('TEAM_PREVIEW',name,flush=True)
kit=bpy.data.collections['IB_Spathion_R11_Proposed']
new=[o for o in kit.objects if o.type=='MESH' and not o.hide_render]
old=[bpy.data.objects[n] for n in ('IB_Spathion','IB_Scabbard')]
for o in new:o.hide_render=True
for o in old:o.hide_render=False
render('red_before_front',0)
for o in old:o.hide_render=True
for o in new:o.hide_render=False
for name,az in [('red_front',0),('red_quarter',35),('red_side',-90)]:render(name,az)
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==receipt['candidate_sha256']
(HERE/'team_preview.json').write_text(json.dumps(dict(state='presentation only, not game validation',
    candidate_sha256=receipt['candidate_sha256'],team='red',mask_strength=.94,cloth_scale=.374,
    neutral=.42,frames=[265],angles=[0,35,-90],scene_saved=False),indent=2))
