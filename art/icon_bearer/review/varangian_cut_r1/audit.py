"""Saved-scene equipped checks; actual blade surfaces, native grips and donor fidelity.

Sampled surface crossings do not prove continuous clearance or clinical ROM.
Finger data and native rest/bone lengths are protected rather than reauthored.
"""
import bpy, hashlib, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'art/tools'))
import anim_cookbook as ac
OUT=Path(bpy.data.filepath).parent
body=json.loads((OUT/'body_receipt.json').read_text())
full=Path(bpy.data.filepath).name.endswith('_LOCAL.blend')
rep=json.loads((OUT/'receipt.json').read_text()) if full else body
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==rep['candidate_sha256' if full else 'body_sha256']
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ac.play(rig,bpy.data.actions[body['action']])
names={r['object'] for r in rep['native_cloths']} if full else set()
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_render=m.show_viewport=o.name in names
    if o.type=='MESH' and not o.hide_render:o.hide_viewport=False;o.hide_set(False)
def geom(o,materials=None):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    co=[e.matrix_world @ v.co for v in m.vertices]
    t=[tuple(t.vertices) for t in m.loop_triangles if materials is None or t.material_index in materials]
    e.to_mesh_clear();assert co and t,('Empty actual equipped selector',o.name)
    return BVHTree.FromPolygons(co,t,all_triangles=True),co
sword=bpy.data.objects['IB_Spathion'];std=bpy.data.objects['IB_Icon_Standard']
blade_ids=[i for i,m in enumerate(sword.data.materials) if m and 'Steel_Blade' in m.name]
assert blade_ids,'No actual steel blade material'
parts=['Male_Peasant_Body','IB_Varangian_Lamellar_Torso','Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R',
       'Male_Peasant_Legs','Male_Peasant_Feet','IB_Scabbard','IB_Scabbard_Belt_Hanger','IB_Helmet10_shell','IB_Helmet10_plume','IB_Icon_Standard']
protected={n:hashlib.sha256(np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],dtype='<f4').tobytes()).hexdigest()==h for n,h in body['protected_geometry'].items()}
rest_err=max(float(np.max(np.abs(np.array(rig.data.bones[n].matrix_local)-m))) for n,m in body['protected_rest'].items())
assert all(protected.values()) and rest_err<1e-7
A0,A1=body['frames']['action'];END=A1+30 if full else A1
rows=[];previous={};max_step={'degrees':0};finger_err=grip_err=length_err=0.;lengths0={};mounts={};native_poses={}
for i in range((END-A0)*4+1):
    f=A0+i/4;sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    native_poses[str(f)]={n:np.array(pb.matrix_basis).tolist() for n,pb in rig.pose.bones.items()}
    for n,pb in rig.pose.bones.items():
        q=pb.matrix.to_quaternion().normalized()
        if n in previous:
            deg=math.degrees(2*math.acos(min(1,abs(q.dot(previous[n])))))
            if deg>max_step['degrees']:max_step={'degrees':deg,'bone':n,'frame':f}
        previous[n]=q.copy()
    finger_err=max(finger_err,max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-m))) for n,m in body['protected_fingers'].items()))
    for n,m in body['protected_props'].items():grip_err=max(grip_err,float(np.max(np.abs(np.array(bpy.data.objects[n].matrix_basis)-m))))
    for n,b in (('IB_Spathion','hand_r'),('IB_R64_Standard_Palm_Socket','hand_l')):
        m=(rig.matrix_world @ rig.pose.bones[b].matrix).inverted() @ bpy.data.objects[n].matrix_world
        if n not in mounts:mounts[n]=np.array(m)
        grip_err=max(grip_err,float(np.max(np.abs(np.array(m)-mounts[n]))))
    grip_err=max(grip_err,float(np.max(np.abs(np.array(std.matrix_world)-np.array(bpy.data.objects['IB_R64_Standard_Palm_Socket'].matrix_world)))))
    lengths={(s,n):(rig.pose.bones[n+'_'+s].tail-rig.pose.bones[n+'_'+s].head).length for s in ('r','l') for n in ('upperarm','lowerarm','thigh','calf')}
    if not lengths0:lengths0=lengths
    length_err=max(length_err,max(abs(v-lengths0[k]) for k,v in lengths.items()))
    if i%4:continue
    blade,co=geom(sword,blade_ids);surfaces={n:geom(bpy.data.objects[n])[0] for n in parts}
    row={'frame':f,'blade':{n:len(blade.overlap(t)) for n,t in surfaces.items()},
         'standard_min_z_m':min((std.matrix_world @ v.co).z for v in std.data.vertices)}
    if full:
        cloth={n:geom(bpy.data.objects[n])[0] for n in names}
        row['blade_cloth']={n:len(blade.overlap(t)) for n,t in cloth.items()}
        row['cloth_head']={n:len(t.overlap(surfaces['IB_Helmet10_shell'])) for n,t in cloth.items()}
        cape_name=rep['native_cloths'][0]['object']
        row['cape_body']={n:len(cloth[cape_name].overlap(t)) for n,t in surfaces.items()}
    rows.append(row)
    if i%16==0:print('## cut contact',f,{n:v for n,v in row['blade'].items() if v},flush=True)
end_join=max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-m))) for n,m in native_poses[str(float(A0))].items())
summary={'actual_contact_frames':len(rows),'quarter_frame_motion_samples':len(native_poses),'finger_basis_max_error':finger_err,
         'palm_mount_max_error':grip_err,'limb_length_max_error_m':length_err,'bind_rest_max_error':rest_err,'protected_geometry_count':len(protected),
         'max_quarter_frame_rotation':max_step,'entry_recovery_basis_error':end_join,
         'blade_contacts_max':{n:max(r['blade'][n] for r in rows) for n in parts},
         'standard_min_z_m':min(r['standard_min_z_m'] for r in rows)}
if full:
    summary['blade_cloth_max']={n:max(r['blade_cloth'][n] for r in rows) for n in names}
    summary['cloth_helmet_max']={n:max(r['cloth_head'][n] for r in rows) for n in names}
    summary['cape_body_max']={n:max(r['cape_body'][n] for r in rows) for n in parts}
result={'scene_sha256':sha(bpy.data.filepath),'body_sha256':body['body_sha256'],'summary':summary,'rows':rows,
        'limits':['Integer equipped surface samples, quarter-frame native bases; not continuous collision, containment or clinical human limits.','No sprite/runtime/live test; author verdict pending.']}
name='audit.json' if full else 'body_audit.json'
(OUT/name).write_text(json.dumps(result,indent=1));(HERE/name).write_text(json.dumps(result,indent=1))
(OUT/('saved_motion_full.json' if full else 'saved_motion_body.json')).write_text(json.dumps(native_poses,separators=(',',':')))
print('## cut audit',json.dumps(summary),flush=True)
assert finger_err<1e-5 and grip_err<1e-5 and length_err<1e-5 and end_join<1e-5
assert max_step['degrees']<45,'Discontinuous native pose; inspect whole chain before another correction'
assert not any(summary['blade_contacts_max'].values()),'Actual blade crosses equipped body/standard'
assert summary['standard_min_z_m']>-.04,'Standard penetrates ground'
if full:assert not any(summary['blade_cloth_max'].values()),'Blade crosses native cloth'
