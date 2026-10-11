"""Complete native multi-angle loops, original material/light recipe."""
import sys,json,time,os
from pathlib import Path
import bpy
from mathutils import Vector
BASE=Path(__file__).resolve().parent;R=BASE.parents[3];O=BASE/('trial_'+os.environ['R149_BUILD_LABEL']) if os.environ.get('R149_BUILD_LABEL') else BASE
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
VIEWS={'left':(-1,0,-.18),'rear':(1,-1,-.20)}
def main():
    bank=json.loads((O/'fitting_manifest.json').read_bytes());audit=json.loads((O/'saved_audit.json').read_bytes());assert all(r['pass'] for r in audit['records']);assert {r['id']:r['candidate_sha256'] for r in bank['sources']}=={r['id']:r['candidate_sha256'] for r in audit['records']};cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config'];records=[];began=time.time()
    for row in bank['sources']:
        src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        assert any(d.type=='OPTIX' for d in prefs.devices);sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R149_Close_Carry_Review')
        for f in range(691,812,2):
            read.frame(f)
            for view,direction in VIEWS.items():
                gk.aim_camera(cam,Vector((0,-.2,1.65)),Vector(direction),4.1);dest=O/'_work/native'/row['id']/view/(str(f)+'.png');dest.parent.mkdir(parents=True,exist_ok=True);stamp=dest.parent/'source.json';binding={'source_sha256':row['candidate_sha256'],'direction':direction,'camera_scale':4.1,'target':[0,-.2,1.65],'resolution':[400,600],'samples':8,'lighting':cfg['lighting']['preset']}
                if stamp.exists():assert json.loads(stamp.read_bytes())==json.loads(json.dumps(binding))
                else:assert not any(dest.parent.glob('*.png'));stamp.write_text(json.dumps(binding,indent=2)+'\n',encoding='utf-8',newline='\n')
                if not dest.exists():gk.render_png(cam,dest,(400,600))
                records.append({'action':row['id'],'view':view,'frame':f,'source_sha256':row['candidate_sha256'],'file':dest.relative_to(O).as_posix(),'sha256':read.sha(dest)})
            if (f-691)%20==0:print('## R149 RENDER',row['id'],f,'seconds',round(time.time()-began,1),flush=True)
    (O/'render_manifest.json').write_text(json.dumps({'schema':'r149-native-full-loop/1','fps':30,'duration_ms':4000,'samples':8,'frames':records},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
