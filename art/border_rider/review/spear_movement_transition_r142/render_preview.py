"""Actual equipped native R142 motion, fixed cameras; no sprite art replacement."""
import sys,json,hashlib,math,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import render_sprites as rs,gear_kit as gk
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    args=sys.argv[sys.argv.index('--')+1:];kind=args[0];mode=args[1] if len(args)>1 else 'full'
    assert kind in ('entry_gallop_stop','attentive') and mode in ('probe','full')
    shot=args[2] if len(args)>2 else ('movement_shot' if kind=='entry_gallop_stop' else 'attentive_shot')
    assert shot in ('movement_shot','movement2_shot','attentive_shot','attentive2_shot')
    rec=json.loads((O/(shot+'_receipt.json')).read_text(encoding='utf-8'))
    p=Path(rec['candidate']);assert sha(p)==rec['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
    cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_text(encoding='utf-8'))['config']
    rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    assert any(d.type=='OPTIX' for d in prefs.devices)
    for d in prefs.devices:d.use=d.type=='OPTIX'
    sc.cycles.device='GPU';sc.render.threads=2
    # Camera visibility is independent of keyed hide_render (the R138 failure).
    active=[]
    for ob in sc.objects:
        if ob.type!='MESH':continue
        visible=ob.name.startswith('BR_R89_Display_') or ob.name in ('BR_R89_Native_Cloth_Display','BR_R89_Chest_Clasp','BR_R89_Neckline_Closure')
        ob.visible_camera=visible
        if visible:active.append(ob.name)
    assert 'BR_R89_Native_Cloth_Display' in active and len(active)>20
    target=(0,0,1.7);scale=5.3
    views={'quarter':(1,1,-.25),'spear_side':(1,0,-.2),'game':(-.6,1,-.67)}
    cam=gk.ensure_camera('R142_Native_Movement_Review')
    frames=O/'frames'/kind/shot;frames.mkdir(parents=True,exist_ok=True)
    last=144 if kind=='entry_gallop_stop' else 320
    phases=[0,18,24,30,36,42,54,66,84,90,96,108,114,144] if kind=='entry_gallop_stop' and mode=='probe' else list(range(0,last+1,2))
    if kind=='attentive' and mode=='probe':phases=[0,40,80,120,160,200,240,280,320]
    records=[];started=time.time()
    for view,direction in views.items():
        gk.aim_camera(cam,Vector(target),Vector(direction),scale)
        for i in phases:
            sc.frame_set(91+i)
            dest=frames/(view+f'_{i:03d}.png')
            if not dest.exists():gk.render_png(cam,dest,(600,680))
            records.append({'view':view,'phase':i,'native_frame':91+i,'time_s':i/30,'file':dest.relative_to(O).as_posix(),'sha256':sha(dest)})
        print('## R142 RENDER',kind,mode,view,len(phases),'frames',round(time.time()-started,1),'s',flush=True)
    report={'schema':'r142-native-review-frames/1','kind':kind,'mode':mode,'shot':shot,'candidate':str(p),'candidate_sha256':rec['candidate_sha256'],
        'source_fps':30,'preview_fps':15,'views':views,'target':target,'orthographic_scale':scale,'resolution':[600,680],
        'lighting':cfg['lighting']['preset'],'samples':24,'active_camera_meshes':active,'frames':records,
        'source_unchanged':sha(p)==rec['candidate_sha256'],'installed':False}
    (O/(kind+'_'+mode+'_render_manifest.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
