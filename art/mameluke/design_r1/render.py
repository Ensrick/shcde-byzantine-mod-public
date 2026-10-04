import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());manifest=json.loads((HERE/'manifest.json').read_text());source=Path(manifest['candidate']);assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_Design_Review_Camera');views=[]
def render(name,d,target,scale,res):
 gk.aim_camera(cam,Vector(target),Vector(d).normalized(),scale);p=HERE/'review'/f'{name}.png';gk.render_png(cam,p,res);views.append({'view':name,'path':str(p.relative_to(R)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()});print('## rendered',name,flush=True)
for name,d in [('front',(0,1,-.16)),('left',(-1,0,-.16)),('rear',(0,-1,-.16)),('threequarter',(-.8,.65,-.35))]:render(name,d,(0,-.29,1.50),2.95,(600,700))
render('armor_detail',(-.6,1,-.18),(0,-.30,1.90),1.18,(700,750))
e=math.radians(30);render('game_scale',(-math.cos(e)*.707,math.cos(e)*.707,-math.sin(e)),(0,-.29,1.40),3.7,(212,212))
# Full-body team proof sets RGB controls in the model; no painted sprite mask.
for m in bpy.data.materials:
 if m.use_nodes:
  for n in m.node_tree.nodes:
   if n.name=='SHCDE_Team_Color':n.outputs[0].default_value=(.045,.09,.32,1)
  if m.name=='Varangian_Padded_Team':
   controls=[n for n in m.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked]
   assert len(controls)==1;controls[0].inputs[1].default_value=(.11,.24,.76)
render('blue_team',(-.8,.65,-.35),(0,-.29,1.50),2.95,(600,700))
(HERE/'review/media_receipt.json').write_text(json.dumps({'scene_sha256':manifest['candidate_sha256'],'views':views,'renderer':'Cycles, production hoplite-b lights, Standard transform; static appearance only'},indent=2))
