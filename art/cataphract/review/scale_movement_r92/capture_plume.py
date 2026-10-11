"""Separate raw cage from evaluated subdivision; preserve both source observations."""
from pathlib import Path
import bpy,json,sys,numpy as np,shutil
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')];import gear_kit as gk,common as c
gait=sys.argv[-1];rec=json.loads((H/(gait+'_scene_receipt.json')).read_text());p=R/rec['motion_source'];assert c.sha(p)==rec['motion_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;plume=bpy.data.objects['R50_Physics_Cataphract_Plume'];mods=[(m,m.show_viewport,m.show_render) for m in plume.modifiers];raw=[];display=[]
for f in range(0,129,2):
 s.frame_set(f);bpy.context.view_layer.update();display.append(gk.world_mesh(plume)[0])
 for m,_,_ in mods:m.show_viewport=m.show_render=False
 bpy.context.view_layer.update();raw.append(gk.world_mesh(plume)[0])
 for m,v,r in mods:m.show_viewport=v;m.show_render=r
assert np.array(raw).shape==(65,52,3)
file=W/(gait+'_source_motion.npz');backup=W/(gait+'_source_motion_before_raw_cage.npz');assert not backup.exists();shutil.copy2(file,backup);old=np.load(file);data={k:old[k] for k in old.files};data['plume']=np.array(raw);data['plume_display']=np.array(display);np.savez_compressed(file,**data);print('## R92 captured raw52/display'+str(len(display[0]))+' plume points',gait,flush=True)
