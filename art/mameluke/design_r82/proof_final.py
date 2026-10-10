"""Reuse hashed unchanged source proof; render corrected gold-trim candidate."""
from pathlib import Path
import sys,json,hashlib
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());I=json.loads((H/'intake.json').read_text());O=Path(I['output']);C=json.loads((H/'saved_contacts.json').read_text());assert C['scene_sha256']==S['scene_sha256'] and not C['failed'];assert a.sha(S['scene'])==S['scene_sha256']
prior=json.loads((H/'front_trim_visual_failure/proof_media_receipt.json').read_text())
for phase in [0,8,24]:
 for view in ['right','back','front']:
  p=O/'proof'/f'before_{view}_{phase:02d}.png';assert a.sha(p)==prior['source_png_sha256'][str(p)]
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;cfg=json.loads((a.R/'art/hoplite/sprites/sprite_config.json').read_text());a.old.rs.setup_render(cfg,8);a.old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2;cam=a.old.gk.ensure_camera('Mameluke_R82_Proof')
for phase in [0,8,24]:
 s.frame_set(phase+1);bpy.context.view_layer.update()
 for view,d in [('right',(1,0,-.22)),('back',(0,-1,-.22)),('front',(0,1,-.22))]:
  a.old.gk.aim_camera(cam,(0,.12,1.3),d,3.4);a.old.gk.render_png(cam,O/'proof'/f'after_{view}_{phase:02d}.png',(640,640))
print('## gold trim native proof rendered; source proof hashes preserved',flush=True)
