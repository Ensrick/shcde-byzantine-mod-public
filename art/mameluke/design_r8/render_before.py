import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk, render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());p=Path(m['source']);assert sha(p)==m['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b')
bpy.context.scene.render.use_motion_blur=False;bpy.context.scene.render.use_border=False
cam=gk.ensure_camera('Mameluke_R8_Review');gk.aim_camera(cam,Vector((0,-.33,1.99)),Vector((-.6,1,-.10)).normalized(),1.45)
p=H/'review/before_quarter.png';gk.render_png(cam,p,(720,800))
(H/'review/before_receipt.json').write_text(json.dumps({'source_sha256':m['source_sha256'],'path':str(p),'sha256':sha(p)},indent=2));print('## rendered frozen source quarter',flush=True)
