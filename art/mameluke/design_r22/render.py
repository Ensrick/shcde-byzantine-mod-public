"""Actual equipped boot shape: fixed before/after and multiple views."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();m=json.loads((H/'manifest.json').read_text());out=H/'review';out.mkdir(exist_ok=True);receipt=[]
for state in ('before','after'):
 p=Path(m['source'] if state=='before' else m['candidate']);assert sha(p)==m['source_sha256' if state=='before' else 'candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
 cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 for o in sc.objects:
  if o.type=='MESH' and o.name.startswith('Mameluke_Original_Round_'):o.hide_render=True
 cam=gk.ensure_camera('Mameluke_R22_Boot_Review')
 def render(label,target,d,size,res):
  gk.aim_camera(cam,Vector(target),Vector(d).normalized(),size);dest=out/f'{state}_{label}.png';gk.render_png(cam,dest,res);receipt.append({'state':state,'view':label,'sha256':sha(dest)});print('## rendered',state,label,flush=True)
 render('quarter',(.405,-.27,.82),(-1,.65,-.16),.63,(750,750))
 if state=='after':
  for label,d in [('side',(-1,0,-.08)),('front',(0,1,-.08)),('rear',(0,-1,-.08))]:render(label,(.405,-.27,.82),d,.63,(750,750))
  render('mounted',(0,-.05,1.36),(-.6,1,-.08),3.4,(700,850))
 assert sha(p)==m['source_sha256' if state=='before' else 'candidate_sha256']
(out/'media_receipt.json').write_text(json.dumps({'renderer':'Cycles 12 samples, hoplite-b production lighting, Standard display','candidate_sha256':m['candidate_sha256'],'views':receipt,'scope':'Static actual boot geometry; source model shield hidden only in unsaved mounted review'},indent=2))
