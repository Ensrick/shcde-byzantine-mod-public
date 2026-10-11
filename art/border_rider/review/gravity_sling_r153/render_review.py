import sys,json,os,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
REV=os.environ.get('R153_REV','B');AIM=os.environ.get('R153_AIM','standing_aim_0');FULL=os.environ.get('R153_FULL','0')=='1'
row=json.loads((O/(AIM+'_build_'+REV+'.json')).read_bytes());src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config'];rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R153_Native_Review');records=[];began=time.time()
views={'right':(1,0,-.15),'rear':(0,-1,-.16),'front_quarter':(1,1,-.5)}
for f in (range(691,811,3) if FULL else (691,721,751,796)):
 read.frame(f)
 for view,direction in views.items():
  scale=3.9 if FULL else 2.3;target=(0,-.13,1.55) if FULL else (0,-.13,1.9);size=(320,460) if FULL else (500,600)
  gk.aim_camera(cam,Vector(target),Vector(direction),scale);dest=O/'_work'/('full_'+REV if FULL else 'proof_'+REV)/AIM/view/(str(f)+'.png');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();gk.render_png(cam,dest,size)
  records.append({'frame':f,'view':view,'file':dest.relative_to(O).as_posix(),'sha256':read.sha(dest)})
 print('## RENDER',REV,AIM,f,'seconds',round(time.time()-began),flush=True)
(O/(AIM+'_render_'+REV+('_full' if FULL else '')+'.json')).write_text(json.dumps({'source_sha256':row['candidate_sha256'],'frames':records,'lighting':cfg['lighting']['preset'],'size':size,'scale':scale,'target':target},indent=2)+'\n',encoding='utf-8')
