"""Smaller hilt and requested sheath review, from frozen R2 fit."""
import ast
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
RECIPE=Path(__file__).resolve().parent
sys.path.insert(0,str(RECIPE))
from hilt_adjust_r3 import adjust
HERE=RECIPE/'r3';HERE.mkdir(exist_ok=True)
R2=json.loads((RECIPE/'r2/receipt.json').read_text())
SOURCE=Path(R2['candidate'])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE)==R2['candidate_sha256']
assert sha(R2['asset'])==R2['asset_sha256']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
sc=bpy.context.scene;sc.frame_set(265);bpy.context.view_layer.update()
# Frozen hash implementation from the previous recipe; extract the function
# only, so importing it cannot open/rebuild another review or overwrite files.
tree=ast.parse((RECIPE/'build_review_r2.py').read_text())
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='data_signature'],type_ignores=[]),'<R2 signature>', 'exec'))
allowed={bpy.data.objects[p+'_Continuous_rounded_grip_and_pommel'].data.name for p in ('Drawn','Sheathed')}
meshes={m.name:data_signature(m) for m in bpy.data.meshes if m.name not in allowed}
actions={a.name:data_signature(a) for a in bpy.data.actions}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
pose={p.name:[list(r) for r in p.matrix_basis] for p in rig.pose.bones}
rests={b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}
anchors={n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in
         ('SPATHION_DRAWN__grip_origin','SPATHION_SHEATHED__mouth_grip_origin')}
col=bpy.data.collections['IB_Spathion_R11_Proposed']
transforms={o.name:[list(r) for r in o.matrix_basis] for o in col.objects}
sc.cycles.samples=24;sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=4
sc.render.resolution_x=700;sc.render.resolution_y=900;sc.render.resolution_percentage=100
cam=sc.camera
def render(name,az,el,target,scale):
    a,e=math.radians(az),math.radians(el);t=Vector(target)
    cam.data.type='ORTHO';cam.data.ortho_scale=scale
    cam.location=t+12*Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(HERE/(name+'.png'));bpy.ops.render.render(write_still=True)
    print('R3_REVIEW',name,flush=True)

palm=Vector(R2['calibration']['palm_world_m'])
render('grip_before',-40,18,palm,.48)
edit=adjust()
render('grip_after',-40,18,palm,.48)
render('grip_other_side',50,18,palm,.48)
# Source sheath itself is unchanged; four isolated views show its actual
# geometry, with blade/hilt hidden in the unit's drawn-sword state.
root=bpy.data.objects['SPATHION_SHEATHED__mouth_grip_origin']
sheath_names={n for n in ('Sheathed_Brass_chape','Sheathed_Leather_over_wood_core',
    'Sheathed_Lower_brass_suspension_band','Sheathed_Lower_suspension_ring',
    'Sheathed_Upper_brass_suspension_band','Sheathed_Upper_leather_hanger','Sheathed_Upper_suspension_ring')}
hidden={o.name:o.hide_render for o in sc.objects}
old=root.matrix_world.copy()
for o in sc.objects:
    if o.type in ('MESH','CURVE') and o.name not in sheath_names and o.name!='Ground':o.hide_render=True
root.matrix_world=__import__('mathutils').Matrix.Translation((0,0,.99))@__import__('mathutils').Matrix.Rotation(math.pi,4,'X')
bpy.context.view_layer.update()
for name,az in [('sheath_front',0),('sheath_oblique',35),('sheath_side',90),('sheath_back',180)]:
    render(name,az,10,(0,0,.49),1.10)
render('sheath_opening',25,42,(0,0,.86),.30)
render('sheath_rings',50,12,(0,0,.60),.59)
render('sheath_tip',30,10,(0,0,.12),.20)
root.matrix_world=old
for n,v in hidden.items():bpy.data.objects[n].hide_render=v
bpy.context.view_layer.update()
mouth=bpy.data.objects['IB_Scabbard'].matrix_world@Vector(R2['calibration']['old_sheath_mouth_local_m'])
render('sheath_on_hip',105,18,mouth-Vector((0,0,.22)),1.06)

# Inspection transforms belong only to the temporary presentation. Realize the
# actual unit afresh; never round-trip a fitted root through a world-space pose.
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
sc=bpy.context.scene;sc.frame_set(265);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
assert edit==adjust()

assert meshes=={n:data_signature(bpy.data.meshes[n]) for n in meshes}
assert actions=={n:data_signature(bpy.data.actions[n]) for n in actions}
assert pose=={p.name:[list(r) for r in p.matrix_basis] for p in rig.pose.bones}
assert rests=={b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}
assert max(abs(v-w) for n,rows in anchors.items() for row,newrow in zip(rows,bpy.data.objects[n].matrix_world) for v,w in zip(row,newrow))<1e-6
for n,before in transforms.items():
    if 'Pommel_rivet_' not in n:assert before==[list(r) for r in bpy.data.objects[n].matrix_basis],n
assert sha(SOURCE)==R2['candidate_sha256'] and sha(R2['asset'])==R2['asset_sha256']
OUT=Path(r'D:\CodexArtReviews\icon_bearer_spathion_fit_r3');OUT.mkdir(exist_ok=True)
candidate=OUT/'icon_bearer_spathion_fit_r3_LOCAL.blend'
assert not candidate.exists()
sc.render.filepath='';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt=dict(state='PROPOSED; author review pending; not installed',author_report='The grip is a bit too large/long',
    source=str(SOURCE),source_sha256=R2['candidate_sha256'],candidate=str(candidate),candidate_sha256=sha(candidate),
    asset=R2['asset'],asset_sha256=R2['asset_sha256'],frame=265,edit=edit,
    protected_meshes=len(meshes),protected_actions=len(actions),protected_bones=len(pose),
    check_coverage='Static equipped pose; unchanged non-hilt mesh/UV/shape keys, actions, rig rest/pose, grip and mouth frames. Shared asset/previous fit unchanged.',
    pending=['Author smaller-grip review','Complete action/clearance checks','Visibility routing','Sprite export/install'])
(HERE/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('R3_SAVED',str(candidate),flush=True)
