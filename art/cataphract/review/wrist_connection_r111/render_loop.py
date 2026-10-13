"""Complete native rest loop and same-camera wrist before/after playback."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
rec=n.read(H/'scene_receipt.json');checks=n.read(H/'saved_checks.json')
assert checks['maximum_rim_wrist_distance_m']<.010 and checks['maximum_fist_crossings']==0
assert rec['scene_sha256']==checks['candidate_sha256']
body=n.read(H.parent/'rider_rest_r110/render_receipt.json');proof=n.read(H/'proof_receipt_B.json')
cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rows=[]
for stage,path,digest in [('before',R/rec['source'],rec['source_sha256']),('after',R/rec['scene'],rec['scene_sha256'])]:
    assert n.sha(path)==digest;bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.render.use_motion_blur=False;s.render.use_border=False
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
    for d in prefs.devices:d.use=d==gpu[0]
    s.cycles.device='GPU';cam=n.gk.ensure_camera('R111 whole original rest / fitted wrist')
    banks={'wrist':proof['camera_bank']['wrist_side']}
    if stage=='after':
        for name,value in body['cameras'].items():banks[name]=(value['target'],value['direction'],value['ortho'],(480,480))
    for name,(center,direction,ortho,size) in banks.items():
        n.gk.aim_camera(cam,center,direction,ortho)
        for f in body['native_phases']:
            s.frame_set(f);bpy.context.view_layer.update();poses={o.name:n.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
            out=W/'loop'/stage/name/f'p{f:03d}.png';out.parent.mkdir(parents=True,exist_ok=True);assert not out.exists()
            n.gk.render_png(cam,out,(480,480));bpy.context.view_layer.update();assert poses=={o.name:n.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
            rows.append({'stage':stage,'view':name,'frame':f,'path':out.relative_to(R).as_posix(),'sha256':n.sha(out),'scene_sha256':digest})
        print('## R111 complete native loop rendered',stage,name,flush=True)
(H/'loop_render_receipt.json').write_text(json.dumps({'source_sha256':rec['source_sha256'],
    'candidate_sha256':rec['scene_sha256'],'fps':20,'duration_seconds':3.6,'native_phases':body['native_phases'],
    'body_camera_bank':body['cameras'],'wrist_camera':proof['camera_bank']['wrist_side'],'native_frames':rows,
    'method':'Actual saved native source/candidate, identical fixed wrist camera and preserved R110 body camera bank, native40fps sampled at20fps. Cycles16, exact Hoplite lighting/material flags; no posing/cache/mesh changes.'},indent=2)+'\n',encoding='utf8')
