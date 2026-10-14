"""Narrow streaming BODY REVIEW derivative of frozen V2; no Blender launch."""
import ast
import hashlib
import json
from pathlib import Path

OWN=Path(__file__).resolve().parent


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


parent=OWN/'build_attack_diagnostic_v2.py'
assert sha(parent)=='c06303678c61136695387b52934e1c13133245f89306ef1882b010de45eb9e2b'
text=parent.read_text()


def replace(old,new):
    global text
    assert text.count(old)==1,('Ambiguous narrow V4 derivative',old)
    text=text.replace(old,new)


text=text.replace('import bpy,json,hashlib,math,sys,time','import bpy,json,hashlib,math,sys,time,os,shutil')
replace("freeze=load(OWN/'ATTACK_DIAGNOSTIC_V2_FREEZE.json')","freeze=load(OWN/'ATTACK_BODY_REVIEW_V4_FREEZE.json')")
replace("eligible_arms={n for n in arm_names if n.startswith(('Lord_R30_Scale_','Lord_R30_Proximal_Shoulder_Underlay_'))}",
        "eligible_arms={n for n in arm_names if n.startswith(('Lord_R30_Scale_','Lord_R30_Proximal_Shoulder_Underlay_','Lord_R26_Rigid_Bracer_','Lord_R32_Elbow_Underlay_'))}")
start=text.index('    def entry_face(')
end=text.index('    required=next(',start)
text=text[:start]+'''    # Exact source/current faces, real materials and actual joint matrices are
    # stored once per pose. Contact records reference them, never repeat5MB of
    # face/plane expansions or invent a linear-skin elbow approximation.
    def validate_source_face_mapping(name,index,triangles,current_metadata):
        _,source_triangles,_=baseline_surfaces[name];source_metadata=baseline_metadata[name]
        if name in polygon_sources:
            polygon=int(current_metadata['polygons'][index]);original=polygon_sources[name]
            require(0<=polygon<len(original['polygons']) and set(triangles[index].tolist())<=set(original['polygons'][polygon]),'Unproved source polygon face mapping '+name)
        else:
            require(np.array_equal(triangles,source_triangles),'Unmapped source face identity changed '+name)
            require(np.array_equal(current_metadata['polygons'],source_metadata['polygons']) and np.array_equal(current_metadata['materials'],source_metadata['materials']),'Unmapped source polygon/material identity changed '+name)
    def attachment_witness(arm,target,pairs,surfaces,capture):
        original_pairs={tuple(q) for q in source_attachment_pairs.get(arm+'/'+target,[])}
        for arm_index,body_index in pairs:
            validate_source_face_mapping(arm,arm_index,surfaces[arm][1],SURFACE_METADATA[arm])
            validate_source_face_mapping(target,body_index,surfaces[target][1],SURFACE_METADATA[target])
        return dict(arm=arm,body=target,current_pairs=[list(q) for q in pairs],
                    original_tuples=[list(q) for q in pairs if tuple(q) in original_pairs],
                    novel_tuples=[list(q) for q in pairs if tuple(q) not in original_pairs],
                    classification='RED UNRESOLVED arm-armor contact; diagnostic BODY REVIEW only',
                    source_actual_capture=source_capture,current_actual_capture=capture,
                    joint_names=['clavicle_'+arm[-1],'upperarm_'+arm[-1],'lowerarm_'+arm[-1]],
                    depth_scope='Exact native world triangles/material IDs and actual source/current bone matrices retained for finite joint-local plane/intersection witnesses; no closed-volume penetration or contact approval.')
''' +text[end:]

