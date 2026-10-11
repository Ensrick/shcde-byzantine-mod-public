from pathlib import Path
import bpy,json,sys
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old,fit
A=json.loads((H.parent/'design_r89/scene_receipt.json').read_text());assert g.sha(A['scene'])==A['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=A['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
receipt=fit.apply(bpy,json.loads((H.parent/'design_r90/probe.json').read_text()))
print('## R91 trial fitting',json.dumps({k:v for k,v in receipt.items() if k not in ['changed','original_coordinates','cap_ids']}),flush=True)
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r91/trial');O.mkdir(parents=True,exist_ok=True)
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,12);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
cam=old.gk.ensure_camera('R91 upper fit trial');rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];target=rig.matrix_world@rig.pose.bones['Head'].head+Vector((0,0,-.015))
rows=[]
for n,d in [('front',(0,1,-.06)),('right',(1,0,-.06)),('left',(-1,0,-.06)),('back',(0,-1,-.06)),('quarter',(-.7,1,-.20))]:
 old.gk.aim_camera(cam,target,d,.96);p=O/(n+'.png');assert not p.exists();old.gk.render_png(cam,p,(640,640));rows.append(dict(name=n,file=str(p),sha256=g.sha(p)));print('## R91 trial view',n,flush=True)
(H/'trial_receipt.json').write_text(json.dumps(dict(source_scene=A['scene'],source_sha256=A['scene_sha256'],fit=receipt,rows=rows,scope='In-memory R89 upper-outfit trial, no source save. Native Cycles12 sprite lights; not yet accepted.'),indent=2))
