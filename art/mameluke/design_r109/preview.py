from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
fit=load('r109_production_fit',H.parent/'design_r93/fit.py')
VIEWS={'game':[-.7,1,-.7047458170621991],'quarter':[-.7,1,-.28],'front':[0,1,-.16],'right':[1,0,-.16],'back':[0,-1,-.16],'left':[-1,0,-.16]}
style=sys.argv[sys.argv.index('--')+1];bank=read('design_r109/'+style+'_scene_receipt.json')
assert sha(bank['scene'])==bank['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=bank['scene'])
cam=fit.setup_render(4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
devices=[]
for dev in prefs.devices:
    dev.use=dev.type=='OPTIX'
    if dev.use:devices.append(dev.name)
assert devices;s.cycles.device='GPU'
config=a.R/'art/hoplite/sprites/sprite_config.json';assert sha(config)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
rows=[]
for ident,p in bank['presets'].items():
    activate(p);folder=O/'frames'/ident;assert not folder.exists();folder.mkdir(parents=True)
    # Original integer40fps phases, complete cycle with no time change. Both
    # cameras per native pose avoid reevaluating the same heavy outfit twice.
    shots=[(view,f,'loop') for f in range(1,33) for view in ['game','quarter']]
    shots += [(v,9,'proof') for v in VIEWS]+[('grip',9,'proof')]
    for view,f,stage in shots:
        if s.frame_current!=f or s.frame_subframe:a.frame(f)
        r=bpy.data.objects[a.ACTOR];axes=limits(r)
        pose=np.array([b.matrix for b in r.pose.bones]);horse=np.array([b.matrix for b in bpy.data.objects[a.HORSE].pose.bones]);world=np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])
        if view=='grip':target=list((r.matrix_world@r.pose.bones['hand_r'].matrix).translation+Vector((0,0,.02)));direction=[1,.4,-.12];ortho=.65
        else:target=[0,-.3,1.6 if p['loadout']=='lance' else 1.15];direction=VIEWS[view];ortho=4.5 if p['loadout']=='lance' else 3.35
        fit.old.gk.aim_camera(cam,target,direction,ortho);s.cycles.samples=8 if stage=='proof' else 4
        file=folder/(stage+'_'+view+'_'+str(f).zfill(3)+'.png');assert not file.exists();fit.old.gk.render_png(cam,file,(640,640) if stage=='proof' else (448,448));bpy.context.view_layer.update()
        error=max(a.err(pose,[b.matrix for b in r.pose.bones]),a.err(horse,[b.matrix for b in bpy.data.objects[a.HORSE].pose.bones]),a.err(world,[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]));assert error<2e-5
        rows.append({'id':ident,'view':view,'frame':f,'stage':stage,'path':str(file),'sha256':sha(file),'native_sha256':bank['scene_sha256'],'render_pose_error':error,'native_limit_axes':axes,'camera':{'target':target,'direction':direction,'ortho':ortho}})
        write(style+'_render_progress.json',rows)
        print('## native slow riding preview',ident,stage,view,f,flush=True)
write(style+'_render_receipt.json',{'images':rows,'native':bank['scene_sha256'],'production_config_sha256':sha(config),'gpu_devices':devices,'native_fps':40,'loop_frames':32,'loop_seconds':0.8,'author_review':'pending'})
