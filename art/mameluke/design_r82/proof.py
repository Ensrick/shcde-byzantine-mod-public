from pathlib import Path
import sys,json
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());I=json.loads((H/'intake.json').read_text());O=Path(I['output'])
assert not json.loads((H/'saved_contacts.json').read_text())['failed']
cfg=json.loads((a.R/'art/hoplite/sprites/sprite_config.json').read_text())
for tag,path,digest in [('before',I['source_scene'],I['source_sha256']),('after',S['scene'],S['scene_sha256'])]:
 assert a.sha(path)==digest;bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;a.old.rs.setup_render(cfg,8);a.old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2;cam=a.old.gk.ensure_camera('Mameluke_R82_Proof')
 for phase in [0,8,24]:
  s.frame_set(phase+1);bpy.context.view_layer.update()
  for view,d in [('right',(1,0,-.22)),('back',(0,-1,-.22)),('front',(0,1,-.22))]:
   a.old.gk.aim_camera(cam,(0,.12,1.3),d,3.4);a.old.gk.render_png(cam,O/'proof'/f'{tag}_{view}_{phase:02d}.png',(640,640))
 print('## rear proof rendered',tag,flush=True)
