"""Actual material arm reviews; rejected wooden shield hidden only for review."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
m=json.loads((H/'manifest.json').read_text());path=Path(m['candidate']);assert hashlib.sha256(path.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
for o in sc.objects:
 if o.type=='MESH' and o.name.startswith('Mameluke_Original_Round_'):o.hide_render=True
cam=gk.ensure_camera('Mameluke_Left_Elbow_R19_Review');out=H/'review';out.mkdir(exist_ok=True)
for name,d in [('front',(0,1,-.08)),('quarter',(-.6,1,-.08)),('side',(-1,0,-.08)),('rear',(0,-1,-.08))]:
 gk.aim_camera(cam,Vector((0,-.35,1.82)),Vector(d).normalized(),1.9);gk.render_png(cam,out/f'{name}.png',(650,760));print('## rendered',name,flush=True)
gk.aim_camera(cam,Vector((.24,-.37,1.72)),Vector((-.6,1,-.06)).normalized(),.92);gk.render_png(cam,out/'elbow_detail.png',(800,800));print('## rendered elbow detail',flush=True)
gk.aim_camera(cam,Vector((0,-.05,1.36)),Vector((-.6,1,-.08)).normalized(),3.4);gk.render_png(cam,out/'mounted.png',(760,860));print('## rendered mounted',flush=True)
