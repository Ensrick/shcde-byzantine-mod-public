from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old,fit
S=json.loads((H.parent/'design_r89/scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
o=bpy.data.objects[fit.TORSO];probe=json.loads((H/'probe.json').read_text());ids=fit.selection(probe)
before=np.array([v.co[:] for v in o.data.vertices]);
for i in ids:o.data.vertices[i].co=fit.corrected(before[i])
o.data.update();bpy.context.view_layer.update()
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,16);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
cam=old.gk.ensure_camera('R90 existing neckline fit');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r90/trial');O.mkdir(parents=True,exist_ok=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];target=rig.matrix_world@rig.pose.bones['Head'].head+Vector((0,0,-.015))
for name,d in [('front',(0,1,-.06)),('side',(1,0,-.06)),('back',(0,-1,-.06)),('quarter',(-.7,1,-.20))]:
 old.gk.aim_camera(cam,target,d,.96);p=O/(name+'.png');assert not p.exists();old.gk.render_png(cam,p,(800,800));print('## local fit trial',name,flush=True)
