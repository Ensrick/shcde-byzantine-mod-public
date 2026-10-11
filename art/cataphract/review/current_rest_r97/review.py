"""Reopen complete native fit, audit every baked phase, render three fixed views."""
from pathlib import Path
import bpy,json,sys,math,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';mode=sys.argv[-1]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(H.parent/'lift_lower_shake_r48')]
import gear_kit as gk,common as c,render_sprites as rs,safe_pose,timing
sys.path.insert(0,str(H));from appearance_visibility import set_source_visibility
rec=json.loads((H/(mode+'_scene_receipt.json')).read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['all_saved_mesh_hashes'].items())
expected=np.load(W/(mode+'_expected.npz'));native=np.load(R/rec['motion_capture']['capture']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];cape=bpy.data.objects['R97_Cataphract_Native_Cloth_Cloak_R1'];torso=bpy.data.objects['R97_Cataphract_R83_Full_Original_Torso'];boots=bpy.data.objects['R97_Cataphract_R83_Full_Original_boots'];carrier=bpy.data.objects['R97_Cataphract_Shield'];plume=bpy.data.objects['R97_Cataphract_Plume']
relative=Matrix(json.loads((H.parent/'scale_movement_r92/shield_mount_reference.json').read_text())['forearm_relative']);setup=json.loads(rig['cataphract_arm_guard_setup']);href=Vector(json.loads((H.parent/'shield_elbow_r81/baseline_and_reference.json').read_text())['reference']['hinge_upper_local'])
visibility=[]
for name in rec['appearance_objects']:
    ob=bpy.data.objects[name];reference=rec['source_appearance_visibility'][name.removeprefix('R97_')]
    assert ob.hide_render==(not reference),('Source visibility changed',name)
    assert ob.animation_data is None or ob.animation_data.action is None,('Unrelated appearance action',name)
    visibility.append({'object':name,'visible':not ob.hide_render})
def raw(ob):
    mods=[(m,m.show_viewport,m.show_render) for m in ob.modifiers]
    for m,_,_ in mods:m.show_viewport=m.show_render=False
    bpy.context.view_layer.update();q=gk.world_mesh(ob)[0]
    for m,v,r in mods:m.show_viewport=v;m.show_render=r
    bpy.context.view_layer.update();return q
