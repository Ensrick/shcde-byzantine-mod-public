"""Matched pre-full-suit lamellar anatomy review, no source changes."""
from pathlib import Path
import bpy,json,sys
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')];import guard as g,idle as old
A=json.loads((H.parent/'design_r88/scene_receipt.json').read_text());path=A['source_scene'];assert g.sha(path)==A['source_sha256']
bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,12);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
cam=old.gk.ensure_camera('R91 original body relationship');rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];target=rig.matrix_world@rig.pose.bones['Head'].head+Vector((0,0,-.015))
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r91/diagnostic');O.mkdir(parents=True,exist_ok=True);rows=[]
for n,d in [('lamellar_right',(1,0,-.06)),('lamellar_left',(-1,0,-.06)),('lamellar_quarter',(-.7,1,-.20))]:
 old.gk.aim_camera(cam,target,d,.96);p=O/(n+'.png');assert not p.exists();old.gk.render_png(cam,p,(640,640));rows.append(dict(name=n,file=str(p),sha256=g.sha(p)));print('## Original lamellar matched view',n,flush=True)
(H/'before_receipt.json').write_text(json.dumps(dict(scene=path,source_sha256=A['source_sha256'],rows=rows,target=list(target),scope='Actual pre-full-suit native, same frame/head/pose/orthographic framing as R89/R90, sprite lights Cycles12.',author_review='pending'),indent=2))
