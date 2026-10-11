"""Native torso-close fitting views with the protected sprite lighting."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
bank=json.loads((O/'fitting_manifest_clean.json').read_bytes());cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config'];records=[]
for row in bank['sources']:
 path=R/row['candidate'];assert read.sha(path)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene;rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for device in prefs.devices:device.use=device.type=='OPTIX'
 sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R152_Torso_Sling_Proof')
 for f in (691,751):
  read.frame(f)
  for view,direction in {'right':(1,0,-.15),'rear':(0,-1,-.16),'front_quarter':(1,1,-.5)}.items():
   gk.aim_camera(cam,Vector((0,-.12,1.9)),Vector(direction),1.65);dest=O/'_work/close_clean'/row['id']/(str(f)+'_'+view+'.png');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();gk.render_png(cam,dest,(500,650));records.append({'action':row['id'],'frame':f,'view':view,'file':dest.relative_to(O).as_posix(),'sha256':read.sha(dest),'candidate_sha256':row['candidate_sha256']});print('## R152 PROOF',row['id'],f,view,flush=True)
(O/'proof_manifest_clean.json').write_text(json.dumps({'camera_scale':1.65,'target':[0,-.12,1.9],'resolution':[500,650],'samples':32,'frames':records},indent=2)+'\n')
