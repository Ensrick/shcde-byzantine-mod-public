import bpy,sys,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_gold_r17';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
for v in rec['variants']:
 bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']))
 rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene
 sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 board=bpy.data.objects['Cataphract_Shield'];paint=bpy.data.objects[v['paint_object']]
 for ob in sc.objects:
  if ob.type=='MESH' and ob not in [board,paint]:ob.hide_render=True
 me=board.data;ids={i for p in me.polygons if p.material_index==0 for i in p.vertices}
 xs=[me.vertices[i].co.x for i in ids];cx=(min(xs)+max(xs))/2
 target=board.matrix_world@Vector((cx,0,0));direction=board.matrix_world.to_3x3()@Vector((0,1,0))
 cam=gk.ensure_camera('Cataphract_R17_Shield_Review');gk.aim_camera(cam,target,direction,1.52)
 for team,label in [((.80,.109,.219),'red'),((.109,.29,.80),'blue')]:
  board.data.materials[0].node_tree.nodes['tint'].inputs[7].default_value=(*tuple(((1-.76)+.76*t)**2.2 for t in team),1)
  path=FR/(v['pattern']+'_'+label+'.png');gk.render_png(cam,path,(650,950))
  views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'pattern':v['pattern'],'team':label,'scene_sha256':v['scene_sha256']})
  print('## rendered gold-yellow',v['pattern'],label,flush=True)
 assert c.sha(R/v['source'])==v['source_sha256'] and c.sha(R/v['scene'])==v['scene_sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'renderer':'Cycles / production hoplite-b / 12 samples / same R16 shield camera','views':views},indent=2))
