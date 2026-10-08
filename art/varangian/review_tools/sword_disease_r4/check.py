import bpy,json,math,hashlib,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from strap_target import local_anchor
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r4'
r=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));p=OUT/r['candidate'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
for o in sc.objects:
    if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
coverage={}
def surface(n,lower=False):
    o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    co=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',co);world=np.array(e.matrix_world);v=co.reshape(-1,3)@world[:3,:3].T+world[:3,3]
    tri=np.empty(len(m.loop_triangles)*3,dtype=np.int32);m.loop_triangles.foreach_get('vertices',tri);tri=tri.reshape(-1,3);e.to_mesh_clear()
    if lower:
        assert len(v)==len(o.data.vertices)
        groups={g.index for g in o.vertex_groups if g.name.startswith(('thigh_','calf_','foot_','ball_'))};selected={p.index for p in o.data.vertices if sum(w.weight for w in p.groups if w.group in groups)>.5};assert selected
        tri=tri[np.isin(tri,list(selected)).any(axis=1)]
    assert len(v)>0 and len(tri)>0,(n,'EMPTY')
    coverage[n+(' | legs' if lower else '')]={'vertices':len(v),'triangles':len(tri)}
    return {'vertices':v,'triangles':tri,'lo':v.min(axis=0),'hi':v.max(axis=0),'tree':None},float(v[:,2].min())

def contacts(a,b):
    # Strictly disjoint actual world bounds prove triangle separation. Overlapping
    # bounds never prove contact or justify a seam exclusion; audit their BVHs.
    if np.any(a['hi']<b['lo']) or np.any(b['hi']<a['lo']):return 0
    for s in (a,b):
        if s['tree'] is None:s['tree']=BVHTree.FromPolygons(s['vertices'].tolist(),s['triangles'].tolist(),all_triangles=True)
    return len(a['tree'].overlap(b['tree']))
# Explicit geometric75deg local-axis bound. Only numerical decomposition
# tolerance is permitted; this follower has no native soft strap solver.
strap_soft_tolerance_deg=.01
rows=[];lengths={b.name:(b.tail-b.head).length for b in rig.pose.bones};prev=None;fingererr=0;hold=None;hold_error=0;mount_error=0;strap_error=0;strap_angle_max=0
times=[0,12,18,24,30,31,32,33,36,48,60,78,102,132,162] if 'probe' in sys.argv else [i/2 for i in range(325)]
for i,t in enumerate(times):
    sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
    for n,m in r['original_finger_pose'].items():fingererr=max(fingererr,max(abs(x-y) for a,b in zip(Matrix(m),rig.pose.bones[n].matrix_basis) for x,y in zip(a,b)))
    for n,m in r.get('mounts',{}).items():
        if n.endswith('Weapon') and t>1 and 'held' not in sys.argv:continue
        if n.endswith('Shield') and 'shield_strap' in r:
            st=r['shield_strap'];arm=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;board=bpy.data.objects[n].matrix_world
            strap_error=max(strap_error,((arm@local_anchor(st,t))-(board@Vector(st['shield_anchor_local']))).length)
            qp=arm.to_quaternion()@Matrix(st['original_forearm_matrix']).to_quaternion().inverted();qc=board.to_quaternion()@Matrix(st['original_shield_matrix']).to_quaternion().inverted();j=Quaternion(st['joint_frame_world_quaternion']);rel=(j.inverted()@qp.inverted()@qc@j).to_euler('XYZ');strap_angle_max=max(strap_angle_max,max(abs(math.degrees(x)) for x in rel))
            if t>1:continue
        bone='hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')
        actual=(rig.matrix_world@rig.pose.bones[bone].matrix).inverted()@bpy.data.objects[n].matrix_world
        mount_error=max(mount_error,max(abs(x-y) for a,b in zip(actual,Matrix(m)) for x,y in zip(a,b)))
    mats={b.name:b.matrix.copy() for b in rig.pose.bones};q={n:m.to_quaternion() for n,m in mats.items()};step=max((min(a.rotation_difference(prev[n]).angle,2*math.pi-a.rotation_difference(prev[n]).angle) for n,a in q.items()),default=0) if prev else 0;prev=q
    if t==132:hold=mats
    if t>132:hold_error=max(hold_error,max(abs(x-y) for n in hold for a,b in zip(hold[n],mats[n]) for x,y in zip(a,b)))
    row={'frame':t,'limb_length_error_m':max(abs((b.tail-b.head).length-lengths[b.name]) for b in rig.pose.bones),'half_frame_rotation_deg':math.degrees(step)}
    if t%1==0:
        names=['Varangian_Armour_Torso','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif']
        body={n:surface(n)[0] for n in names};body.update({n+' | legs':surface(n,True)[0] for n in ('Varangian_Armour_BG','Varangian_Armour_Torso')})
        shield,sz=surface('Varangian_Core_sword_shield_Shield');sword,wz=surface('Varangian_Core_sword_shield_Weapon')
        row.update(shield_contacts={n:contacts(shield,s) for n,s in body.items()},sword_contacts={n:contacts(sword,s) for n,s in body.items()},sword_shield=contacts(sword,shield),shield_min_z=sz,sword_min_z=wz)
    rows.append(row)
    if 'probe' not in sys.argv and t%1==0:
        if any(row.get('shield_contacts',{}).values()) or any(row.get('sword_contacts',{}).values()) or row.get('sword_shield') or min(row.get('shield_min_z',1),row.get('sword_min_z',1))<=-.009:
            (OUT/'failed_contact_first_sample.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'all_passed':False,'completed_sample_count':len(rows),'first_failed_sample':row,'coverage':coverage,'limits':'Fail-fast partial audit; not complete-action coverage.'},indent=2))
            raise AssertionError(('FIRST_ACTUAL_CONTACT_FAILURE',row))
    if i%60==0:print('DEATH_CHECK',t,flush=True)
rec={'candidate_sha256':r['candidate_sha256'],'original_bones':len(rig.data.bones),'sample_count':len(rows),'relative_mount_error':mount_error,'shield_strap_anchor_error_m':strap_error,'shield_strap_joint_angle_max_deg':strap_angle_max,'shield_strap_nominal_limit_deg':r['shield_strap']['angular_limit_deg'],'shield_strap_soft_tolerance_deg':strap_soft_tolerance_deg,'shield_strap_observed_overshoot_deg':max(0,strap_angle_max-r['shield_strap']['angular_limit_deg']),'finger_basis_error':fingererr,'corpse_hold_matrix_error':hold_error,'actual_surface_coverage':coverage,'rows':rows,'all_passed':False,'limits':['Actual sampled surface intersections, no containment or continuous contact proof.','Cloth surfaces excluded; separate fresh solve and visual review.','Body-first Bullet is fitted onto original native lengths with explicit floor fit; shield arm additionally uses a native-length outward/reach and forearm-roll guide. Clinical calibration absent.','Shield guard mount retained through frame1; during death a shared anchor and bounded75deg passive pivot replace the rigid relative transform gate. Local angles are bounded geometrically to75deg with .01deg numerical decomposition tolerance. No shield rigid body or native strap solver; loosened attachment is an artist approximation.']}
(OUT/'saved_checks.json').write_text(json.dumps(rec,indent=2))
assert len(rig.data.bones)==65 and fingererr<1e-5 and hold_error<1e-4
assert mount_error<.003,('Equipment detached from fitted mounts',mount_error)
assert strap_error<.003 and strap_angle_max<r['shield_strap']['angular_limit_deg']+strap_soft_tolerance_deg,('Strap constraints changed',strap_error,strap_angle_max)
assert max(x['limb_length_error_m'] for x in rows)<1e-4
bad=[x for x in rows if x.get('shield_contacts') and any(x['shield_contacts'].values())]
assert not bad,('SHIELD_BODY_CROSSINGS',len(bad),bad[:3])
assert min(x.get('shield_min_z',1) for x in rows)>-.009,'Shield penetrates floor'
if 'held' not in sys.argv:
    assert not any(x.get('sword_shield') for x in rows),'Sword crosses shield'
    assert not any(any(x.get('sword_contacts',{}).values()) for x in rows),'Sword crosses body/head/legs'
    assert min(x.get('sword_min_z',1) for x in rows)>-.009,'Sword penetrates floor'
rec['all_passed']=True;(OUT/'saved_checks.json').write_text(json.dumps(rec,indent=2));print('DEATH_CHECKS_PASS',r['candidate_sha256'],flush=True)