directions={'quarter':(-.65,1,-.35),'side':(1,0,-.18),'opposite':(.65,-1,-.35)}
mats={n:np.array(Vector(d).normalized().to_track_quat('-Z','Y').to_matrix()) for n,d in directions.items()};bounds={n:[np.full(3,np.inf),np.full(3,-np.inf)] for n in directions}
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground'];shields=[bpy.data.objects['R97_R72_10_'+k] for k in ['00','01','02']]
rows=[];contacts=[];geometries=[]
for f in range(145):
    s.frame_set(f);bpy.context.view_layer.update()
    h=float(np.max(np.abs(np.array([np.array(b.matrix_basis) for b in horse.pose.bones])-native['horse_basis'][f])))
    head=float(np.max(np.abs(np.array(horse.matrix_world@horse.pose.bones['Head'].matrix)-native['head_world'][f])))
    rw=float(np.max(np.abs(np.array(rig.matrix_world)-expected['rider_world'][f])))
    rp=max(float(np.max(np.abs(np.array(rig.pose.bones[str(n)].matrix_basis)-a))) for n,a in zip(expected['rider_changed_names'],expected['rider_basis'][f]))
    protected=max(float(np.max(np.abs(np.array(rig.pose.bones[str(n)].matrix_basis)-a))) for n,a in zip(expected['protected_names'],expected['protected_bases']))
    cq=raw(cape);cloth=float(np.max(np.abs(cq-expected['cape'][f])));free=float(np.max(np.abs(cq[30:]-native['cloak_raw_world'][f,30:])))
    mount=float(np.max(np.abs(np.array(carrier.matrix_world)-np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@relative))))
    assert max(h,head,rw,rp,protected,cloth,free,mount)<8e-6,(f,h,head,rw,rp,protected,cloth,free,mount)
    u=(rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].head).normalized();lo=(rig.pose.bones['hand_l'].head-rig.pose.bones['lowerarm_l'].head).normalized();hinge=float(u.cross(lo).normalized().dot((rig.pose.bones['upperarm_l'].matrix.to_3x3()@href).normalized()));flex=math.degrees(u.angle(lo));assert hinge>.99 and 35<flex<95
    safe_pose.require_safe(rig,setup)
    rows.append({'frame':f,'horse_basis':h,'native_head_world':head,'rider_world':rw,'rider_changed_basis':rp,'protected_bases':protected,'cape_expected_m':cloth,'cape255_free_source_m':free,'shield_mount_m':mount,'shield_hinge':hinge,'shield_flex_deg':flex})
    if f%6==0:
        tree=gk.FrameTrees();targets=[torso,boots,*[bpy.data.objects[n] for n in rec['horse_targets']],'R97_Cataphract_Helmet']
        targets=[bpy.data.objects[t] if isinstance(t,str) else t for t in targets]
        contacts.append({'frame':f,'cape':{ob.name:tree.overlap(cape,ob) for ob in targets},'shield':{ob.name:sum(tree.overlap(sh,ob) for sh in shields) for ob in [torso,boots,bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']]}})
        q=np.concatenate([gk.world_mesh(ob)[0] for ob in visible]);assert np.isfinite(q).all()
        for n,m in mats.items():v=q@m;bounds[n][0]=np.minimum(bounds[n][0],v.min(0));bounds[n][1]=np.maximum(bounds[n][1],v.max(0))
        for ob in [torso,boots]:v,t=gk.world_mesh(ob);geometries.append({'frame':f,'object':ob.name,'vertices':len(v),'triangles':len(t)})
    if f%36==0:print('## R97 reopened native fidelity',mode,f,flush=True)
(H/(mode+'_saved_checks.json')).write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'source_appearance_visibility':visibility,'native_phases':rows,'contact_phases':contacts,'outfit_geometry':geometries,'coverage':'145 native baked samples at25ms; original fists/arm bases/current R81 hinge/source horse and fitted cloth.25 whole equipped geometry/contact phases. Triangle pairs are not containment or positive grip/contact certificates. Source R46/R48 skinned barding/rigid plume remain separate physics gaps.'},indent=2)+'\n')
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.render.use_motion_blur=False;s.render.use_border=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d in gpu
s.cycles.device='GPU';cam=gk.ensure_camera('R97 Current Rest Fixed Review');frames=[2*p for p in timing.review_phases(mode)];cameras={n:{'target':(mats[n]@((a+b)/2)).tolist(),'direction':directions[n],'ortho':float(max(b[0]-a[0],b[1]-a[1])*1.13)} for n,(a,b) in bounds.items()};outputs=[]
def render(dest,res):
    assert not dest.exists(),dest
    before={o.name:[np.array(b.matrix) for b in o.pose.bones] for o in [rig,horse]};gk.render_png(cam,dest,res);bpy.context.view_layer.update()
    drift=max(float(np.max(np.abs(np.array([np.array(b.matrix) for b in o.pose.bones])-before[o.name]))) for o in [rig,horse]);assert drift<8e-6,drift
    outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'post_render_pose_max_error':drift})
for view,config in cameras.items():
    gk.aim_camera(cam,config['target'],config['direction'],config['ortho'])
    for f in frames:
        s.frame_set(f);bpy.context.view_layer.update();render(W/'renders_b'/mode/view/f'p{f:03d}.png',(480,480))
    print('## R97 whole view rendered',mode,view,len(frames),flush=True)
s.frame_set(0);bpy.context.view_layer.update();q=np.concatenate([gk.world_mesh(ob)[0] for ob in [torso,boots,bpy.data.objects['R97_Cataphract_Helmet'],*shields]]);center=(q.min(0)+q.max(0))/2
for label,direction in {'front':(0,1,-.15),'rider_right':(1,0,-.15),'rider_left':(-1,0,-.15),'back':(0,-1,-.15)}.items():
    gk.aim_camera(cam,center,direction,1.8);render(W/'renders_b'/mode/'close'/f'{label}.png',(640,720))
(H/(mode+'_render_receipt.json')).write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'frames':outputs,'native_phases':frames,'durations_ms':[v*25 for v in np.diff(frames+[144]).tolist()],'fixed_cameras':cameras,'method':'Actual saved native candidate, production Cycles16sample/OptiX/hoplite light preset; one steel finish. Camera moves only; no facing turn of a live modifier hierarchy.'},indent=2)+'\n');print('## R97 complete action rendered',mode,flush=True)
