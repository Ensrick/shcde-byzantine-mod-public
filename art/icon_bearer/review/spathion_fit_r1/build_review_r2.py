"""Reproducible headless, static fit review on the approved idle source."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RECIPE = HERE
HERE = HERE / 'r2'
HERE.mkdir(exist_ok=True)
sys.path.insert(0,str(RECIPE))
from fit_adapter_r2 import fit, REPO
SOURCE = Path(r'D:\CodexArtReviews\icon_bearer_idle_r89\icon_bearer_idle_r89_LOCAL.blend')
SOURCE_SHA = 'c4e97791e17ac8c180884ab502967636128a77d6d4204d802ab6d459f943c218'
ASSET = REPO/'art/shared_gear/spathion_r1/byzantine_spathion_r1.blend'
OUT = Path(r'D:\CodexArtReviews\icon_bearer_spathion_fit_r2')
OUT.mkdir(exist_ok=True)
sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
sc=bpy.context.scene
sc.frame_set(265)
bpy.context.view_layer.update()

def data_signature(data):
    h=hashlib.sha256()
    if isinstance(data,bpy.types.Mesh):
        a=np.empty(len(data.vertices)*3,dtype=np.float32);data.vertices.foreach_get('co',a);h.update(a.tobytes())
        for field,seq,dtype in [('vertex_index',data.loops,np.int32),('loop_start',data.polygons,np.int32),
                               ('loop_total',data.polygons,np.int32),('material_index',data.polygons,np.int32),
                               ('use_smooth',data.polygons,np.bool_)]:
            a=np.empty(len(seq),dtype=dtype);seq.foreach_get(field,a);h.update(a.tobytes())
        for uv in data.uv_layers:
            a=np.empty(len(uv.data)*2,dtype=np.float32);uv.data.foreach_get('uv',a);h.update(a.tobytes())
        if data.shape_keys:
            for k in data.shape_keys.key_blocks:
                a=np.empty(len(k.data)*3,dtype=np.float32);k.data.foreach_get('co',a)
                h.update(k.name.encode());h.update(a.tobytes())
    elif isinstance(data,bpy.types.Action):
        for fc in data.fcurves:
            h.update(repr((fc.data_path,fc.array_index)).encode())
            for field in ['co','handle_left','handle_right']:
                a=np.empty(len(fc.keyframe_points)*2,dtype=np.float32)
                fc.keyframe_points.foreach_get(field,a);h.update(a.tobytes())
            a=np.empty(len(fc.keyframe_points),dtype=np.int32)
            fc.keyframe_points.foreach_get('interpolation',a);h.update(a.tobytes())
    return h.hexdigest()

print('CHECK_BEGIN',flush=True)
protected_meshes={m.name:data_signature(m) for m in bpy.data.meshes}
print('CHECK_MESHES',len(protected_meshes),flush=True)
protected_actions={a.name:data_signature(a) for a in bpy.data.actions}
print('CHECK_ACTIONS',len(protected_actions),flush=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
protected_pose={p.name:[list(r) for r in p.matrix_basis] for p in rig.pose.bones}
protected_rest={b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}
old_sword=bpy.data.objects['IB_Spathion']; old_sheath=bpy.data.objects['IB_Scabbard']
old_visibility=(old_sword.hide_render,old_sheath.hide_render)
sc.render.engine='CYCLES';sc.cycles.samples=20;sc.cycles.device='CPU'
sc.render.resolution_x=600;sc.render.resolution_y=800;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=True
sc.render.threads_mode='FIXED';sc.render.threads=8
cam=sc.camera

def render(name,az,el=12,target=(.08,0,1.30),scale=3.50):
    a,e=math.radians(az),math.radians(el);t=Vector(target)
    cam.data.type='ORTHO';cam.data.ortho_scale=scale
    cam.location=t+12*Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(HERE/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('REVIEW_RENDERED',name,flush=True)

render('before_front',0)
kit,calibration=fit()
for name,az in [('front',0),('three_quarter',35),('right',-90),('left',90),('back',180)]:render(name,az)
palm=Vector(calibration['palm_world_m'])
render('grip_close',-40,18,palm,.42)
mouth=old_sheath.matrix_world@Vector(calibration['old_sheath_mouth_local_m'])
render('hip_close',105,18,mouth-Vector((0,0,.25)),1.0)

assert protected_meshes=={n:data_signature(bpy.data.meshes[n]) for n in protected_meshes}
assert protected_actions=={n:data_signature(bpy.data.actions[n]) for n in protected_actions}
assert protected_pose=={p.name:[list(r) for r in p.matrix_basis] for p in rig.pose.bones}
assert protected_rest=={b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}
draw=kit['drawn_root'];sheath=kit['sheathed_root']
assert (draw.matrix_world.translation-palm).length<1e-6
assert ((sheath.matrix_world@Vector((0,0,.096)))-mouth).length<1e-6
assert sha(SOURCE)==SOURCE_SHA
render('game_angle',0,30)
sc.render.filepath='';sc.frame_set(265)
candidate=OUT/'icon_bearer_spathion_fit_r2_LOCAL.blend'
assert not candidate.exists(),'Refuse overwrite of existing proposal'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
receipt=dict(state='PROPOSED static 3D fit; author review pending, not installed',
             source=str(SOURCE),source_sha256=SOURCE_SHA, asset=str(ASSET),asset_sha256=sha(ASSET),
             candidate=str(candidate),candidate_sha256=sha(candidate),frame=265,
             protected_mesh_count=len(protected_meshes),protected_action_count=len(protected_actions),
             protected_bone_count=len(protected_pose), calibration=calibration,
             check_coverage='Single relaxed-idle frame. Exact original mesh/shape-key/UV, action-channel, rig rest and pose preservation. Palm/mouth anchors.',
             pending=['Author static fit review','Complete actions and contacts','Death/drop/visibility integration','Sprite export and installation'],
             changed=['New R11 sword/scabbard appended at unit scale1','Old gear hidden as intact animation mounts in isolated proposal'])
(HERE/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('FIT_REVIEW_SAVED',str(candidate),flush=True)
