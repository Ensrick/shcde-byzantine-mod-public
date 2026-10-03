"""Actual mounted previews: orbit cameras, never change the approved actor."""
import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_sentinel_round_r26';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[];FR.mkdir(exist_ok=True)
def record(v,label,cam,res):
 path=FR/f"{v['pattern']}_{label}.png";gk.render_png(cam,path,res)
 views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'pattern':v['pattern'],'view':label,'scene_sha256':v['scene_sha256']});print('## round rendered',v['pattern'],label,flush=True)
def framing(cam,points,d,res):
 d=Vector(d).normalized();rot=d.to_track_quat('-Z','Y').to_matrix();right=np.array(rot.col[0]);up=np.array(rot.col[1]);depth=np.array(d)
 x,y,z=points@right,points@up,points@depth
 center=right*((x.min()+x.max())/2)+up*((y.min()+y.max())/2)+depth*((z.min()+z.max())/2)
 scale=max(float(np.ptp(y)),float(np.ptp(x))/(res[0]/res[1]))*1.08;gk.aim_camera(cam,Vector(center),d,scale)
for v in rec['variants']:
 scene=R/v['scene'];assert c.sha(scene)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(scene))
 rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 board=bpy.data.objects[v['objects']['board']]
 # Source shader mixes fixed icon ink and its team field. Change only preview
 # RGB output, in memory; never replace its pixel-eligibility mask or save tint.
 for mat in board.data.materials:
  if mat and mat.use_nodes and 'SHCDE_Team_Color' in mat.node_tree.nodes:
   mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=(*tuple(.67*t for t in (.80,.109,.219)),1)
 visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground']
 points=np.concatenate([p[np.unique(t)] for o in visible for p,t in [gk.world_mesh(o)] if len(t)])
 cam=gk.ensure_camera('Cataphract_R26_Review')
 d=Vector((-.94,.34,-.18)).normalized();framing(cam,points,d,(780,900));record(v,'mounted',cam,(780,900))
 # Close view retains rider, shield, and horse neck. Identical framing for all
 # patterns, because their geometry and attachment are the same source asset.
 center=board.matrix_world@Vector((0,-.008082,.02));center.z+=.25
 gk.aim_camera(cam,center,d,1.45);record(v,'detail',cam,(760,820))
 if v['pattern']=='flower_border':
  for angle,label in [(0,'front'),(90,'right'),(180,'back'),(270,'left')]:
   a=math.radians(angle);direction=(math.sin(a)*.99,math.cos(a)*.99,-.14)
   framing(cam,points,direction,(780,900));record(v,label,cam,(780,900))
 assert c.sha(scene)==v['scene_sha256'];assert c.sha(R/v['source_scene'])==v['source_scene_sha256']
assert c.sha(R/rec['source'])==rec['source_sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'renderer':'Cycles / production hoplite-b / saved static pose / orbital cameras','views':views},indent=2))
