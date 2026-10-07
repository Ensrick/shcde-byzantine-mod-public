"""Reopen source/candidate: exact idle channels and dense equipped geometry checks."""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
original=json.loads((HERE.parent/'sprint_guard_r92/manifest.json').read_text())
source_path=REPO/m['body_source_scene'];assert sha(source_path)==m['body_source_sha256'];assert sha(m['scene'])==m['sha256']

def curves(action):
    result={}
    for c in ac.channelbag(action).fcurves:
        values=[]
        for attr in ('co','handle_left','handle_right'):
            arr=np.empty(len(c.keyframe_points)*2,dtype=np.float32);c.keyframe_points.foreach_get(attr,arr);values.append(arr.tobytes())
        result[c.data_path,c.array_index]=(c.extrapolation,values,[(p.interpolation,p.easing,p.handle_left_type,p.handle_right_type) for p in c.keyframe_points])
    return result

bpy.ops.wm.open_mainfile(filepath=str(source_path));source_rig=bpy.data.objects[m['body_source_rig']];ac.play(source_rig,bpy.data.actions[m['body_source_action']]);scene=bpy.context.scene
source_curves=curves(source_rig.animation_data.action);body_names=list(source_rig.pose.bones.keys());source_poses={};source_local={}
for i in range(313):
    f=1+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();source_poses[f]={n:source_rig.pose.bones[n].matrix.copy() for n in body_names};source_local[f]={n:source_rig.pose.bones[n].matrix_basis.copy() for n in body_names}
bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
assert rig.animation_data.action.name==m['action'];candidate_curves=curves(rig.animation_data.action)
allowed_path='pose.bones["upperarm_l"].rotation_quaternion'
assert all(candidate_curves.get(k)==v for k,v in source_curves.items() if k[0]!=allowed_path),'Protected source idle channel changed'
assert 'carry_arm_adjustment' in m
delta=Quaternion(m['carry_arm_adjustment']['local_delta_quaternion']);assert 0<m['carry_arm_adjustment']['forward_swing_degrees']<=12
# Independently reconstruct all four changed points/handles from protected source.
for attr_i in range(3):
    arrays=[np.frombuffer(source_curves[(allowed_path,j)][1][attr_i],dtype=np.float32).reshape(-1,2) for j in range(4)]
    got=[np.frombuffer(candidate_curves[(allowed_path,j)][1][attr_i],dtype=np.float32).reshape(-1,2) for j in range(4)]
    for i in range(len(arrays[0])):
        want=delta@Quaternion([a[i,1] for a in arrays])
        assert all(abs(got[j][i,0]-arrays[j][i,0])<1e-5 and abs(got[j][i,1]-want[j])<2e-6 for j in range(4)),('carry quaternion handle mismatch',attr_i,i)
for j in range(4):
    assert candidate_curves[(allowed_path,j)][0]==source_curves[(allowed_path,j)][0]
    assert candidate_curves[(allowed_path,j)][2]==source_curves[(allowed_path,j)][2]
extra=[k for k in candidate_curves if k not in source_curves]
assert len(extra)==10 and all(m['extra_bridge_bone'] in k[0] for k in extra),extra

def geometry(o):
    data={'v':[list(v.co) for v in o.data.vertices],'f':[list(p.vertices) for p in o.data.polygons],'m':[p.material_index for p in o.data.polygons],'slots':[x.name for x in o.data.materials],'uv':[[list(d.uv) for d in layer.data] for layer in o.data.uv_layers],'weights':[[(g.group,round(g.weight,7)) for g in v.groups] for v in o.data.vertices]}
    return hashlib.sha256(json.dumps(data,separators=(',',':')).encode()).hexdigest()
for n,want in original['geometry'].items():assert geometry(bpy.data.objects[n])==want,n

def tree(o,exclude_hands=False):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();vv=[ev.matrix_world@v.co for v in mesh.vertices];ids=set()
    if exclude_hands:
        groups={g.index for g in o.vertex_groups if g.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.7}
    tt=[list(t.vertices) for t in mesh.loop_triangles if not any(v in ids for v in t.vertices)];ev.to_mesh_clear();return BVHTree.FromPolygons(vv,tt,all_triangles=True),len(tt)