marker='\ndef main():\n'
capture_helper='''
def durable_capture(out,stage,index,frame,source_phase,surfaces,body,rig,mace):
    folder=out/'actual_pose_capture';folder.mkdir(exist_ok=True)
    stem=stage+'_'+str(index).zfill(3)
    npz=folder/(stem+'.npz');joint_path=folder/(stem+'.joints.json')
    require(not npz.exists() and not joint_path.exists(),'Never overwrite actual native capture')
    arrays={};objects={}
    for i,name in enumerate(sorted(surfaces)):
        verts,tris,_=surfaces[name];prefix='surface_'+str(i).zfill(3);meta=SURFACE_METADATA[name]
        arrays[prefix+'_world']=verts;arrays[prefix+'_triangles']=tris
        arrays[prefix+'_polygon_ids']=meta['polygons'];arrays[prefix+'_material_ids']=meta['materials']
        objects[name]=dict(prefix=prefix,vertices=len(verts),triangles=len(tris),material_slots=meta['slots'])
    dg=bpy.context.evaluated_depsgraph_get();dg.update()
    joints={}
    for obj in (body,rig):
        evaluated=obj.evaluated_get(dg)
        joints[obj.name]=dict(world=matrix(evaluated.matrix_world).tolist(),bones={p.name:dict(matrix=matrix(p.matrix).tolist(),raw_basis=matrix(obj.pose.bones[p.name].matrix_basis).tolist(),raw_rotation_euler=list(obj.pose.bones[p.name].rotation_euler)) for p in evaluated.pose.bones})
    joints['Lord_Mace']=dict(world=matrix(mace.evaluated_get(dg).matrix_world).tolist(),basis=matrix(mace.matrix_basis).tolist(),parent=mace.parent.name,parent_type=mace.parent_type,parent_bone=mace.parent_bone,inverse=matrix(mace.matrix_parent_inverse).tolist())
    temporary=folder/(stem+'.partial.npz')
    with temporary.open('xb') as stream:
        np.savez_compressed(stream,**arrays);stream.flush();os.fsync(stream.fileno())
    temporary.replace(npz)
    joint_record=dict(status='ACTUAL NATIVE GEOMETRY/JOINTS CAPTURED BEFORE CRITERIA; no safety pass',stage=stage,index=index,frame=frame,source_phase=source_phase,source_sha256=SOURCE_SHA,objects=objects,rigs=joints)
    temporary=folder/(stem+'.joints.partial.json')
    with temporary.open('x',encoding='utf-8') as stream:
        json.dump(joint_record,stream);stream.write('\\n');stream.flush();os.fsync(stream.fileno())
    temporary.replace(joint_path)
    record=dict(stage=stage,index=index,frame=frame,source_phase=source_phase,geometry=str(npz),geometry_sha256=sha(npz),joints=str(joint_path),joints_sha256=sha(joint_path))
    with (out/'CAPTURE_INDEX.jsonl').open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(record)+'\\n');stream.flush();os.fsync(stream.fileno())
    return record

'''
replace(marker,capture_helper+marker)
replace("    source_joint_inverse={side:{n:np.linalg.inv(matrix(rig.matrix_world@rig.pose.bones[n+'_'+side].matrix)) for n in ('clavicle','upperarm','lowerarm')} for side in ('l','r')}",
'''    source_surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty}
    total_source_bytes=sum(v.nbytes+t.nbytes for v,t,bvh in source_surfaces.values())
    estimate=total_source_bytes*(2*N+4)+100*1024**2
    require(shutil.disk_usage(out).free>max(2*1024**3,estimate*2),'Insufficient owned drive reserve for durable full capture')
    (out/'CAPTURE_SIZE_ESTIMATE.json').write_text(json.dumps(dict(source_array_bytes=total_source_bytes,uncompressed_complete_estimate_bytes=estimate,available_bytes=shutil.disk_usage(out).free,poses=2*N+4))+'\\n',encoding='utf-8')
    source_capture=durable_capture(out,'source',0,240,None,source_surfaces,body,rig,mace)
    source_topology={n:triangles.copy() for n,(vertices,triangles,bvh) in source_surfaces.items()}
    del source_surfaces''')
replace("    actual_points={n:[] for n in capture_names};actual_topology={};actual_matrices=[]",
        "    actual_topology={n:source_topology[n].copy() for n in capture_names}")
replace("    polygon_variants={n:[] for n in capture_names if n in polygon_sources};polygon_indices={n:[] for n in polygon_variants};polygon_witnesses=[]",
        "    polygon_variants={n:[] for n in capture_names if n in polygon_sources};polygon_indices={n:[] for n in polygon_variants};polygon_witnesses=[]")
replace("        else:\n            actual_controls=np.array([rig.pose.bones[n].rotation_euler[a] for n,a in params])\n            require(np.max(abs(actual_controls-values[:-1]))<1e-6,'Actual keyed arm channel readback failed')\n            require(np.max(abs(matrix(mace.location)-(original_mace_location+slide['fraction_delta'][index]*delta)))<1e-6,'Actual keyed prop channel readback failed')\n        bpy.context.view_layer.update();g=source_guard(rig,rawarm,reset);check_clavicles(rig,profile)",
'''        bpy.context.view_layer.update()
        surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty}
        capture=durable_capture(out,'prekey' if set_unkeyed_pose else 'keyed',index,frame,row['source_phase'],surfaces,body,rig,mace)
        if not set_unkeyed_pose:
            actual_controls=np.array([rig.pose.bones[n].rotation_euler[a] for n,a in params])
            require(np.max(abs(actual_controls-values[:-1]))<1e-6,'Actual keyed arm channel readback failed')
            require(np.max(abs(matrix(mace.location)-(original_mace_location+slide['fraction_delta'][index]*delta)))<1e-6,'Actual keyed prop channel readback failed')
        g=source_guard(rig,rawarm,reset);check_clavicles(rig,profile)''')
replace("        surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty};wv,wt,weapon=surfaces['Lord_Mace']",
        "        wv,wt,weapon=surfaces['Lord_Mace']")
replace("                actual_points[name].append(verts.copy())\n            actual_matrices.append(dict(frame=frame,arm_world=matrix(er.matrix_world).tolist(),body_world=matrix(body.matrix_world).tolist(),\n                      mace_world=W.tolist(),arms={n:matrix(p.matrix).tolist() for n,p in er.pose.bones.items()},\n                      body={n:matrix(body.pose.bones[n].matrix).tolist() for n in meta['bones']}))", "")
replace('attachment_records.append(attachment_witness(arm,target,pairs,surfaces))','attachment_records.append(attachment_witness(arm,target,pairs,surfaces,capture))')
replace("        rows.append(rec)", "        rows.append(dict(frame=frame,source_phase=row['source_phase'],stage='prekey' if set_unkeyed_pose else 'keyed',actual_capture=capture,violations=bad))")
replace("                 actual_weapon_surface_pairs=contacts,actual_arm_body_pairs=arm_contacts,unclassified_source_attachment_witnesses=attachment_records,violations=bad)",
        "                 actual_capture=capture,actual_weapon_surface_pairs=contacts,actual_arm_body_pairs=arm_contacts,unclassified_source_attachment_witnesses=attachment_records,violations=bad)")
