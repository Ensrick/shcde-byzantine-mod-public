import sys,json,os,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
TRIAL=os.environ.get('R154_TRIAL','A');AIM=os.environ.get('R154_AIM','standing_aim_0');FULL=os.environ.get('R154_FULL','0')=='1'
row=json.loads((O/(AIM+'_build_'+TRIAL+'.json')).read_bytes());src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
cfg=json.loads((O/'render_config.json').read_bytes())['config'];rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R154_Native_Review');records=[];began=time.time()
views={'right':(1,0,-.15),'rear':(0,-1,-.16),'front_quarter':(1,1,-.5)}
for f in (range(691,811,3) if FULL else (691,721,751,796)):
 read.frame(f)
 for view,direction in views.items():
  scale=4.7;target=(0,-.13,2.0);size=(320,460) if FULL else (500,700)
  gk.aim_camera(cam,Vector(target),Vector(direction),scale);dest=O/'_work'/('full_'+TRIAL if FULL else 'proof_'+TRIAL)/AIM/view/(str(f)+'.png');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();gk.render_png(cam,dest,size)
  records.append({'frame':f,'view':view,'file':dest.relative_to(O).as_posix(),'sha256':read.sha(dest)})
 print('## RENDER',TRIAL,AIM,f,'seconds',round(time.time()-began),flush=True)
(O/(AIM+'_render_'+TRIAL+('_full' if FULL else '')+'.json')).write_text(json.dumps({'source_sha256':row['candidate_sha256'],'frames':records,'lighting':cfg['lighting']['preset'],'config_sha256':read.sha(O/'render_config.json'),'size':size,'scale':scale,'target':target},indent=2)+'\n',encoding='utf-8')
