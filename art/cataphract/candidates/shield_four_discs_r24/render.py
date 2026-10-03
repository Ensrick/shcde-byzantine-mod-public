import bpy,sys,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_four_discs_r24'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
for v in rec['variants']:
 scene=R/v['scene'];assert c.sha(scene)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(scene));rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 board=bpy.data.objects[v['board_object']];paint=bpy.data.objects[v['paint_object']]
 for ob in sc.objects:
  if ob.type=='MESH':ob.hide_render=ob not in [board,paint]
 target=board.matrix_world@Vector((v['center_x'],0,v['center_z']));cam=gk.ensure_camera('Cataphract_R24_Shield_Review')
 for team,label in [((.80,.109,.219),'red'),((.109,.29,.80),'blue')]:
  for slot in board.material_slots:
   if slot.material.get('team_colour'):slot.material.node_tree.nodes['tint'].inputs[7].default_value=(*tuple(((1-.76)+.76*t)**2.2 for t in team),1)
  gk.aim_camera(cam,target,board.matrix_world.to_3x3()@Vector((0,1,0)),1.52);path=OUT/'frames'/f"{v['shape']}_{label}.png";gk.render_png(cam,path,(650,950))
  views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'shape':v['shape'],'team':label,'scene_sha256':v['scene_sha256']});print('## four-disc shield rendered',v['shape'],label,flush=True)
(OUT/'media_receipt.json').write_text(json.dumps({'views':views,'renderer':'Cycles / production hoplite-b, same camera and mounted static pose as R23'},indent=2))
