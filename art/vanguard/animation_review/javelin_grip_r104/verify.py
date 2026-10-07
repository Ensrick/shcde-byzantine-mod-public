"""Reopen source and candidate; preserve approved carry as one assembly."""
import bpy,json,sys,hashlib,math,numpy as np,gc
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(m['scene'])==m['sha256']
def curves(action):
    result={}
    for c in ac.channelbag(action).fcurves:
        vals=[]
        for attr in ('co','handle_left','handle_right'):
            arr=np.empty(len(c.keyframe_points)*2,dtype=np.float32);c.keyframe_points.foreach_get(attr,arr);vals.append(arr.tobytes())
        result[c.data_path,c.array_index]=(c.extrapolation,vals,[(p.interpolation,p.easing,p.handle_left_type,p.handle_right_type) for p in c.keyframe_points])
    return result
source=REPO/m['body_source_scene'];assert sha(source)==m['body_source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects[m['body_source_rig']];ac.play(rig,bpy.data.actions[m['body_source_action']]);source_curves=curves(rig.animation_data.action);poses={};names=list(rig.pose.bones)
for i in range(313):
    f=1+i*.5;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();poses[f]={b.name:b.matrix_basis.copy() for b in names}
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=m['approved_grip_source_scene']);ref=json.loads((AR/'shield_wrist_r85/manifest.json').read_text());assert sha(ref['scene'])==m['approved_grip_source_sha256'];rig=bpy.data.objects[ref['rig']];ac.play(rig,bpy.data.actions[ref['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
arm={n:rig.pose.bones[n].rotation_quaternion.copy() for n in ('upperarm_l','lowerarm_l','hand_l')};mounts={n:(rig.matrix_world@rig.pose.bones[v['bone']].matrix).inverted()@bpy.data.objects[n].matrix_world for n,v in m['mounts'].items() if n!='Vanguard_Javelin_Throw'}
grip_axes={n:v.to_3x3().col[2].normalized().copy() for n,v in mounts.items() if n!='Vanguard_Kite_Shield'}
for n in grip_axes:mounts[n].translation+=grip_axes[n]*m['mounts'][n].get('along_haft_floor_raise_m',0.)
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;ac.play(rig,bpy.data.actions[m['action']]);candidate_curves=curves(rig.animation_data.action);allowed=set(m['allowed_changed_quaternion_paths']);assert all(candidate_curves.get(k)==v for k,v in source_curves.items() if k[0] not in allowed)
original=json.loads((AR/'sprint_guard_r92/manifest.json').read_text())
def geometry(o):
    d={'v':[list(v.co) for v in o.data.vertices],'f':[list(p.vertices) for p in o.data.polygons],'m':[p.material_index for p in o.data.polygons],'slots':[x.name for x in o.data.materials],'uv':[[list(d.uv) for d in layer.data] for layer in o.data.uv_layers],'weights':[[(g.group,round(g.weight,7)) for g in v.groups] for v in o.data.vertices]}
    return hashlib.sha256(json.dumps(d,separators=(',',':')).encode()).hexdigest()
assert all(geometry(bpy.data.objects[n])==sig for n,sig in original['geometry'].items())
def tree(o,exclude_hands=False):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();vv=[ev.matrix_world@v.co for v in mesh.vertices];ids=set()
    if exclude_hands:
        groups={g.index for g in o.vertex_groups if g.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.7}
    tt=[list(t.vertices) for t in mesh.loop_triangles if not any(v in ids for v in t.vertices)];ev.to_mesh_clear();assert tt;return BVHTree.FromPolygons(vv,tt,all_triangles=True)
targets=['Male_Peasant_Feet','Male_Peasant_Legs','Male_Peasant_Arms','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Vanguard_Belt_Scabbard','Vanguard_Sword_Sheathed'];targets=[n for n in targets if not bpy.data.objects[n].hide_render]
exceptions={'Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Vanguard_Leather_Scale_Arms_R24_L'};rows=[];maxlocal=maxarm=maxmount=maxfingers=maxwrist=maxaxis=0.;minfloor=1e9
for i in range(313):
    f=1+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    for n,want in poses[f].items():
        if n not in arm:maxlocal=max(maxlocal,max(abs(a-b) for ra,rb in zip(rig.pose.bones[n].matrix_basis,want) for a,b in zip(ra,rb)))
    for n,q in arm.items():maxarm=max(maxarm,max(abs(a-b) for a,b in zip(rig.pose.bones[n].rotation_quaternion,q)))
    for n,q in original['fingers'].items():maxfingers=max(maxfingers,max(abs(a-b) for a,b in zip(rig.pose.bones[n].rotation_quaternion,q)))
    ps=rig.pose.bones;maxwrist=max(maxwrist,math.degrees((ps['middle_01_l'].head-ps['hand_l'].head).angle(ps['hand_l'].head-ps['lowerarm_l'].head)))
    body={n:tree(bpy.data.objects[n],n=='Male_Peasant_Arms') for n in targets};props={};hits={}
    for n,e in m['mounts'].items():
        o=bpy.data.objects[n];assert o.parent_bone==e['bone'];want=rig.matrix_world@ps[e['bone']].matrix@Matrix(e['relative']);maxmount=max(maxmount,max(abs(a-b) for ra,rb in zip(o.matrix_world,want) for a,b in zip(ra,rb)));props[n]=tree(o)
        if n in mounts:
            actual=(rig.matrix_world@ps[e['bone']].matrix).inverted()@o.matrix_world;maxmount=max(maxmount,max(abs(a-b) for ra,rb in zip(actual,mounts[n]) for a,b in zip(ra,rb)))
            if n in grip_axes:maxaxis=max(maxaxis,math.degrees(actual.to_3x3().col[2].normalized().angle(grip_axes[n])))
        minfloor=min(minfloor,min((o.matrix_world@v.co).z for v in o.data.vertices))
    for n,pt in props.items():
        for b,bt in body.items():
            if n=='Vanguard_Kite_Shield' and b in exceptions:continue
            overlap=pt.overlap(bt)
            if overlap:hits[n+'/'+b]=len(overlap)
    ns=list(props)
    for j,n in enumerate(ns):
        for other in ns[j+1:]:
            overlap=props[n].overlap(props[other])
            if overlap:hits[n+'/'+other]=len(overlap)
    rows.append({'frame':f,'hits':hits})
    if i%78==0:print('## R104 checked',f,'hit frames',sum(bool(r['hits']) for r in rows),flush=True)
result={'sha256':m['sha256'],'samples':313,'unchanged_mesh_hashes':len(original['geometry']),'maximum_protected_local_basis_error':maxlocal,'maximum_approved_arm_quaternion_error':maxarm,'maximum_original_finger_error':maxfingers,'maximum_approved_mount_error':maxmount,'maximum_wrist_knuckle_forearm_angle_deg':maxwrist,'maximum_source_spare_axis_angle_error_deg':maxaxis,'minimum_equipment_floor_m':minfloor,'rows':rows,'scope':'Exact R37 channels except declared three arm quaternion paths; protected local bases; original fingers; original R85 arm local orientations AND source attachment frames. Shield must remain forearm-mounted. Original mesh/UV/weights/slots retained. Sampled actual equipment surfaces, with intentional hand and shield-arm attachment exceptions; not continuous collision, containment or proof of perfect palm grasp. Native guarded rig migration remains separate.'}
(HERE/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n')
assert maxlocal<2e-5 and maxarm<1e-5 and maxfingers<1e-5 and maxmount<2e-5 and maxwrist<.2 and maxaxis<.1
assert minfloor>.02 and not any(r['hits'] for r in rows),[r for r in rows if r['hits']][:3]
print('## R104 approved assembly and complete equipped idle checked',flush=True)
