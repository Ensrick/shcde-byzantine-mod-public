import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')];import gear_kit as gk,render_sprites as rs
m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory']);out.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();receipt=[]
for state in ('before','after'):
 p=Path(m['source'] if state=='before' else m['candidate']);assert sha(p)==m['source_sha256' if state=='before' else 'candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False;cam=gk.ensure_camera('Mameluke_R31_Woven_Trousers_Review')
 def render(label,target,d,size,res):
  gk.aim_camera(cam,Vector(target),Vector(d).normalized(),size);dest=out/f'{state}_{label}.png';gk.render_png(cam,dest,res);receipt.append({'state':state,'view':label,'sha256':sha(dest)});print('## rendered',state,label,flush=True)
 render('detail',(.20,-.20,1.29),(-.6,1,-.14),1.18,(800,800))
 if state=='after':
  render('mounted',(0,-.05,1.36),(-.6,1,-.08),3.4,(700,850));render('rear',(0,-.12,1.32),(0,-1,-.08),1.55,(650,700))
  for mat in bpy.data.materials:
   if mat.use_nodes and mat.node_tree.nodes.get('SHCDE_Team_Color'):mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=(.045,.09,.32,1)
  render('blue_detail',(.20,-.20,1.29),(-.6,1,-.14),1.18,(800,800))
(out/'media_receipt.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'source_sha256':m['source_sha256'],'views':receipt,'renderer':'Actual Cycles16 production hoplite-b lighting, unchanged full assembly; cloth shader edit only.'},indent=2))
