"""Exact R109 camera/light bank for native before/after rider comparison."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';old=H.parent/'relaxed_idle_r109'
sys.path.insert(0,str(old));import native as n
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
rare='--' in sys.argv and sys.argv[-1]=='rare';prefix='rare_' if rare else '';render_root=W/('rare_renders' if rare else 'renders')
rec=n.read(H/(prefix+'scene_receipt.json'));check=n.read(H/(prefix+'saved_checks.json'));assert not check['faults'] and not any(check['outside_original_sewn_zone_maxima'].values())
assert rec['scene_sha256']==check['candidate_sha256']==n.sha(R/rec['scene']);bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));s=bpy.context.scene
bank=n.read(old/'head_turn_render_receipt.json');cfg=n.read(R/'art/hoplite/sprites/sprite_config.json')
rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.render.use_motion_blur=False;s.render.use_border=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('R110 source-matched rest review');rows=[]
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
from mathutils import Vector
for name,b in bank['cameras'].items():
    n.gk.aim_camera(cam,b['target'],b['direction'],b['ortho'])
    axes=np.array(cam.matrix_world.to_3x3());center=np.array(b['target'])
    for f in bank['native_phases']:
        s.frame_set(f);bpy.context.view_layer.update()
        q=np.concatenate([n.gk.world_mesh(o)[0] for o in visible]);view=(q-center)@axes
        assert np.max(np.abs(view[:,:2]))<b['ortho']/2,('Candidate clipping fixed comparison camera',name,f)
        dest=render_root/name/f'p{f:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
        before={o.name:n.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
        n.gk.render_png(cam,dest,(480,480));bpy.context.view_layer.update()
        assert before=={o.name:n.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
        rows.append({'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest),'frame':f,'view':name})
    print('## R110 complete source-matched view rendered',name,flush=True)
# Current rider closeups use exactly the same old camera construction/targets.
close_names=['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots','R97_Cataphract_Helmet','R110_Coupled_Rest_Cloth','R110_Coupled_Rest_Plume','R97_R72_10_00','R97_R72_10_01','R97_R72_10_02']
s.frame_set(0);bpy.context.view_layer.update();q=np.concatenate([n.gk.world_mesh(bpy.data.objects[x])[0] for x in close_names]);center=(q.min(0)+q.max(0))/2
for name,direction in {'front':(0,1,-.15),'right':(1,0,-.15),'left':(-1,0,-.15),'back':(0,-1,-.15)}.items():
    n.gk.aim_camera(cam,center,direction,1.85);dest=render_root/'close'/f'{name}.png';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();n.gk.render_png(cam,dest,(640,720));rows.append({'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest),'frame':0,'view':name})
(H/(prefix+'render_receipt.json')).write_text(json.dumps({'candidate_sha256':rec['scene_sha256'],'cameras':bank['cameras'],'native_phases':bank['native_phases'],'fps':20,'duration_seconds':3.6,'native_views':rows,'source_render_receipt_sha256':n.sha(old/'head_turn_render_receipt.json'),'method':'Same immutable R109 fixed cameras, Hoplite lights/material flags/Cycles16/OptiX. Source frames reused only after checking recorded source SHA and original render hashes; no scene-facing rotation or image edits.'},indent=2)+'\n',encoding='utf8')
print('## R110 native full rider rest review rendered',flush=True)
