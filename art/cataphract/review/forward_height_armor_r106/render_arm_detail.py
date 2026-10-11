"""Actual weapon-side chain and unobstructed arm proof; transient hiding only."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf8'));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf8'));rows=[]
for label,path,sha in [('before',rec['source'],rec['source_sha256']),('after',rec['scene'],rec['scene_sha256'])]:
    assert c.sha(R/path)==sha;bpy.ops.wm.open_mainfile(filepath=str(R/path));s=bpy.context.scene;s.frame_set(40);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU';cam=gk.ensure_camera('R106 actual weapon-side arm proof')
    target=rig.matrix_world@((rig.pose.bones['upperarm_r'].head+rig.pose.bones['hand_r'].head)/2)
    for view,direction in [('weapon_side',(1,0,-.08)),('arm_cutaway',(.65,-1,-.10))]:
        hidden=[]
        if view=='arm_cutaway':
            for n in ['R93_Cataphract_Native_Cloth_Cloak_R1','R100_Shield_00_Part_0','R100_Shield_00_Part_1']:
                ob=bpy.data.objects[n];hidden.append((ob,ob.hide_render));ob.hide_render=True
        gk.aim_camera(cam,target,direction,1.05);dest=W/f'{label}_{view}.png';assert not dest.exists();gk.render_png(cam,dest,(700,700))
        for ob,v in hidden:ob.hide_render=v
        rows.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'view':view,'label':label,'frame':40,'direction':direction,'transient_hide':[o.name for o,v in hidden]})
(H/'arm_detail_receipt.json').write_text(json.dumps({'actor_unturned':True,'no_scene_saved':True,'rows':rows},indent=2)+'\n',encoding='utf8')
print('## R106 actual right arm and cutaway proofs saved',flush=True)
