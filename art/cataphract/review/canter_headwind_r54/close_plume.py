"""Plume detail camera on the saved R54 preview (same framing as R53 close_plume.py)."""
import bpy,json,hashlib,numpy as np,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
r=json.loads((H/'preview_scene.json').read_text(encoding='utf-8'));assert hashlib.sha256(Path(r['scene']).read_bytes()).hexdigest()==r['sha256']
bpy.ops.wm.open_mainfile(filepath=r['scene']);sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];scene=bpy.context.scene;cam=scene.camera
q=np.load(W/'cloth_loop.npz')['Cataphract_Plume'];target=Vector((q.min(axis=(0,1))+q.max(axis=(0,1)))*.5)
checks=[];out=W/'frames/plume_close';out.mkdir(parents=True,exist_ok=True)
for phase in range(0,128,2):
 scene.frame_set(phase);bpy.context.view_layer.update();before={o.name:{b.name:b.matrix.copy() for b in o.pose.bones} for o in [rig,horse]}
 gk.aim_camera(cam,target,(1,0,-.08),.95);gk.render_png(cam,out/f'p{phase:03d}.png',(480,480));bpy.context.view_layer.update()
 drift=max(max(abs(o.pose.bones[n].matrix[i][j]-m[i][j]) for i in range(4) for j in range(4)) for o in [rig,horse] for n,m in before[o.name].items());assert drift<2e-6
 checks.append({'phase':phase,'pose_drift':drift});print('## plume detail',phase+2,'of 128',flush=True)
(H/'plume_detail_check.json').write_text(json.dumps({'source_scene_sha256':r['sha256'],'checks':checks,'source_unchanged':hashlib.sha256(Path(r['scene']).read_bytes()).hexdigest()==r['sha256']},indent=2),encoding='utf-8')
