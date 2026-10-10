"""Native Cycles proof or complete action, with source-bound output cache."""
import sys,json,os,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
VIEWS={'front':(0,1,-.18),'left':(-1,0,-.18),'rear':(1,-1,-.20),'game':(.612372436,.612372436,-.5)}
def main():
    bank=json.loads((O/'fitting_manifest.json').read_bytes());cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config'];proof=os.environ.get('R148_FULL')!='1';records=[];began=time.time()
    for row in bank['sources']:
        if row['id'] not in ('standing_aim_0','moving_aim_4'):continue
        src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        assert any(d.type=='OPTIX' for d in prefs.devices);sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R148_Left_Shoulder_Review')
        views=VIEWS if proof else {k:v for k,v in VIEWS.items() if k in ('left','rear','game')}
        # Evaluate the captured body once per phase, then reuse its native
        # Cycles geometry for each camera; avoid rebuilding it per view bank.
        for f in ((691,751) if proof else range(691,812,2)):
            read.frame(f)
            for view,direction in views.items():
                gk.aim_camera(cam,Vector((0,-.2,2.)),Vector(direction),5.3)
                dest=O/('_work/frames_'+os.environ.get('R148_TRIAL','R148A'))/row['id']/view/(str(f)+'.png');dest.parent.mkdir(parents=True,exist_ok=True);stamp=dest.parent/'source.json';bound={'source_sha256':row['candidate_sha256'],'direction':direction,'camera_scale':5.3,'target':[0,-.2,2],'resolution':[560,760],'samples':16,'lighting':cfg['lighting']['preset']}
                if stamp.exists():assert json.loads(stamp.read_bytes())==json.loads(json.dumps(bound))
                else:assert not any(dest.parent.glob('*.png'));stamp.write_text(json.dumps(bound,indent=2)+'\n',encoding='utf-8',newline='\n')
                if not dest.exists():gk.render_png(cam,dest,(560,760))
                records.append({'action':row['id'],'view':view,'frame':f,'source_sha256':row['candidate_sha256'],'file':dest.relative_to(O).as_posix(),'sha256':read.sha(dest)})
            if f==811 or (f-691)%20==0:print('## R148 RENDER',row['id'],'phase',f,'seconds',round(time.time()-began,1),flush=True)
        assert read.sha(src)==row['candidate_sha256']
    (O/('proof_manifest.json' if proof else 'render_manifest.json')).write_text(json.dumps({'schema':'r148-native-render/1','proof_only':proof,'lighting':cfg['lighting']['preset'],'fps':30,'frames':records},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
