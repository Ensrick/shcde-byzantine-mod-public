"""Reopen the complete native action, preserve protected motion, audit equipment."""
from pathlib import Path
import bpy,json,sys,hashlib,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(H.parent/'shield_collision_r71')]
import common as c,gear_kit as gk,controls
from contact_geometry import crossing_pairs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf8'));body_names=json.loads((H.parent/'current_shield_lance_r103/checks.json').read_text(encoding='utf8'))['body_surfaces']
changed_surfaces={'R93_Cataphract_R83_Full_Original_Torso','Cataphract_Varangian_Gloved_Hands_R2','Cataphract_Lance','R93_Cataphract_R83_Full_Original_boots'}
frames=[i/2 for i in range(201)];baseline=[];results=[]
def digest(q):return hashlib.sha256(np.array(q,dtype=np.float64).tobytes()).hexdigest()
def contact(a,b):
    v,t=a;w,u=b
    if len(t)==0 or len(u)==0:raise ValueError('Empty contact selection')
    va=v[np.unique(t)];wb=w[np.unique(u)]
    if np.any(va.max(0)<wb.min(0)) or np.any(wb.max(0)<va.min(0)):return 0
    pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(w.tolist(),u.tolist(),all_triangles=True))
    return crossing_pairs(v,t,w,u,pairs)
def partitions(ob):
    v,t=gk.world_mesh(ob);e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    try:
        assert len(me.vertices)==len(v);names={g.index:g.name for g in ob.vertex_groups}
        arms=np.array([sum(g.weight for g in x.groups if names[g.group] in ['lowerarm_r','CAT_R1_ARM_R_Twist']) for x in me.vertices])
        core=np.array([sum(g.weight for g in x.groups if names[g.group] in ['pelvis','spine_01','spine_02','spine_03']) for x in me.vertices])
        at=t[np.all(arms[t]>.9,axis=1)];ct=t[np.all(core[t]>.9,axis=1)];assert len(at)>20 and len(ct)>100
        return (v,at),(v,ct),{'arm_triangles':len(at),'chest_triangles':len(ct)}
    finally:e.to_mesh_clear()
def snapshot(f):
    s=bpy.context.scene;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup']);controls.validate(rig,setup)
    # Original local control/bone bases stay exact except the declared proximal.
    protected_bases={b.name:digest(b.matrix_basis) for b in rig.pose.bones if b.name!=rec['allowed_control']}
    # Finger frames rotate with the chain but the original fist shape stays fixed.
    horse=bpy.data.objects['AnimalArmature'];horse_sig=digest([horse.matrix_world@b.matrix for b in horse.pose.bones])
    surfaces={n:gk.world_mesh(bpy.data.objects[n]) for n in body_names}; sig={n:hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest() for n,(v,t) in surfaces.items() if n not in changed_surfaces}
    lance=bpy.data.objects['Cataphract_Lance'];shaft=gk.world_mesh(lance);hits={n:contact(shaft,q) for n,q in surfaces.items() if n not in ['Cataphract_Varangian_Gloved_Hands_R2','Cataphract_Lance']};hits={n:q for n,q in hits.items() if q}
    hits['shield']=sum(contact(shaft,gk.world_mesh(bpy.data.objects[n])) for n in ['R100_Shield_00_Part_0','R100_Shield_00_Part_1'])
    fore,core,coverage=partitions(bpy.data.objects['R93_Cataphract_R83_Full_Original_Torso']);arm_contacts=contact(fore,core)
    elbow=[rig.matrix_world@rig.pose.bones[n].head for n in ['upperarm_r','lowerarm_r','hand_r']];flex=math.degrees((elbow[1]-elbow[0]).angle(elbow[2]-elbow[1]));assert 4.999<flex<130.001
    socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1'];hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;error=float(np.max(np.abs(np.array(socket.matrix_world)-np.array(hand))))
    assert error<3e-6;assert c.matrix(lance.matrix_basis)==rec['lance_mount']
    return {'frame':f,'protected_bases':protected_bases,'horse':horse_sig,'surfaces':sig,'left_shield':digest(bpy.data.objects['R100_Shield_Anchor_0'].matrix_world),'contacts':hits,'forearm_chest_pairs':arm_contacts,'selection':coverage,'elbow_flex_deg':flex,'palm_socket_error':error,'tip_z':(lance.matrix_world@Vector((0,0,3.3))).z}
for label,path,sha in [('source',rec['source'],rec['source_sha256']),('candidate',rec['scene'],rec['scene_sha256'])]:
    p=R/path;assert c.sha(p)==sha;bpy.ops.wm.open_mainfile(filepath=str(p));rows=[]
    for f in frames:
        row=snapshot(f);rows.append(row)
        if f%25==0:print('## R106 equipped audit',label,f,flush=True)
    (W/(label+'_native_checks.json')).write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
    if label=='source':baseline=rows
    else:results=rows
faults=[]
for a,b in zip(baseline,results):
    for k in ['protected_bases','horse','surfaces','left_shield']:
        if a[k]!=b[k]:faults.append({'frame':b['frame'],'kind':'protected drift','part':k})
    for n,v in b['contacts'].items():
        if v>a['contacts'].get(n,0):faults.append({'frame':b['frame'],'kind':'added weapon crossings','part':n,'source':a['contacts'].get(n,0),'candidate':v})
    if b['forearm_chest_pairs']>a['forearm_chest_pairs']:faults.append({'frame':b['frame'],'kind':'added forearm chest crossings','source':a['forearm_chest_pairs'],'candidate':b['forearm_chest_pairs']})
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in rec['original_meshes'].items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in rec['original_materials'].items())
out={'source_sha256':rec['source_sha256'],'candidate_sha256':rec['scene_sha256'],'native_phases':201,'faults':faults,'same_grip_mount_original_meshes_uvs_weights_materials':True,'complete_horse_left_arm_shield_cloth_and_other_local_bases_exact':not any(x['kind']=='protected drift' for x in faults),'max_palm_socket_error_m':max(x['palm_socket_error'] for x in results),'peak_tip_rise_m':max(b['tip_z']-a['tip_z'] for a,b in zip(baseline,results)),'source_weapon_contact_phases':sum(any(a['contacts'].values()) for a in baseline),'candidate_weapon_contact_phases':sum(any(a['contacts'].values()) for a in results),'limits':'201 actual native integer/half-frame phases, nonempty equipped/forearm selections. Source-relative triangle crossing counts; inherited intersections disclosed, not a universal contact or clinical anatomical certificate. Full visual review and author verdict separate.'}
(H/'saved_checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
assert not faults,('Preserved failed audit, review before repair',faults[:8])
print('## R106 saved full-action check complete',flush=True)
