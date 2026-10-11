from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf8'));check=json.loads((H/'saved_checks.json').read_text(encoding='utf8'));assert not check['faults']
p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf8'));rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';cam=gk.ensure_camera('R106 complete forward action');rows=[]
cameras=json.loads((H.parent/'current_shield_lance_r103/render_receipt.json').read_text(encoding='utf8'))['cameras']
for view,v in cameras.items():
    gk.aim_camera(cam,v['target'],v['direction'],v['ortho']*1.08)
    for f in (range(100) if view=='quarter' else range(0,101,4)):
        s.frame_set(f);bpy.context.view_layer.update();dest=W/'action'/view/f'p{f:03d}.png';assert not dest.exists();dest.parent.mkdir(parents=True,exist_ok=True)
        gk.render_png(cam,dest,(640,640));rows.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'f':f,'view':view})
    print('## R106 complete native action rendered',view,flush=True)
# Matching native source/raised-thrust proof of actual delivery and palm contact.
for label,path,sha in [('before',rec['source'],rec['source_sha256']),('after',rec['scene'],rec['scene_sha256'])]:
    assert c.sha(R/path)==sha;bpy.ops.wm.open_mainfile(filepath=str(R/path));s=bpy.context.scene;s.frame_set(40);bpy.context.view_layer.update()
    rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.cycles.device='GPU';cam=gk.ensure_camera('R106 matched delivery proof')
    gk.aim_camera(cam,[-.27,-1.15,1.68],[-1,0,-.07],3.5);dest=W/f'{label}_delivery.png';gk.render_png(cam,dest,(1000,550));rows.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'f':40,'view':label+'_delivery'})
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];target=rig.matrix_world@rig.pose.bones['hand_r'].head
    for view,d in [('grip_quarter',(-.65,1,-.1)),('arm_side',(-1,0,-.1)),('arm_front',(0,1,-.1))]:
        if view!='grip_quarter':target=rig.matrix_world@((rig.pose.bones['upperarm_r'].head+rig.pose.bones['hand_r'].head)/2)
        gk.aim_camera(cam,target,d,.85 if view=='grip_quarter' else 1.15);dest=W/f'{label}_{view}.png';gk.render_png(cam,dest,(700,700));rows.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'f':40,'view':label+'_'+view})
    print('## R106 proof rendered',label,flush=True)
(H/'action_render_receipt.json').write_text(json.dumps({'candidate_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],'complete_action_seconds':2.5,'native_fps':40,'quarter_frames':100,'side_rear_samples':26,'cameras':cameras,'actor_unturned':True,'one_finish':True,'rows':rows},indent=2)+'\n',encoding='utf8')
