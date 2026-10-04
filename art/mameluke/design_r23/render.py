import bpy,json,hashlib,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
m=json.loads((H/'manifest.json').read_text());out=H/'review';out.mkdir(exist_ok=True);receipt=[];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for state in ('before','after'):
 p=Path(m['source'] if state=='before' else m['candidate']);assert sha(p)==m['source_sha256' if state=='before' else 'candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 for o in sc.objects:
  if o.type=='MESH' and o.name.startswith('Mameluke_Original_Round_'):o.hide_render=True
 cam=gk.ensure_camera('Mameluke_R23_Sash_Review')
 def render(label,target,d,size,res):
  gk.aim_camera(cam,Vector(target),Vector(d).normalized(),size);dest=out/f'{state}_{label}.png';gk.render_png(cam,dest,res);receipt.append({'state':state,'view':label,'sha256':sha(dest)});print('## rendered',state,label,flush=True)
 render('detail',(0,-.34,1.81),(-.6,1,-.08),.95,(650,650))
 if state=='after':
  for label,d in [('front',(0,1,-.08)),('side',(-1,0,-.08)),('rear',(0,-1,-.08))]:render(label,(0,-.35,1.82),d,1.9,(550,650))
  render('mounted',(0,-.05,1.36),(-.6,1,-.08),3.4,(650,780))
 for mat in bpy.data.materials:
  if mat.use_nodes and mat.node_tree.nodes.get('SHCDE_Team_Color'):mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=(.045,.09,.32,1)
 render('blue',(0,-.34,1.81),(-.6,1,-.08),.95,(650,650));assert sha(p)==m['source_sha256' if state=='before' else 'candidate_sha256']
(out/'media_receipt.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'views':receipt,'renderer':'Cycles12 samples, production hoplite-b lights; rejected shield hidden only in unsaved review'},indent=2))
