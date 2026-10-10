"""Native source comparison and uncluttered whole shoulder-to-hand diagnostic."""
import sys,json,hashlib
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import render_sprites as rs,gear_kit as gk
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    inputs=json.loads((O/'inputs.json').read_text(encoding='utf-8'))
    master=json.loads((O/'entry_gallop_stop_native_receipt.json').read_text(encoding='utf-8'))
    attentive=json.loads((O/'attentive_native_receipt.json').read_text(encoding='utf-8'))
    before=inputs['sources']['attentive']
    cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_text(encoding='utf-8'))['config']
    phases=[('before_attentive',before,1),('after_attentive',attentive,1),('lower_mid',master,31),('gallop',master,61),('raise_mid',master,103)]
    views={'front':(0,1,-.08),'side':(1,0,-.08),'quarter':(1,1,-.08)}
    rows=[];directory=O/'frames'/'armproof';directory.mkdir(parents=True,exist_ok=True)
    for label,source,frame in phases:
        p=R/source['candidate'];assert sha(p)==source['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;sc.frame_set(frame)
        rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset'])
        prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
        for device in prefs.devices:device.use=device.type=='OPTIX'
        sc.cycles.device='GPU';sc.render.threads=2
        omitted=[]
        for ob in sc.objects:
            if ob.type=='MESH' and ('VikingShiel' in ob.name or 'Cloth' in ob.name or 'Mantle' in ob.name):ob.visible_camera=False;omitted.append(ob.name)
        cam=gk.ensure_camera('R142_Whole_Arm_Diagnostic')
        for view,direction in views.items():
            gk.aim_camera(cam,Vector((-.12,0,1.95)),Vector(direction),1.7)
            dest=directory/(label+'_'+view+'.png');gk.render_png(cam,dest,(580,580))
            rows.append({'label':label,'view':view,'file':dest.relative_to(O).as_posix(),'sha256':sha(dest),'source':source['candidate'],
                'source_sha256':source['candidate_sha256'],'frame':frame,'diagnostic_camera_omissions':omitted})
        assert sha(p)==source['candidate_sha256']
    (O/'armproof_manifest.json').write_text(json.dumps({'schema':'r142-native-arm-comparison/1','lighting':cfg['lighting']['preset'],
        'target':[-.12,0,1.95],'ortho_scale':1.7,'views':views,'frames':rows,
        'diagnostic_only':'Shield omitted only for whole-chain visibility; production equipped previews retain shield/cape. Original source files unchanged.',
        'installed':False},indent=2)+'\n',encoding='utf-8')
    print('## R142 ARM PROOF COMPLETE',len(rows),'native before/after and transition diagnostics',flush=True)
if __name__=='__main__':main()
