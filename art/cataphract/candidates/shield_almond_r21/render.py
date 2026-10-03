import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_almond_r21';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
def tint(board,team):
 for mat in board.data.materials:
  if mat.get('team_colour'):mat.node_tree.nodes['tint'].inputs[7].default_value=(*tuple(((1-.76)+.76*t)**2.2 for t in team),1)
for v in rec['variants']:
 bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']));rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene
 sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 board=bpy.data.objects[v['board_object']];paint=bpy.data.objects[v['paint_object']];target=board.matrix_world@Vector((rec['center_x'],0,rec['center_z']))
 for ob in sc.objects:
  if ob.type=='MESH' and ob not in [board,paint]:ob.hide_render=True
 cam=gk.ensure_camera('Cataphract_R21_Shield_Review')
 for team,label,direction in [((.80,.109,.219),'red',(0,1,0)),((.109,.29,.80),'blue',(0,1,0))]:
  tint(board,team);gk.aim_camera(cam,target,board.matrix_world.to_3x3()@Vector(direction),1.52)
  path=FR/f"{v['pattern']}_{v['color']}_{label}.png";gk.render_png(cam,path,(650,950));views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'pattern':v['pattern'],'color':v['color'],'view':label,'scene_sha256':v['scene_sha256']})
  print('## almond rendered',v['pattern'],v['color'],label,flush=True)
 # Four orbital full-model views for the first striped shield. Do not turn the
 # actor; old shrinkwrap/surface-deform setup needs its exact fixed pose.
 if v['pattern']=='chevrons' and v['color']=='white':
  bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']));rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False
  visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground']
  points=np.concatenate([p[np.unique(t)] for o in visible for p,t in [gk.world_mesh(o)] if len(t)])
  cam=gk.ensure_camera('Cataphract_R21_Mounted_Review');sc.render.use_border=False
  for angle,label in [(0,'front'),(90,'right'),(180,'back'),(270,'left')]:
   a=math.radians(angle);d=Vector((math.sin(a)*.99,math.cos(a)*.99,-.14)).normalized();rot=d.to_track_quat('-Z','Y').to_matrix();right=np.array(rot.col[0]);up=np.array(rot.col[1]);depth=np.array(d)
   x,y,z=points@right,points@up,points@depth;center=right*((x.min()+x.max())/2)+up*((y.min()+y.max())/2)+depth*((z.min()+z.max())/2)
   scale=max(float(np.ptp(y)),float(np.ptp(x))/(700/820))*1.07;gk.aim_camera(cam,Vector(center),d,scale)
   path=FR/f'mounted_{label}.png';gk.render_png(cam,path,(700,820));views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'pattern':v['pattern'],'color':v['color'],'view':'mounted '+label,'scene_sha256':v['scene_sha256']});print('## almond mounted',label,flush=True)
 assert c.sha(R/v['scene'])==v['scene_sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'renderer':'Cycles / production hoplite-b / fixed saved pose, orbital cameras','views':views},indent=2))
