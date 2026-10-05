"""Rear-quarter close-up of the stowed original hilt, behind the shield."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H.parent/'design_r41'),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import common as c,gear_kit as gk,render_sprites as rs
m=json.loads((H/'manifest.json').read_text());v=m['variants'][0];bpy.ops.wm.open_mainfile(filepath=v['candidate'])
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;bpy.context.scene.render.use_border=False
cam=gk.ensure_camera('Mameluke_Stowed_Hilt_Review_R42');sword=bpy.data.objects[c.SWORD]
target=sword.matrix_world@Vector((-.065,0,0))
gk.aim_camera(cam,target,Vector((-1,-.9,-.6)).normalized(),.52)
dest=Path(m['review_directory'])/'gold_stowed_hilt.png';gk.render_png(cam,dest,(650,650))
(H/'hilt_media_receipt.json').write_text(json.dumps({'candidate_sha256':c.sha(v['candidate']),'view':str(dest),'sha256':c.sha(dest),'renderer':'Native Cycles16 rear quarter closeup, same source scene unchanged.'},indent=2)+'\n')
print('## R42 rendered stowed hilt rear detail',flush=True)
