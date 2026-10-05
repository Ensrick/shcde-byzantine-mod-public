"""Actual full lance/horse, weapon-side and sheath details for design review."""
import bpy,json,sys,importlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H.parent/'design_r41'),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/shared_gear/recurve_bow')]
import common as c,gear_kit as gk,render_sprites as rs,recurve_bow as rb
m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory']);out.mkdir(parents=True,exist_ok=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
for v in m['variants']:
 bpy.ops.wm.open_mainfile(filepath=v['candidate']);rb=importlib.reload(rb)
 rb.MODEL_BLEND=Path(m['native_bow_source']);rb.MODEL_DATA=Path(m['native_bow_data']);rb.use_model(bpy.data.objects[m['bow_object']],'bow','cavalry')
 rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_border=False;sc.render.use_motion_blur=False
 cam=gk.ensure_camera('Mameluke_R42_Lance_Review')
 full=[('mounted',(0,-.55,1.98),(-.7071,.7071,-.06),4.65,(850,1000))]
 if v['trim']=='gold':
  full += [('weapon_side',(0,-.55,1.98),(1,.20,-.03),4.65,(850,1000)),('sheathed_detail',(.22,-.15,1.45),(-1,0,-.05),1.20,(700,750)),('lance_head',(0,0,0),(1,.65,-.15),.85,(500,700))]
 for name,target,d,size,res in full:
  if name=='lance_head':target=bpy.data.objects[m['lance_object']].matrix_world@Vector((0,0,2.93))
  gk.aim_camera(cam,Vector(target),Vector(d).normalized(),size);dest=out/f'{v["trim"]}_{name}.png';gk.render_png(cam,dest,res)
  views.append({'trim':v['trim'],'view':name,'path':str(dest),'sha256':c.sha(dest)});print('## R42 rendered',v['trim'],name,flush=True)
 assert c.sha(v['candidate'])==v['candidate_sha256']
(out/'media_receipt.json').write_text(json.dumps({'views':views,'renderer':'Native Cycles16 / hoplite-b lights. Actual original model, private native BR bow injected only in memory.'},indent=2)+'\n')
