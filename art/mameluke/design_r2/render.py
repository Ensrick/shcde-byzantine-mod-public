"""Actual static Blender evidence; equipment identity is still pending."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
manifest=json.loads((HERE/'manifest.json').read_text());p=Path(manifest['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_R2_Review_Camera');views=[]
def render(name,d,target,scale,res):
 gk.aim_camera(cam,Vector(target),Vector(d).normalized(),scale)
 out=HERE/'review'/f'{name}.png';gk.render_png(cam,out,res)
 views.append({'view':name,'path':str(out.relative_to(R)),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()})
 print('## rendered',name,flush=True)
render('leather_sash_front',(0,1,-.12),(0,-.32,1.91),1.09,(750,800))
render('leather_sash_quarter',(-.6,1,-.13),(0,-.32,1.91),1.09,(750,800))
render('sabre_grip',(-.6,1,-.15),(-.29,-.59,1.80),.69,(750,800))
render('sabre_grip_side',(1,.3,-.08),(-.29,-.59,1.77),.57,(750,800))
for name,d in [('front',(0,1,-.16)),('left',(-1,0,-.16)),('threequarter',(-.8,.65,-.35))]:
 render(name,d,(0,-.29,1.50),2.95,(600,700))
(HERE/'review/media_receipt.json').write_text(json.dumps({'scene_sha256':manifest['candidate_sha256'],'views':views,'renderer':'Cycles, production hoplite-b lights, Standard transform; static partial appearance review. Helmet/shield not yet corrected.'},indent=2))
