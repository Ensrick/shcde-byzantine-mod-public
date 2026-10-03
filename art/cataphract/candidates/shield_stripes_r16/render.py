import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_stripes_r16';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
for prefix,file,pattern in [('chevrons',R/rec['source'],'Cataphract_White_Chevrons_R14'),('stripes',R/rec['scene'],rec['new_object'])]:
 bpy.ops.wm.open_mainfile(filepath=str(file));rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 board=bpy.data.objects['Cataphract_Shield'];white=bpy.data.objects[pattern]
 for team,label in [((.80,.109,.219),'red'),((.109,.29,.80),'blue')]:
  board.data.materials[0].node_tree.nodes['tint'].inputs[7].default_value=(*tuple(((1-.76)+.76*t)**2.2 for t in team),1)
  hidden=[]
  for ob in sc.objects:
   if ob.type=='MESH' and ob not in [board,white] and not ob.hide_render:hidden.append(ob);ob.hide_render=True
  target=board.matrix_world@Vector((rec['pattern']['center_x'],0,0));direction=board.matrix_world.to_3x3()@Vector((0,1,0))
  cam=gk.ensure_camera('Cataphract_R16_Shield_Review');gk.aim_camera(cam,target,direction,1.52);path=FR/(prefix+'_'+label+'.png');gk.render_png(cam,path,(650,950))
  for ob in hidden:ob.hide_render=False
  views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'pattern':prefix,'team':label,'shield_only':True});print('## shield comparison',prefix,label,flush=True)
 if prefix=='stripes':
  board.data.materials[0].node_tree.nodes['tint'].inputs[7].default_value=(*tuple(((1-.76)+.76*t)**2.2 for t in (.80,.109,.219)),1)
  direction=Vector((-.70,.70,-.14)).normalized();cam=gk.ensure_camera('Cataphract_R16_Mounted_Review');co=np.concatenate([p[np.unique(t)] for ob in sc.objects if ob.type=='MESH' and not ob.hide_render and ob.name!='Ground' for p,t in [gk.world_mesh(ob)] if len(t)])
  rot=direction.to_track_quat('-Z','Y').to_matrix();right=np.array(rot.col[0]);up=np.array(rot.col[1]);depth=np.array(direction);x,y,z=co@right,co@up,co@depth;target=Vector(right*(x.min()+x.max())*.5+up*(y.min()+y.max())*.5+depth*z.mean());scale=max(float(np.ptp(y)),float(np.ptp(x))/(720/820))*1.08
  gk.aim_camera(cam,target,direction,scale);path=FR/'mounted_stripes.png';gk.render_png(cam,path,(720,820));views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'pattern':'stripes','team':'red','shield_only':False});print('## mounted stripe shield',flush=True)
assert c.sha(R/rec['source'])==rec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'source_sha256':rec['source_sha256'],'scene_sha256':rec['sha256'],'renderer':'Cycles / production hoplite-b / 12 samples / matched shield cameras','views':views},indent=2))
