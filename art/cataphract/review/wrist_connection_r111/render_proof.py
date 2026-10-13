"""Quick matched native wrist and shoulder-to-hand views before motion validation."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
rec=n.read(H/'scene_receipt.json');cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rows=[];bank=None
for stage,path,digest in [('before',R/rec['source'],rec['source_sha256']),('after',R/rec['scene'],rec['scene_sha256'])]:
    assert n.sha(path)==digest;bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];w=rig.matrix_world@rig.pose.bones['hand_r'].head
    shoulder=rig.matrix_world@rig.pose.bones['upperarm_r'].head;elbow=rig.matrix_world@rig.pose.bones['lowerarm_r'].head
    if bank is None:
        side=1 if w.x<0 else -1;target=(shoulder+w+elbow)/3
        bank={'wrist_front':(list(w),(0,1,-.1),.27,(640,640)),
              'wrist_side':(list(w),(side,0,-.1),.27,(640,640)),
              'wrist_quarter':(list(w),(side,1,-.12),.27,(640,640)),
              'arm_front':(list(target),(0,1,-.15),.82,(640,800)),
              'arm_side':(list(target),(side,0,-.15),.82,(640,800)),
              'arm_quarter':(list(target),(side,1,-.15),.82,(640,800)),
              'arm_unobstructed':(list(target),(side,1,-.15),.82,(640,800))}
    rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.render.use_motion_blur=False;s.render.use_border=False
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
    for d in prefs.devices:d.use=d==gpu[0]
    s.cycles.device='GPU';cam=n.gk.ensure_camera('R111 actual wrist proof')
    for view,(center,direction,ortho,size) in bank.items():
        hidden=[]
        if view=='arm_unobstructed':
            for name in ['R97_R72_10_00','R97_R72_10_01','R97_R72_10_02','R110_Coupled_Rest_Cloth']:
                o=bpy.data.objects[name];hidden.append((o,o.hide_render));o.hide_render=True
        n.gk.aim_camera(cam,center,direction,ortho);dest=W/'proof_B'/stage/(view+'.png');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
        n.gk.render_png(cam,dest,size);rows.append({'stage':stage,'view':view,'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest),'frame':0,'scene_sha256':digest})
        for o,value in hidden:o.hide_render=value
    print('## R111 actual native quick wrist/arm proof rendered',stage,flush=True)
(H/'proof_receipt_B.json').write_text(json.dumps({'candidate_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],
    'native_phases':[0],'camera_bank':bank,'images':rows,'method':'Native Cycles24, actual Hoplite lights/material flags; matched fixed cameras. Shield/cape hidden for the single unsaved unobstructed diagnostic only. No hand posing or image repair.'},indent=2)+'\n',encoding='utf8')
