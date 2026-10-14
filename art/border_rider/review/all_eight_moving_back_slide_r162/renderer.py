"""Native appearance render of passed, saved, disjoint moving-shot sources."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
def run(indices):
    cfg=json.loads((R/'art/border_rider/review/saddle_secure_r154/render_config.json').read_bytes())['config']
    for index in indices:
        selected=json.loads((O/'selected_trials.json').read_bytes()) if (O/'selected_trials.json').exists() else {};suffix='' if selected.get(str(index),'A')=='A' else '_'+selected[str(index)];record_path=O/('source_'+str(index)+suffix+'.json');audit_path=O/('audit_'+str(index)+suffix+'.json');record=json.loads(record_path.read_bytes());audit=json.loads(audit_path.read_bytes());assert audit['numeric_carry_pass'];source=R/record['candidate'];assert read.sha(source)==record['candidate_sha256']==audit['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        scene.cycles.device='GPU';scene.render.threads_mode='FIXED';scene.render.threads=2;cam=gk.ensure_camera('R162_Review');frames=[]
        views=(('full_quarter',(1,1,-.45),4.1,(0,-.15,1.82),(480,640)),('close_quarter',(1,1,-.45),1.8,(-.07,-.04,1.65),(400,540)),('close_rear',(0,-1,-.2),1.8,(-.07,-.04,1.65),(400,540)))
        for i in range(80):
            f=691+i*1.5;read.frame(f)
            for view,look,scale,target,size in views:
                gk.aim_camera(cam,Vector(target),Vector(look),scale);p=O/'_work'/('render_'+str(index))/view/(str(i)+'.png');p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();gk.render_png(cam,p,size);frames.append({'index':i,'frame':f,'view':view,'file':p.relative_to(R).as_posix(),'sha256':read.sha(p)})
            if i%20==0:print('## R162 RENDER',index,i,flush=True)
        (O/('native_render_'+str(index)+'.json')).write_text(json.dumps({'index':index,'id':'moving_aim_'+str(index),'source':record['candidate'],'source_sha256':record['candidate_sha256'],'source_record':record_path.relative_to(R).as_posix(),'audit':audit_path.relative_to(R).as_posix(),'raw_receipt':'raw_source_'+str(index)+suffix+'.json','lighting':cfg['lighting']['preset'],'source_fps':30,'review_fps':20,'duration_ms':4000,'frames':frames,'installed':False},indent=2)+'\n');print('## R162 RENDER COMPLETE',index,len(frames),flush=True)
