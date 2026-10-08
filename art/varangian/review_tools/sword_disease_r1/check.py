import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r1'
r=json.loads((OUT/'manifest.json').read_text());p=OUT/r['candidate'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
for o in sc.objects:
    if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
coverage={}
def surface(n,lower=False):
    o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];tri=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear()
    if lower:
        assert len(v)==len(o.data.vertices)
        groups={g.index for g in o.vertex_groups if g.name.startswith(('thigh_','calf_','foot_','ball_'))};selected={p.index for p in o.data.vertices if sum(w.weight for w in p.groups if w.group in groups)>.5};assert selected
        tri=[t for t in tri if any(i in selected for i in t)]
    assert v and tri,(n,'EMPTY')
    coverage[n+(' | legs' if lower else '')]={'vertices':len(v),'triangles':len(tri)}
    return BVHTree.FromPolygons(v,tri,all_triangles=True),min(p.z for p in v)
rows=[];lengths={b.name:(b.tail-b.head).length for b in rig.pose.bones};prev=None;fingererr=0;hold=None;hold_error=0;mount_error=0
times=[0,12,18,24,30,31,32,33,36,48,60,78,102,132,162] if 'probe' in sys.argv else [i/2 for i in range(325)]
for i,t in enumerate(times):
    sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
    for n,m in r['original_finger_pose'].items():fingererr=max(fingererr,max(abs(x-y) for a,b in zip(Matrix(m),rig.pose.bones[n].matrix_basis) for x,y in zip(a,b)))
    for n,m in r.get('mounts',{}).items():
        if n.endswith('Weapon') and t>18 and 'held' not in sys.argv:continue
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
        row.update(shield_contacts={n:len(shield.overlap(s)) for n,s in body.items()},sword_contacts={n:len(sword.overlap(s)) for n,s in body.items()},sword_shield=len(sword.overlap(shield)),shield_min_z=sz,sword_min_z=wz)
    rows.append(row)
    if i%60==0:print('DEATH_CHECK',t,flush=True)
rec={'candidate_sha256':r['candidate_sha256'],'original_bones':len(rig.data.bones),'sample_count':len(rows),'relative_mount_error':mount_error,'finger_basis_error':fingererr,'corpse_hold_matrix_error':hold_error,'actual_surface_coverage':coverage,'rows':rows,'all_passed':False,'limits':['Actual sampled surface intersections, no containment or continuous contact proof.','Cloth surfaces excluded; separate fresh solve and visual review.','Body is approved Bullet trajectory replay, not a new full equipped simulation; native anatomical clinical calibration absent.']}
(OUT/'saved_checks.json').write_text(json.dumps(rec,indent=2))
assert len(rig.data.bones)==65 and fingererr<1e-5 and hold_error<1e-4
assert mount_error<.003,('Equipment detached from fitted mounts',mount_error)
assert max(x['limb_length_error_m'] for x in rows)<1e-4
bad=[x for x in rows if x.get('shield_contacts') and any(x['shield_contacts'].values())]
assert not bad,('SHIELD_BODY_CROSSINGS',len(bad),bad[:3])
assert min(x.get('shield_min_z',1) for x in rows)>-.009,'Shield penetrates floor'
if 'held' not in sys.argv:
    assert not any(x.get('sword_shield') for x in rows),'Sword crosses shield'
    assert not any(any(x.get('sword_contacts',{}).values()) for x in rows),'Sword crosses body/head/legs'
    assert min(x.get('sword_min_z',1) for x in rows)>-.009,'Sword penetrates floor'
rec['all_passed']=True;(OUT/'saved_checks.json').write_text(json.dumps(rec,indent=2));print('DEATH_CHECKS_PASS',r['candidate_sha256'],flush=True)
