"""Reopen the saved equipped cheer and measure actual geometry at half frames.

These checks cover preserved grips/native lengths, visible blade contacts,
rendered cloth contacts and motion continuity. They are local regression checks,
not a certification of human ROM or continuous collision.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'art/tools'))
import anim_cookbook as ac
OUT=Path(bpy.data.filepath).parent
rep=json.loads((OUT/'receipt.json').read_text(encoding='utf-8'))
body=json.loads((OUT/'body_receipt.json').read_text(encoding='utf-8'))
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==rep['candidate_sha256']
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
ac.play(rig,bpy.data.actions[rep['action']])
names={r['object'] for r in rep['native_cloths']}
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=o.name in names
    # Contact evidence must use visible equipped meshes with their actual modifiers.
    if o.type=='MESH' and not o.hide_render:o.hide_viewport=False;o.hide_set(False)
def geometry(o, materials=None):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    co=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
    tri=np.array([tuple(t.vertices) for t in me.loop_triangles if materials is None or t.material_index in materials],dtype=int)
    ev.to_mesh_clear();assert len(tri)>0,o.name
    return co,tri
def tree(g):
    co,t=g;return BVHTree.FromPolygons(co.tolist(),t.tolist(),all_triangles=True)
def angle(a,b):
    return math.degrees(2*math.acos(min(1,abs(a.normalized().dot(b.normalized())))))
cape=bpy.data.objects[rep['native_cloths'][0]['object']]
banners=[bpy.data.objects[r['object']] for r in rep['native_cloths'][1:]]
sword=bpy.data.objects['IB_Spathion'];socket=bpy.data.objects['IB_R64_Standard_Palm_Socket'];standard=bpy.data.objects['IB_Icon_Standard']
blade_ids=[i for i,m in enumerate(sword.data.materials) if m and 'Steel_Blade' in m.name]
assert blade_ids,'No blade material selection'
body_names=['Male_Peasant_Body','IB_Varangian_Lamellar_Torso','Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R',
            'Male_Peasant_Legs','Male_Peasant_Feet','IB_Scabbard','IB_Scabbard_Belt_Hanger','IB_Helmet10_shell','IB_Helmet10_plume']
for n in body_names:assert n in bpy.data.objects,n
rest_err=max(float(np.max(np.abs(np.array(rig.data.bones[n].matrix_local)-m))) for n,m in body['protected_rest'].items())
mesh_preserved={n:hashlib.sha256(np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],dtype='<f4').tobytes()).hexdigest()==digest for n,digest in body['protected_geometry'].items()}
assert rest_err<1e-7 and all(mesh_preserved.values()),'Protected source geometry/rest changed'
first,last=rep['frames']['review_cycle']
motion_last=body['frames']['action'][1]
# Include cloth settling after the action even if the first preview excluded it.
last=max(last,motion_last+45)
rows=[];previous={};max_step={'degrees':0};finger_err=0;grip_err=0;length_err=0;max_root_delta=0
height=[];reference_lengths=None;reference_feet=None;pole_floor=[]
for h in range(first*2,last*2+1):
    f=h/2;sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    for n,pb in rig.pose.bones.items():
        q=pb.matrix.to_quaternion()
        if n in previous:
            deg=angle(q,previous[n])
            if deg>max_step['degrees']:max_step={'degrees':deg,'bone':n,'frame':f}
        previous[n]=q.copy()
    finger_err=max(finger_err,max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-m))) for n,m in body['protected_fingers'].items()))
    for n,m in body['protected_props'].items():grip_err=max(grip_err,float(np.max(np.abs(np.array(bpy.data.objects[n].matrix_basis)-m))))
    grip_err=max(grip_err,float(np.max(np.abs(np.array(standard.matrix_world)-np.array(socket.matrix_world)))))
    lengths={(s,n):(rig.pose.bones[n+'_'+s].tail-rig.pose.bones[n+'_'+s].head).length for s in ('l','r') for n in ('upperarm','lowerarm','thigh','calf')}
    feet={s:(rig.matrix_world@rig.pose.bones['foot_'+s].matrix).copy() for s in ('l','r')}
    if reference_lengths is None:reference_lengths=lengths;reference_feet=feet
    length_err=max(length_err,max(abs(v-reference_lengths[n]) for n,v in lengths.items()))
    max_root_delta=max(max_root_delta,max(float(np.max(np.abs(np.array(m)-np.array(reference_feet[s])))) for s,m in feet.items()))
    height.append((f,(rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation.z))
    pole_floor.append((f,min((standard.matrix_world@v.co).z for v in standard.data.vertices)))
    # Dense half-frame transforms above; expensive actual contact meshes every two
    # frames, including endpoints and additional exact source pump neighborhoods.
    if h%4 and f not in (first,motion_last,last):continue
    blade=tree(geometry(sword,blade_ids));ct=tree(geometry(cape))
    parts={n:tree(geometry(bpy.data.objects[n])) for n in body_names}
    parts['IB_Icon_Standard']=tree(geometry(standard))
    banner_trees={o.name:tree(geometry(o)) for o in banners}
    row={'frame':f,'blade':{n:len(blade.overlap(t)) for n,t in parts.items()},'blade_cape':len(blade.overlap(ct)),
         'cape_body':{n:len(ct.overlap(t)) for n,t in parts.items()},
         'blade_banner':{n:len(blade.overlap(t)) for n,t in banner_trees.items()},
         'banner_helmet':{n:len(t.overlap(parts['IB_Helmet10_shell']))+len(t.overlap(parts['IB_Helmet10_plume'])) for n,t in banner_trees.items()}}
    rows.append(row)
    print('## victory contact',f,{n:v for n,v in row['blade'].items() if v},'cape',sum(row['cape_body'].values()),flush=True)
assert finger_err<1e-5 and grip_err<1e-5 and length_err<1e-5 and max_root_delta<1e-5
summary={'contact_frames':len(rows),'half_frame_motion_samples':len(height),'finger_basis_max_error':finger_err,
         'palm_weapon_mount_matrix_max_error':grip_err,'limb_length_max_error_m':length_err,'foot_plant_matrix_max_error':max_root_delta,
         'bind_rest_max_error':rest_err,'preserved_geometry_count':len(mesh_preserved),'worst_half_frame_rotation':max_step,
         'standard_lowest_vs_start_m':min(z for f,z in pole_floor)-pole_floor[0][1],
         'blade_contacts_max':{n:max(r['blade'][n] for r in rows) for n in rows[0]['blade']},
         'blade_banner_max':{n:max(r['blade_banner'][n] for r in rows) for n in rows[0]['blade_banner']},
         'blade_cape_max':max(r['blade_cape'] for r in rows),'cape_body_max':{n:max(r['cape_body'][n] for r in rows) for n in rows[0]['cape_body']},
         'banner_helmet_max':{n:max(r['banner_helmet'][n] for r in rows) for n in rows[0]['banner_helmet']}}
result={'candidate_sha256':rep['candidate_sha256'],'summary':summary,'rows':rows,'wrist_height':height,'standard_floor':pole_floor,
        'limitations':['Sampled triangle-surface crossings, not penetration-depth/containment or continuous collision.',
                       'No clinical joint-limit claim. Complete multi-angle visual review and author verdict remain required.',
                       'No game, native Cheer callback, sprites or team-mask export tested.']}
(OUT/'audit.json').write_text(json.dumps(result,indent=1),encoding='utf-8')
print('## victory audit',json.dumps(summary),flush=True)
assert summary['standard_lowest_vs_start_m']>-.002,'Standard dips through its approved ground baseline'
assert not any(summary['blade_banner_max'].values()),'Blade cuts banner fabric'
