"""Rear-quarter close-up exposes plume lateral flex hidden in side profile."""
import bpy,json,hashlib,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52')
r=json.loads((H/'preview_scene.json').read_text(encoding='utf-8'))
assert hashlib.sha256(Path(r['scene']).read_bytes()).hexdigest()==r['sha256']
bpy.ops.wm.open_mainfile(filepath=r['scene'])
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import gear_kit as gk,safe_pose
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
setup=json.loads(rig['cataphract_arm_guard_setup']);cam=bpy.context.scene.camera
import numpy as np
q=np.load(W/'cloth_loop.npz')['Cataphract_Plume'];target=(q.max(axis=(0,1))+q.min(axis=(0,1)))*.5;target[2]-=.06
out=W/'frames/plume_quarter';out.mkdir(parents=True,exist_ok=True);checks=[]
for phase in range(0,128,2):
    bpy.context.scene.frame_set(phase);bpy.context.view_layer.update();guard=safe_pose.require_safe(rig,setup)
    before={o.name:{b.name:b.matrix.copy() for b in o.pose.bones} for o in [rig,horse]}
    gk.aim_camera(cam,Vector(target),(.45,-1,-.12),.82)
    gk.render_png(cam,out/f'p{phase:03d}.png',(480,480));bpy.context.view_layer.update()
    drift=max(max(abs(o.pose.bones[n].matrix[i][j]-m[i][j]) for i in range(4) for j in range(4)) for o in [rig,horse] for n,m in before[o.name].items())
    assert drift<2e-6;checks.append({'phase':phase,'guard':guard,'pose_drift':drift})
    print('## R52 plume quarter',phase+2,'of 128',flush=True)
(H/'quarter_render_check.json').write_text(json.dumps({'scene_sha256':r['sha256'],'render_checks':checks,'frames':64,'preview_fps':20,'resolution':[480,480]},indent=2),encoding='utf-8')
