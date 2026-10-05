import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory']);out.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();receipt=[]
for state in ('before','after'):
 p=Path(m['source'] if state=='before' else m['candidate']);assert sha(p)==m['source_sha256' if state=='before' else 'candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 for ob in sc.objects:
  if ob.type=='MESH' and ob.name.startswith('Mameluke_Original_Round_'):ob.hide_render=True
 cam=gk.ensure_camera('Mameluke_R27_Cloth_Review')
 def render(label,target,d,size,res):
  gk.aim_camera(cam,Vector(target),Vector(d).normalized(),size);dest=out/f'{state}_{label}.png';gk.render_png(cam,dest,res);receipt.append({'state':state,'view':label,'sha256':sha(dest)});print('## rendered',state,label,flush=True)
 render('quarter',(.01,-.33,2.27),(-.6,1,-.06),.73,(600,650));render('sash',(0,-.34,1.81),(-.6,1,-.08),.95,(600,600))
 if state=='after':
  for label,d in [('front',(0,1,-.06)),('side',(-1,0,-.06)),('rear',(0,-1,-.06))]:render(label,(.01,-.33,2.27),d,.73,(600,650))
  render('mounted',(0,-.05,1.36),(-.6,1,-.08),3.4,(650,780))
  render('small',(0,-.05,1.36),(-.6,1,-.08),3.4,(140,168))
 for mat in bpy.data.materials:
  if mat.use_nodes and mat.node_tree.nodes.get('SHCDE_Team_Color'):mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=(.045,.09,.32,1)
 render('blue',(0,-.35,1.82),(-.6,1,-.08),1.9,(600,700))
(out/'media_receipt.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'source_sha256':m['source_sha256'],'views':receipt,'renderer':'Cycles 12 samples, hoplite-b lights. Rejected shield hidden in unsaved review only.'},indent=2))
