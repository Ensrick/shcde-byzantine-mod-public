import sys,json,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
sys.path.insert(0,str(O))
sys.path.insert(0,str(R/'art/border_rider/review/back_slide_r157'))
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
record_path=O/'build_standing_aim_3_B.json'
if not record_path.exists():record_path=O/'build_standing_aim_3_B_portable.json'
row=json.loads(record_path.read_bytes());p=R/row['candidate'];assert read.sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;cfg=json.loads((R/'art/border_rider/review/saddle_secure_r154/render_config.json').read_bytes())['config'];rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R158_Source_Review');media=[]
for f in (691,721,751,781,810):
 read.frame(f)
 for view,look in {'right':(1,0,-.2),'rear':(0,-1,-.2),'front_quarter':(1,1,-.45)}.items():
  for kind,scale,target,size in (('full',4.1,(0,-.15,1.82),(320,520)),('close',1.8,(-.07,-.04,1.65),(400,540))):
   gk.aim_camera(cam,Vector(target),Vector(look),scale);out=O/'_work'/'proof_standing_aim_3_B'/kind/view/(str(f)+'.png');out.parent.mkdir(parents=True,exist_ok=True);assert not out.exists();gk.render_png(cam,out,size);media.append({'frame':f,'view':view,'kind':kind,'file':out.relative_to(O).as_posix(),'sha256':read.sha(out)})
 if (f-691)%15==0:print('## R158 RENDER',f,flush=True)
(O/'native_proof_standing_aim_3_B.json').write_text(json.dumps({'source_sha256':row['candidate_sha256'],'frames':media,'lighting':cfg['lighting']['preset']},indent=2)+'\n',encoding='utf-8')
