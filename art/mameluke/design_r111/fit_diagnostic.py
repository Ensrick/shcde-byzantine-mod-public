"""Locate actual cuff/shaft overlaps and render unchanged failed equipped poses."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from mathutils.bvhtree import BVHTree
fit=load('r111_fit_diagnostic_renderer',H.parent/'design_r93/fit.py')
style=sys.argv[sys.argv.index('--')+1]
bank=read('design_r111/'+style+'_scene_receipt_FAILED_FIT_PROBE.json');assert sha(bank['scene'])==bank['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=bank['scene']);cam=fit.setup_render(8);s=bpy.context.scene;s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU';s.cycles.use_denoising=True;s.render.use_persistent_data=True
out=O/'fit_diagnostic'/style;assert not out.exists();out.mkdir(parents=True)
chosen=[]
for ident in bank['presets']:
    candidates=[v for v in bank['failed_fit_samples'] if v['id']==ident]
    if not candidates:continue
    chosen.append(max(candidates,key=lambda v:sum(z['exposed_hand_crossings'] for z in v['cuff'].values())+sum(v['weapon']['unintended_crossings'].values())))
    weapon=[v for v in candidates if v['weapon']['unintended_crossings']]
    if weapon and weapon[0] not in chosen:chosen.append(weapon[0])
report=[]
for case in chosen:
    p=bank['presets'][case['id']];activate(p);f=case['frame'];a.frame(f);r=bpy.data.objects[a.ACTOR]
    wrist=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);elbow=np.array((r.matrix_world@r.pose.bones['lowerarm_r'].matrix).translation);axis=wrist-elbow;axis/=np.linalg.norm(axis)
    row={'id':case['id'],'frame':f,'original_failure':case,'wrist_world':wrist.tolist(),'contacts':{},'rendered':[]}
    weapon=bpy.data.objects[LANCE if p['loadout']=='lance' else a.SWORD];v,t=old.skin_mesh(weapon)
    for n,count in case['weapon']['unintended_crossings'].items():
        ob=bpy.data.objects[n];q,u=old.skin_mesh(ob)
        pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True))
        points=old.grip_geometry.points(v,t,q,u,pairs);assert len(points)
        relative=points-wrist;along=relative@axis;radial=np.linalg.norm(relative-along[:,None]*axis,axis=1)
        row['contacts'][n]={'actual_contact_points':len(points),'world_bounds':[points.min(0).tolist(),points.max(0).tolist()],'wrist_distance_m':[float(np.linalg.norm(relative,axis=1).min()),float(np.linalg.norm(relative,axis=1).max())],'forearm_station_m':[float(along.min()),float(along.max())],'forearm_radial_m':[float(radial.min()),float(radial.max())]}
    for view in ['quarter','right','grip']:
        if view=='grip':target=(wrist+np.array([0,0,.02])).tolist();direction=[1,.4,-.12];ortho=.65
        else:target=[0,0,1.35];direction=[.72,.7,-.24] if view=='quarter' else [1,0,-.16];ortho=4.8
        fit.old.gk.aim_camera(cam,target,direction,ortho)
        path=out/(p['id']+'_'+str(int(f)).zfill(3)+'_'+view+'.png');fit.old.gk.render_png(cam,path,(720,720));row['rendered'].append({'path':str(path),'sha256':sha(path)})
    report.append(row);print('## actual fit diagnostic',p['id'],f,row['contacts'],flush=True)
write(style+'_fit_diagnostic.json',report)
