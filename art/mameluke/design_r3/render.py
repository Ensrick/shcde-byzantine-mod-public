"""Original-material versus leather-material evidence, same lights and mesh."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());p=Path(m['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,24);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_Original_Armor_Review');receipt=[]
def render(name,d):
 gk.aim_camera(cam,Vector((0,-.32,1.84)),Vector(d).normalized(),.87)
 out=HERE/'review'/f'{name}.png';gk.render_png(cam,out,(750,700))
 receipt.append({'view':name,'path':str(out.relative_to(R)),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()});print('## rendered',name,flush=True)
armor=bpy.data.objects[m['active_armor']];leather=armor.data.materials[0]
armor.data.materials[0]=bpy.data.objects[m['original_cataphract_donor']].data.materials[0]
render('original_cataphract_material',(0,1,-.1))
armor.data.materials[0]=leather
render('dark_glossy_leather_front',(0,1,-.1))
render('dark_glossy_leather_quarter',(-.6,1,-.13))
render('dark_glossy_leather_rear',(0,-1,-.10))
(HERE/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'views':receipt,'renderer':'Cycles 24 samples, production hoplite-b lighting, Standard transform; original and leather proof use the same mesh, pose, camera and lights.'},indent=2))