start=text.index('        capture_arrays={};capture_map={}')
end=text.index('        prekey=dict(',start)
text=text[:start]+'''        capture_file=out/'PREKEY_CAPTURE_INDEX.jsonl'
        shutil.copyfile(out/'CAPTURE_INDEX.jsonl',capture_file)
        capture_map=dict(method='One durable actual geometry/joint artifact per source/pre-key/keyed pose, actual current triangles/polygon IDs/materials, indexed chronologically',source_capture=source_capture)
''' +text[end:]
replace("                    actual_matrices_sha256=sha(out/'ACTUAL_PREKEY_MATRICES.json'),", "                    actual_capture_index_sha256=sha(capture_file),")
replace("                    unclassified_source_attachment_count=len(violations),actual_terminal_holds=holds,",
        "                    unclassified_source_attachment_count=len(violations),actual_terminal_holds=holds,\n                    actual_capture_index=str(out/'CAPTURE_INDEX.jsonl'),actual_capture_index_sha256=sha(out/'CAPTURE_INDEX.jsonl'),actual_capture_count=2*N+4,")
text=text.replace("'Lord_R39_UNACCEPTED_V2_'+LABEL", "'Lord_R39_UNACCEPTED_BODY_REVIEW_V4_'+LABEL")
text=text.replace('All decorative scale/shoulder-underlay versus torso/waist/collar contacts,','All scale/shoulder/bracer/elbow-underlay versus torso/waist/collar armor contacts,')
text=text.replace('Complete V2 UNACCEPTED preview-only sweep/diagonal diagnostic.','Complete V4 UNACCEPTED BODY REVIEW sweep/diagonal diagnostic.')
text=text.replace("red_unclassified_decorative_armor_contact", "red_unclassified_arm_armor_contact")
text=text.replace('All explicitly scoped original or novel decorative armor contacts','All explicitly scoped original or novel arm-armor contacts')
text=text.replace('original/novel decorative arm-armor contacts','original/novel arm-armor contacts')
text=text.replace('original and novel decorative contact/visual review','all original and novel arm-armor contact/visual review')
text=text.replace('exact native face/material/joint-local/face-plane witnesses retained','exact per-pose native geometry/material/face IDs/joint matrices retained for finite joint-local witnesses')
replace("        for i in range(N):actual_phase(i,set_unkeyed_pose=False)",
'''        for i in range(N):
            actual_phase(i,set_unkeyed_pose=False)
            if i%30==0:print('ATTACK_NATIVE_KEYED',i,'red',len(violations),'seconds',round(time.monotonic()-started,2),flush=True)''')
replace("            scene.frame_set(held_frame);bpy.context.view_layer.update();source_guard(rig,rawarm,reset);check_clavicles(rig,profile)",
'''            scene.frame_set(held_frame);bpy.context.view_layer.update()
            held_surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty}
            held_capture=durable_capture(out,'hold',held_frame,held_frame,float(source_samples['phases'][-1]),held_surfaces,body,rig,mace)
            source_guard(rig,rawarm,reset);check_clavicles(rig,profile)''')
replace("                actual,topology=gk.world_mesh(bpy.data.objects[name]);require(np.array_equal(topology,tris),'Terminal actual topology changed '+name)",
        "                actual,topology,_=held_surfaces[name];require(np.array_equal(topology,tris),'Terminal actual topology changed '+name)")
replace("            holds.append(dict(frame=held_frame,maximum_actual_visible_mesh_component_m=max(held_errors.values())))",
        "            holds.append(dict(frame=held_frame,maximum_actual_visible_mesh_component_m=max(held_errors.values()),actual_capture=held_capture))")
ast.parse(text)
destination=OWN/'build_attack_body_review_v4.py'
assert not destination.exists()
destination.write_text(text,encoding='utf-8')
receipt=OWN/'ATTACK_BODY_REVIEW_V4_DERIVATION.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(status='PREPARED narrow V4 actual BODY REVIEW capture, no native launch',parent_sha256=sha(parent),writer_sha256=sha(destination),recipe_sha256=sha(__file__),hard_thresholds_unchanged=True,source_motion_and_models_unchanged=True,changes='Expanded root-authorized diagnostic-only armor RED scope; durable actual geometry/joints before every pose criterion; streamed references instead of giant repeated/in-memory face witnesses; all177/181 pre-key+keyed hard gates/holds preserved.',limits='Independent review/freeze/native execution/pixels still pending; no contact acceptance/cloth/export/deployment.'),indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(writer=str(destination),sha256=sha(destination),native_launched=False)),flush=True)
