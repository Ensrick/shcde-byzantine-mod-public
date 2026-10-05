"""Actual equipment views with the same native BR bow injected at render time."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/shared_gear/recurve_bow')]
import gear_kit as gk,render_sprites as rs,recurve_bow as rb
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());p=Path(m['candidate']);assert sha(p)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
rb.MODEL_BLEND=Path(m['native_bow_source']);rb.MODEL_DATA=Path(m['native_bow_data'])
assert sha(rb.MODEL_BLEND)==m['native_bow_source_sha256'] and sha(rb.MODEL_DATA)==m['native_bow_data_sha256']
rb.use_model(bpy.data.objects[m['bow_object']],'bow','cavalry')
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_R38_Kit_Review');out=Path(m['review_directory']);out.mkdir(parents=True,exist_ok=True);views=[]
for name,target,d,size,res in [
 ('front_quarter',(0,-.05,1.36),(-.7071,.7071,-.08),3.4,(720,850)),
 ('left_kit',(.20,-.02,1.49),(-1,0,-.11),1.80,(800,850)),
 ('right_kit',(-.15,-.02,1.49),(1,0,-.11),1.80,(800,850)),
 ('rear_quarter',(0,0,1.48),(-.65,-1,-.12),2.35,(800,850))]:
    gk.aim_camera(cam,Vector(target),Vector(d).normalized(),size);dest=out/f'{name}.png';gk.render_png(cam,dest,res)
    views.append({'view':name,'path':str(dest),'sha256':sha(dest)});print('## R38 rendered',name,flush=True)
assert sha(p)==m['candidate_sha256']
(out/'media_receipt.json').write_text(json.dumps({'views':views,'renderer':'Actual Cycles16, hoplite-b lighting, native prepared BR cavalry bow at render time; no pixel repaint.'},indent=2))
