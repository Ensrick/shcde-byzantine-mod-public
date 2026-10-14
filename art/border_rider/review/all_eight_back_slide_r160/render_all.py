"""Native material reviews; approved direction pixels/source remain exact."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
bank=json.loads((O/'inputs.json').read_bytes())['bank'];results=json.loads((O/'remaining_results.json').read_bytes());cfg=json.loads((R/'art/border_rider/review/saddle_secure_r154/render_config.json').read_bytes())['config'];manifest=[]
for row in bank:
    i=row['index'];media=[]
    if row['approved_lance_motion']:
        native=json.loads((R/row['native_render']).read_bytes());assert read.sha(R/row['native_render'])==row['native_render_sha256'];assert native['source_sha256']==row['candidate_sha256'];base=(R/row['native_render']).parent
        for a in native['frames']:
            if (a['kind'],a['view']) not in (('close','front_quarter'),('close','rear'),('full','front_quarter')):continue
            p=base/a['file'];assert read.sha(p)==a['sha256'];media.append({**a,'file':p.relative_to(R).as_posix()})
        assert len(media)==120
        print('## R160 APPROVED PIXELS',i,'reused exactly',flush=True)
    else:
        result=next(r for r in results if r['id']==row['id']);source=R/result['candidate'];assert read.sha(source)==result['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene;rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R160_Source_Review')
        for f in range(691,811,3):
            read.frame(f)
            for kind,view,look,scale,target,size in (('close','front_quarter',(1,1,-.45),1.8,(-.07,-.04,1.65),(400,540)),('close','rear',(0,-1,-.2),1.8,(-.07,-.04,1.65),(400,540)),('full','front_quarter',(1,1,-.45),4.1,(0,-.15,1.82),(320,520))):
                gk.aim_camera(cam,Vector(target),Vector(look),scale);p=O/'_work'/('render_'+str(i))/kind/view/(str(f)+'.png');p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();gk.render_png(cam,p,size);media.append({'frame':f,'kind':kind,'view':view,'file':p.relative_to(R).as_posix(),'sha256':read.sha(p)})
            if (f-691)%30==0:print('## R160 RENDER',i,f,flush=True)
        row={**row,'candidate':result['candidate'],'candidate_sha256':result['candidate_sha256'],'numeric_carry_pass':result['numeric_carry_pass'],'audit':(O/result['audit']).relative_to(R).as_posix()}
    manifest.append({**row,'frames':media})
    (O/'native_bank.json').write_text(json.dumps({'lighting':cfg['lighting']['preset'],'fps_review':10,'duration_ms':4000,'bank':manifest,'installed':False},indent=2)+'\n')
print('## R160 NATIVE EIGHT COMPLETE',flush=True)
