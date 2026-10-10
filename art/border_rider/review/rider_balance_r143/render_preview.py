"""Render complete fresh native cape/body at exactly the R142 review cameras."""
import sys,json,hashlib,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
P=R/'art/border_rider/review/spear_movement_transition_r142'
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import render_sprites as rs,gear_kit as gk
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    rec=json.loads((O/'balance_shot_receipt.json').read_text(encoding='utf-8'))
    p=Path(rec['candidate']);assert sha(p)==rec['candidate_sha256']
    assert not any(rec['max_contacts'].values())
    bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
    config=R/'art/border_rider/game_ready_r138/inputs.json';cfg=json.loads(config.read_text(encoding='utf-8'))['config']
    baseline=P/'entry_gallop_stop_full_render_manifest.json';old=json.loads(baseline.read_text(encoding='utf-8'))
    assert old['lighting']==cfg['lighting']['preset']=='hoplite-b' and old['samples']==24
    rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    assert any(d.type=='OPTIX' for d in prefs.devices)
    for d in prefs.devices:d.use=d.type=='OPTIX'
    sc.cycles.device='GPU';sc.render.threads=2
    active=[]
    for ob in sc.objects:
        if ob.type!='MESH':continue
        visible=ob.name.startswith('BR_R89_Display_') or ob.name in ('BR_R89_Native_Cloth_Display','BR_R89_Chest_Clasp','BR_R89_Neckline_Closure')
        ob.visible_camera=visible
        if visible:active.append(ob.name)
    assert sorted(active)==sorted(old['active_camera_meshes']),'Comparison camera-visible model changed'
    cam=gk.ensure_camera('R143_Balanced_Movement_Review');frames=O/'frames';frames.mkdir(exist_ok=True)
    phases=list(range(0,145,2));records=[];started=time.time()
    for view,direction in old['views'].items():
        gk.aim_camera(cam,Vector(old['target']),Vector(direction),old['orthographic_scale'])
        for i in phases:
            sc.frame_set(91+i);dest=frames/(view+f'_{i:03d}.png')
            if not dest.exists():gk.render_png(cam,dest,tuple(old['resolution']))
            records.append({'view':view,'phase':i,'native_frame':91+i,'time_s':i/30,'file':dest.relative_to(O).as_posix(),'sha256':sha(dest)})
        print('## R143 RENDER',view,len(phases),'complete phases',round(time.time()-started,1),'s',flush=True)
    report={'schema':'r143-native-balanced-review-frames/1','candidate':str(p),'candidate_sha256':rec['candidate_sha256'],
        'source_fps':30,'preview_fps':15,'views':old['views'],'target':old['target'],'orthographic_scale':old['orthographic_scale'],'resolution':old['resolution'],
        'lighting':cfg['lighting']['preset'],'samples':24,'active_camera_meshes':active,'frames':records,
        'baseline_manifest':baseline.relative_to(R).as_posix(),'baseline_manifest_sha256':sha(baseline),
        'config':config.relative_to(R).as_posix(),'config_sha256':sha(config),'source_unchanged':sha(p)==rec['candidate_sha256'],'installed':False}
    (O/'full_render_manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':main()
