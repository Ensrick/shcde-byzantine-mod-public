import bpy,sys,json,numpy as np,argparse
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_white_round_r28';FR=OUT/'frames';FR.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
args=argparse.ArgumentParser();args.add_argument('--patterns',nargs='+');args=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if args.patterns:views=[v for v in json.loads((OUT/'media_receipt.json').read_text())['views'] if v['pattern'] not in args.patterns]
for v in rec['variants']:
 if args.patterns and v['pattern'] not in args.patterns:continue
 path=R/v['scene'];assert c.sha(path)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
 board=bpy.data.objects[v['objects']['board']];mat=bpy.data.materials[v['modified_material']];field=mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0];field.default_value=(*tuple(.67*t for t in (.80,.109,.219)),1)
 cam=gk.ensure_camera('Cataphract_White_R28');d=Vector((-.94,.34,-.18)).normalized();rot=d.to_track_quat('-Z','Y').to_matrix();right=np.array(rot.col[0]);up=np.array(rot.col[1]);depth=np.array(d)
 points=np.concatenate([p[np.unique(t)] for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground' for p,t in [gk.world_mesh(o)] if len(t)]);x,y,z=points@right,points@up,points@depth;center=right*((x.min()+x.max())/2)+up*((y.min()+y.max())/2)+depth*((z.min()+z.max())/2);scale=max(float(np.ptp(y)),float(np.ptp(x))/(780/900))*1.08
 def record(label,res):
  output=FR/f"{v['pattern']}_{label}.png";gk.render_png(cam,output,res);views.append({'pattern':v['pattern'],'view':label,'path':str(output.relative_to(R)),'sha256':c.sha(output),'scene_sha256':v['scene_sha256']});print('## white round rendered',v['pattern'],label,flush=True)
 gk.aim_camera(cam,Vector(center),d,scale);record('mounted',(780,900))
 target=board.matrix_world@Vector((0,-.008082,.02));target.z+=.25;gk.aim_camera(cam,target,d,1.45);record('detail',(760,820))
 field.default_value=(*tuple(.67*t for t in (.109,.29,.80)),1)
 gear=[bpy.data.objects[n] for n in v['objects'].values()]
 for o in sc.objects:
  if o.type=='MESH':o.hide_render=o not in gear
 target=board.matrix_world@Vector((0,-.008082,.02));face=board.matrix_world.to_3x3()@Vector((0,0,1));gk.aim_camera(cam,target,-face,.67);record('blue_shield',(650,650))
 assert c.sha(path)==v['scene_sha256'];assert c.sha(R/v['source_scene'])==v['source_scene_sha256']
views.sort(key=lambda v:(['flower_border','diamond_ring'].index(v['pattern']),['mounted','detail','blue_shield'].index(v['view'])))
(OUT/'media_receipt.json').write_text(json.dumps({'views':views,'renderer':'Cycles / production hoplite-b / same R26 mounted and detail cameras'},indent=2))
