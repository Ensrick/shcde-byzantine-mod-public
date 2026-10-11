"""Same native lighting/source as whole-action review; shoulder/saddle close views."""
import os,sys,json,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
AIM=os.environ.get('R154_AIM','standing_aim_0');TRIAL=os.environ.get('R154_TRIAL','F');row=json.loads((O/(AIM+'_build_'+TRIAL+'.json')).read_bytes());src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
cfg=json.loads((O/'render_config.json').read_bytes())['config'];rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R154_Detail_Review');records=[]
views={'right':(1,0,-.2),'rear':(0,-1,-.2),'front_quarter':(1,1,-.45)}
for f in range(691,811,3):
 read.frame(f)
 for view,direction in views.items():
  gk.aim_camera(cam,Vector((-.06,-.06,1.78)),Vector(direction),1.7);dest=O/'_work'/('detail_'+TRIAL)/AIM/view/(str(f)+'.png');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();gk.render_png(cam,dest,(400,500));records.append({'frame':f,'view':view,'file':dest.relative_to(O).as_posix(),'sha256':read.sha(dest)})
 if f%15==1:print('## DETAIL',AIM,f,flush=True)
(O/(AIM+'_render_'+TRIAL+'_detail.json')).write_text(json.dumps({'source_sha256':row['candidate_sha256'],'frames':records,'lighting':cfg['lighting']['preset'],'config_sha256':read.sha(O/'render_config.json'),'size':[400,500],'scale':1.7,'target':[-.06,-.06,1.78]},indent=2)+'\n',encoding='utf-8')
