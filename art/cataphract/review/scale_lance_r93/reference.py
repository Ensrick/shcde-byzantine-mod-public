from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
rec=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text());p=R/rec['scene'];assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']
for m in cape.modifiers:m.show_viewport=m.show_render=False
bpy.context.view_layer.update();a=gk.world_mesh(cape)[0];assert a.shape==(285,3)
np.savez_compressed(W/'appearance_reference.npz',cape=a,chest=np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix))
(H/'appearance_reference.json').write_text(json.dumps({'source':rec['scene'],'sha256':rec['scene_sha256'],'frame':0,'vertices':285},indent=2)+'\n')
print('## R93 primary appearance reference captured',flush=True)