targets=['Male_Peasant_Feet','Male_Peasant_Legs','Male_Peasant_Arms','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Vanguard_Belt_Scabbard','Vanguard_Sword_Sheathed']
assert all(n in bpy.data.objects for n in targets);hidden=[n for n in targets if bpy.data.objects[n].hide_render];targets=[n for n in targets if n not in hidden]
assert not bpy.data.objects['Vanguard_Sword_Sheathed'].hide_render and bpy.data.objects['Vanguard_Sword'].hide_render
hits=[];rows=[];coverage={};minfloor=1e9;shieldfloor=1e9;maxmount=maxfinger=maxbody=maxhelper=maxlocal=maxcarry=0.;handdist={k:0. for k in m['mounts'] if k!='shield'}
left_chain={'upperarm_l','lowerarm_l','hand_l'}|{n for n in body_names if n.startswith(('thumb_','index_','middle_','ring_','pinky_')) and n.endswith('_l')}
intentional_shield_targets={'Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Vanguard_Leather_Scale_Arms_R24_L'}
for i in range(313):
    f=1+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();body={};props={}
    for n in body_names:
        if n not in left_chain:maxbody=max(maxbody,max(abs(a-b) for ra,rb in zip(rig.pose.bones[n].matrix,source_poses[f][n]) for a,b in zip(ra,rb)))
        if n!='upperarm_l':maxlocal=max(maxlocal,max(abs(a-b) for ra,rb in zip(rig.pose.bones[n].matrix_basis,source_local[f][n]) for a,b in zip(ra,rb)))
    want=delta.to_matrix().to_4x4()@source_local[f]['upperarm_l'];maxcarry=max(maxcarry,max(abs(a-b) for ra,rb in zip(rig.pose.bones['upperarm_l'].matrix_basis,want) for a,b in zip(ra,rb)))
    maxhelper=max(maxhelper,max(abs(a-b) for ra,rb in zip(rig.pose.bones[m['extra_bridge_bone']].matrix_basis,Matrix.Identity(4)) for a,b in zip(ra,rb)))
    for n in targets:body[n],coverage[n]=tree(bpy.data.objects[n],n=='Male_Peasant_Arms')
    for key,entry in m['mounts'].items():
        o=bpy.data.objects[entry['object']];props[key],coverage[entry['object']]=tree(o);bone=rig.pose.bones[entry['bone']];want=rig.matrix_world@bone.matrix@Matrix(entry['hand_relative']);maxmount=max(maxmount,max(abs(a-b) for ra,rb in zip(o.matrix_world,want) for a,b in zip(ra,rb)));v,_=ac.world_mesh(o)
        if key=='shield':shieldfloor=min(shieldfloor,float(v[:,2].min()))
        else:
            minfloor=min(minfloor,float(v[:,2].min()));side='r' if key=='javelin' else 'l';points=[rig.pose.bones[f'{n}_0{j}_{side}'].head.copy() for n in ('index','middle','ring','pinky') for j in (1,2,3)]+[rig.pose.bones[f'{n}_03_{side}'].tail.copy() for n in ('index','middle','ring','pinky')];palm=rig.matrix_world@(sum(points,Vector())/len(points));co=np.array([list(v.co) for v in o.data.vertices]);xy=co[:,:2].mean(axis=0);origin=o.matrix_world@Vector((float(xy[0]),float(xy[1]),0));axis=o.matrix_world.to_3x3().col[2].normalized();p=palm-origin;handdist[key]=max(handdist[key],(p-axis*p.dot(axis)).length)
    framehits={}
    for key,pt in props.items():
        for n,bt in body.items():
            if key=='shield' and n in intentional_shield_targets:continue
            pairs=pt.overlap(bt)
            if pairs:framehits[key+'/'+n]=len(pairs)
    keys=list(props)
    for j,k in enumerate(keys):
        for other in keys[j+1:]:
            pairs=props[k].overlap(props[other])
            if pairs:framehits[k+'/'+other]=len(pairs)
    for n,q in original['fingers'].items():maxfinger=max(maxfinger,max(abs(a-b) for a,b in zip(rig.pose.bones[n].rotation_quaternion,q)))
    if framehits:hits.append({'frame':f,'hits':framehits})
    rows.append({'frame':f,'hits':framehits})
    if i%78==0:print('## R103 checked',f,'contact frames',len(hits),flush=True)
assert all(n>0 for n in coverage.values())
result={'sha256':m['sha256'],'source_idle_channels_exact':True,'source_mesh_hashes_matched':len(original['geometry']),'samples':313,'source_body_bone_count':len(body_names),'maximum_source_body_matrix_error':maxbody,'helper_local_basis_error':maxhelper,'minimum_haft_floor_m':minfloor,'minimum_shield_floor_m':shieldfloor,'max_bone_mount_matrix_error':maxmount,'original_finger_component_error':maxfinger,'palm_to_shaft_max_distance_m':handdist,'checked_triangle_counts':coverage,'hidden_targets_excluded':hidden,'shield_forearm_attachment_contact_exceptions':sorted(intentional_shield_targets),'contact_hit_frames':hits,'rows':rows,'scope':'Exact original R37 body channels including handles and interpolation; all 65 actual body matrices compared at 313 half frames. Current 79 mesh/UV/weight/material-slot hashes preserved. Original fists within floating-point normalization; helper basis identity. Actual visible equipment/body surface tests at half frames, with hand/finger triangles excluded from bare-arm target and designated shield attachment arm surfaces exempted. No continuous/containment or universal anatomical certification.'}
result.pop('source_idle_channels_exact');result['source_idle_channels_exact_except_four_left_shoulder_quaternion_channels']=True
result.update(maximum_protected_local_basis_error=maxlocal,maximum_shoulder_delta_basis_error=maxcarry,carry_arm_adjustment=m['carry_arm_adjustment'],allowed_source_world_matrix_changes=sorted(left_chain),scope='Exact R37 channels including handles/interpolation except four upperarm_l quaternion channels, independently checked constant 4-degree shoulder forward swing. All other source bone-local bases compared at 313 half frames; non-left-chain world matrices unchanged. Current 79 mesh/UV/weight/material-slot hashes preserved. Original fists unchanged within normalization. Actual equipped surfaces checked at half frames, with grasping hand triangles and designated shield attachment surfaces exempted. No continuous/containment or universal anatomical certification.')
(HERE/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n')
assert maxbody<2e-5 and maxlocal<2e-5 and maxcarry<2e-5 and maxhelper<1e-6 and maxmount<2e-5 and maxfinger<1e-5
assert minfloor>.05 and shieldfloor>.02
assert not hits,hits[:6]
assert sha(source_path)==m['body_source_sha256'] and sha(m['appearance_source_scene'])==m['appearance_source_sha256']
print('## R103 complete equipped relaxed idle independently checked',flush=True)
