"""Three complete fixed-camera native idle views and useful armor close-ups."""
from pathlib import Path
import bpy,sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
mode=sys.argv[-1];rec=read(H/f'{mode}_scene_receipt.json');check=read(H/f'{mode}_saved_checks.json')
clearance=read(H/f'{mode}_sewn_clearance_N.json')
assert not check['faults'] and not any(clearance['outside_authored_sewn_region_maxima'].values())
assert clearance['candidate_sha256']==rec['scene_sha256'] and clearance['native_check_sha256']==sha(H/f'{mode}_saved_checks.json')
p=R/rec['scene'];assert sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
directions={'quarter':(-.65,1,-.35),'side':(1,0,-.18),'rear':(.65,-1,-.35)}
from mathutils import Vector
matrices={n:np.array(Vector(d).normalized().to_track_quat('-Z','Y').to_matrix()) for n,d in directions.items()}
bounds={n:[np.full(3,np.inf),np.full(3,-np.inf)] for n in directions}
for f in range(0,145,6):
    s.frame_set(f);bpy.context.view_layer.update();q=np.concatenate([gk.world_mesh(o)[0] for o in visible]);assert np.isfinite(q).all()
    for name,m in matrices.items():
        v=q@m;bounds[name][0]=np.minimum(bounds[name][0],v.min(0));bounds[name][1]=np.maximum(bounds[name][1],v.max(0))
cfg=read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.render.use_motion_blur=False;s.render.use_border=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=gk.ensure_camera('R109 Relaxed Idle Fixed Review');rows=[];cameras={};frames=list(range(0,144,2))
def render(dest,size):
    dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists(),dest
    before={o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'};gk.render_png(cam,dest,size);bpy.context.view_layer.update()
    assert before=={o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
    rows.append({'path':dest.relative_to(R).as_posix(),'sha256':sha(dest),'frame':s.frame_current+s.frame_subframe})
for name,direction in directions.items():
    a,b=bounds[name];target=matrices[name]@((a+b)/2);ortho=float(max(b[0]-a[0],b[1]-a[1])*1.12)
    cameras[name]={'direction':direction,'target':target.tolist(),'ortho':ortho}
    gk.aim_camera(cam,target,direction,ortho)
    for f in frames:
        s.frame_set(f);bpy.context.view_layer.update();render(W/'renders'/mode/name/f'p{f:03d}.png',(480,480))
    print('## R109 full idle view rendered',mode,name,flush=True)
close_objects=[bpy.data.objects[n] for n in ['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots','R97_Cataphract_Helmet','R109_Current_Idle_Cloth','R109_Current_Idle_Plume','R97_R72_10_00','R97_R72_10_01','R97_R72_10_02']]
s.frame_set(0);bpy.context.view_layer.update();q=np.concatenate([gk.world_mesh(o)[0] for o in close_objects]);center=(q.min(0)+q.max(0))/2
for name,direction in {'front':(0,1,-.15),'right':(1,0,-.15),'left':(-1,0,-.15),'back':(0,-1,-.15)}.items():
    gk.aim_camera(cam,center,direction,1.85);render(W/'renders'/mode/'close'/f'{name}.png',(640,720))
(H/f'{mode}_render_receipt.json').write_text(json.dumps({'candidate_sha256':rec['scene_sha256'],'native_phases':frames,'duration_seconds':3.6,'fps':20,'cameras':cameras,'native_views':rows,'lighting':cfg['lighting'],'method':'Native saved candidate, fixed-camera Cycles16/OptiX with established sprite lights. One steel finish; full recovery/loop. No hierarchy facing rotation, scene rewrite or sprite edits.'},indent=2)+'\n',encoding='utf8')
print('## R109 complete native relaxed idle rendered',mode,flush=True)
