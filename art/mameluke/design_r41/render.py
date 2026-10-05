"""Actual matched side views for ten finishes, hilt details for both trims."""
import bpy,json,sys,importlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/shared_gear/recurve_bow')]
import common as c,gear_kit as gk,render_sprites as rs,recurve_bow as rb
m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory']);out.mkdir(parents=True,exist_ok=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
for v in m['variants']:
 assert c.sha(v['candidate'])==v['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=v['candidate'])
 # Opening a new scene invalidates cached Mesh RNA pointers in this helper.
 # Reset the Python cache per scene before loading the private native bow.
 rb=importlib.reload(rb)
 rb.MODEL_BLEND=Path(m['native_bow_source']);rb.MODEL_DATA=Path(m['native_bow_data'])
 assert c.sha(rb.MODEL_BLEND)==m['native_bow_source_sha256'] and c.sha(rb.MODEL_DATA)==m['native_bow_data_sha256']
 rb.use_model(bpy.data.objects[m['bow_object']],'bow','cavalry')
 rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b')
 sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 cam=gk.ensure_camera('Mameluke_R41_Trim_Review')
 gk.aim_camera(cam,Vector((.20,-.02,1.49)),Vector((-1,0,-.11)).normalized(),1.80)
 dest=out/f'{v["finish"]}_{v["trim"]}_kit.png';gk.render_png(cam,dest,(560,640))
 views.append({'finish':v['finish'],'trim':v['trim'],'view':'left kit','path':str(dest),'sha256':c.sha(dest)})
 if v['finish']=='ruddy':
  sword=bpy.data.objects[c.SWORD];target=sword.matrix_world@Vector((-.065,0,0))
  gk.aim_camera(cam,target,Vector((1,.75,-.16)).normalized(),.48)
  dest=out/f'{v["trim"]}_hilt.png';gk.render_png(cam,dest,(650,650))
  views.append({'trim':v['trim'],'view':'hilt detail','path':str(dest),'sha256':c.sha(dest)})
 assert c.sha(v['candidate'])==v['candidate_sha256']
 print('## R41 rendered',v['finish'],v['trim'],flush=True)
(out/'media_receipt.json').write_text(json.dumps({'views':views,'renderer':'Actual Cycles16, hoplite-b lights, approved R40 cameras, native BR bow injected in memory. No image repaint or saved scene changes.'},indent=2)+'\n')
