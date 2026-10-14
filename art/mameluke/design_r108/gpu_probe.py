from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from preview import *
def enable_gpu():
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    selected=[]
    for d in prefs.devices:
        d.use=d.type=='OPTIX'
        if d.use:selected.append({'name':d.name,'type':d.type})
    assert selected,'No available OptiX device; preserve sources'
    bpy.context.scene.cycles.device='GPU'
    return selected
if __name__=='__main__':
    banks=json.loads((H/'banks_receipt.json').read_text());b=banks['scale'];assert a.g.sha(b['scene'])==b['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=b['scene']);activate(b['presets']['scale_saber_relaxed'])
    cam=fit.setup_render(4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
    devices=enable_gpu();a.frame(1);fit.old.gk.aim_camera(cam,[0,-.3,1.15],VIEWS['game'],3.35)
    out=O/'gpu_probe';assert not out.exists();out.mkdir();p=out/'game_001.png';before=np.array([bone.matrix for bone in bpy.data.objects[a.ACTOR].pose.bones]);t=time.monotonic();fit.old.gk.render_png(cam,p,(416,416));elapsed=time.monotonic()-t
    error=a.err(before,[bone.matrix for bone in bpy.data.objects[a.ACTOR].pose.bones]);assert error<2e-5
    write('gpu_probe_receipt.json',{'scene_sha256':b['scene_sha256'],'frame':1,'path':str(p),'sha256':a.g.sha(p),'devices':devices,'seconds':elapsed,'native_pose_error':error,'renderer':'Same Cycles production configuration,4samples/416px/denoise; only process-local OptiX device selection. No preferences saved.','comparison_CPU':str(O/'loops/scale_saber_relaxed/game_001.png')})
