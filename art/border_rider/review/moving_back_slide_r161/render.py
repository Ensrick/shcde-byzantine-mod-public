"""Render the complete saved moving-forward action with native sprite appearance."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
record=json.loads((O/'source_A.json').read_bytes());audit=json.loads((O/'audit_A.json').read_bytes());assert audit['numeric_carry_pass'];source=R/record['candidate'];assert read.sha(source)==record['candidate_sha256'];assert audit['candidate_sha256']==record['candidate_sha256']
cfg=json.loads((R/'art/border_rider/review/saddle_secure_r154/render_config.json').read_bytes())['config'];bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
scene.cycles.device='GPU';scene.render.threads_mode='FIXED';scene.render.threads=2;cam=gk.ensure_camera('R161_Review');frames=[]
views=(('full_quarter',(1,1,-.45),4.1,(0,-.15,1.82),(480,640)),('full_side',(1,0,-.2),4.1,(0,-.15,1.82),(480,640)),('close_quarter',(1,1,-.45),1.8,(-.07,-.04,1.65),(400,540)),('close_rear',(0,-1,-.2),1.8,(-.07,-.04,1.65),(400,540)))
for i in range(80):
    f=691+i*1.5;read.frame(f)
    for view,look,scale,target,size in views:
        gk.aim_camera(cam,Vector(target),Vector(look),scale);p=O/'_work/render'/view/(str(i)+'.png');p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();gk.render_png(cam,p,size);frames.append({'index':i,'frame':f,'view':view,'file':p.relative_to(R).as_posix(),'sha256':read.sha(p)})
    if i%10==0:print('## R161 RENDER',i,flush=True)
(O/'native_render.json').write_text(json.dumps({'source':record['candidate'],'source_sha256':record['candidate_sha256'],'lighting':cfg['lighting']['preset'],'source_fps':30,'review_fps':20,'duration_ms':4000,'frames':frames,'installed':False},indent=2)+'\n');print('## R161 RENDER COMPLETE',len(frames),flush=True)
