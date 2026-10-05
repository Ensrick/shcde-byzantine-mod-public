import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
m=json.loads((H/'manifest.json').read_text());p=Path(m['candidate']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(p)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False;cam=gk.ensure_camera('Mameluke_Seljuk_Shield_R28_Review');out=Path(m['review_directory']);out.mkdir(parents=True,exist_ok=True);receipt=[]
for label,d in [('front',(0,1,-.08)),('quarter',(-.6,1,-.08)),('side',(-1,0,-.08)),('rear',(0,-1,-.08))]:
 gk.aim_camera(cam,Vector((0,-.35,1.82)),Vector(d).normalized(),1.9);dest=out/f'{label}.png';gk.render_png(cam,dest,(650,760));receipt.append({'view':label,'sha256':sha(dest)});print('## rendered',label,flush=True)
gk.aim_camera(cam,Vector((0,-.05,1.36)),Vector((-.6,1,-.08)).normalized(),3.4);dest=out/'mounted.png';gk.render_png(cam,dest,(760,860));receipt.append({'view':'mounted','sha256':sha(dest)});print('## rendered mounted',flush=True)
(out/'media_receipt.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'views':receipt,'renderer':'Actual saved scene, Cycles16 production hoplite-b lights; no manual sprite/image edits.'},indent=2))
