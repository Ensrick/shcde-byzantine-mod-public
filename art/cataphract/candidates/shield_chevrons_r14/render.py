import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_chevrons_r14';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False
board=bpy.data.objects['Cataphract_Shield'];white=bpy.data.objects[rec['new_object']]
def draw(label,team,diagnostic=False):
 board.data.materials[0].node_tree.nodes['tint'].inputs[7].default_value=(*(tuple(((1-.76)+.76*t)**2.2 for t in team)),1)
 bpy.data.objects['Review_Turntable'].rotation_euler.z=0;bpy.context.view_layer.update()
 hidden=[]
 if diagnostic:
  for ob in sc.objects:
   if ob.type=='MESH' and ob not in [board,white] and not ob.hide_render:hidden.append(ob);ob.hide_render=True
  target=board.matrix_world@Vector((rec['pattern']['center_x'],0,0));direction=board.matrix_world.to_3x3()@Vector((0,1,0));scale=1.52;size=(650,950)
 else:
  direction=Vector((0,.99,-.14));co=np.concatenate([p[np.unique(t)] for ob in sc.objects if ob.type=='MESH' and not ob.hide_render and ob.name!='Ground' for p,t in [gk.world_mesh(ob)] if len(t)]);target=Vector((0,-.24,1.40));scale=3.28;size=(750,800)
 cam=gk.ensure_camera('Cataphract_R14_Shield_Review');gk.aim_camera(cam,target,direction,scale)
 path=FR/(label+'.png');gk.render_png(cam,path,size)
 for ob in hidden:ob.hide_render=False
 views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'shield_only_diagnostic':diagnostic,'team':list(team)});print('## shield render',label,flush=True)
for team,label in [((.80,.109,.219),'red'),((.109,.29,.80),'blue')]:draw(label+'_shield',team,True)
draw('mounted',(.80,.109,.219),False)
assert c.sha(R/rec['scene'])==rec['sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'scene_sha256':rec['sha256'],'renderer':'Cycles / hoplite-b / existing shield tint convention','views':views},indent=2))
