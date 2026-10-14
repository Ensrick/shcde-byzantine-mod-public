"""Fresh exact-matrix observer; V8 criteria/refusal remain unchanged."""
from pathlib import Path
import json,hashlib,ast
OWN=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
f8=OWN/'OVERHEAD_V8_FREEZE.json';f=json.loads(f8.read_text())
for p,h in f['sha256'].items():assert sha(p)==h,('Frozen V8 dependency changed',p)
source=OWN/'build_overhead_v8.py';text=source.read_text()
replacements={
"OWN/'OVERHEAD_V8_FREEZE.json'":"OWN/'OVERHEAD_V9_FREEZE.json'",
"    original_mace_binding=(mace.parent.name,mace.parent_type,mace.parent_bone,matrix(mace.matrix_parent_inverse))":
"""    original_mace_binding=(mace.parent.name,mace.parent_type,mace.parent_bone,matrix(mace.matrix_parent_inverse))
    dg0=bpy.context.evaluated_depsgraph_get();dg0.update();er0=rig.evaluated_get(dg0);em0=mace.evaluated_get(dg0)
    native_hand0=matrix(er0.matrix_world@er0.pose.bones['hand_r'].matrix);native_mace0=matrix(em0.matrix_world)
    native_binding0=np.linalg.inv(native_hand0)@native_mace0@np.linalg.inv(original_mace_basis)
    ad=mace.animation_data
    source_mace_stack=dict(parent=mace.parent.name,parent_type=mace.parent_type,parent_bone=mace.parent_bone,
       parent_inverse=matrix(mace.matrix_parent_inverse).tolist(),basis=original_mace_basis.tolist(),native_hand_world=native_hand0.tolist(),native_mace_world=native_mace0.tolist(),
       independently_derived_native_binding=native_binding0.tolist(),rotation_mode=mace.rotation_mode,rotation_quaternion=list(mace.rotation_quaternion),scale=list(mace.scale),
       constraints=[dict(name=c.name,type=c.type,mute=c.mute,influence=c.influence) for c in mace.constraints],
       action=ad.action.name if ad and ad.action else None,nla=[] if not ad else [dict(name=t.name,mute=t.mute) for t in ad.nla_tracks],
       drivers=[] if not ad else [dict(path=d.data_path,index=d.array_index,mute=d.mute,expression=d.driver.expression,type=d.driver.type) for d in ad.drivers])
    (out/'ORIGINAL_NATIVE_MACE_STACK.json').write_text(json.dumps(source_mace_stack,indent=2)+'\\n',encoding='utf-8')""",
"        row=plan['rows'][index];values=np.array(row['controls']);frame=240+index":
"        row=plan['rows'][index];values=np.array(row['controls']);frame=240+index;numeric_refusals=[]",
"        W=matrix(em.matrix_world);require(np.max(abs(W-row['weapon_world']))<4e-6,'Actual mace transform differs from location-only plan')":
"""        W=matrix(em.matrix_world);guide_matrix_error=float(np.max(abs(W-row['weapon_world'])))
        native_hand=matrix(er.matrix_world@er.pose.bones['hand_r'].matrix)
        independently_expected=native_hand@native_binding0@matrix(mace.matrix_basis)
        affine_error=float(np.max(abs(W-independently_expected)))
        early_native=dict(frame=frame,source_phase=row['source_phase'],arm_world=matrix(er.matrix_world).tolist(),body_world=matrix(body.matrix_world).tolist(),mace_world=W.tolist(),
           guide_mace_world=row['weapon_world'],mace_basis=matrix(mace.matrix_basis).tolist(),actual_right_hand_world=native_hand.tolist(),
           independently_expected_native_mace=independently_expected.tolist(),native_parent_affine_matrix_error=affine_error,
           guide_native_mace_max_matrix_error=guide_matrix_error,original_guide_matrix_limit=4e-6,guide_gate_pass=guide_matrix_error<4e-6,
           arms={n:matrix(p.matrix).tolist() for n,p in er.pose.bones.items()},body={n:matrix(body.pose.bones[n].matrix).tolist() for n in meta['bones']})
        actual_matrices.append(early_native)
        if guide_matrix_error>=4e-6:
            numeric_refusals.append(dict(kind='strict_numeric_guide_refusal',metric='mace_world_matrix',measured=guide_matrix_error,limit=4e-6,
                   disposition='FAILED original criterion; observation continues under original hard anatomy guard, NO KEYS OR SAVE'))""",
"            actual_matrices.append(dict(frame=frame,arm_world=matrix(er.matrix_world).tolist(),body_world=matrix(body.matrix_world).tolist(),\n                      mace_world=W.tolist(),arms={n:matrix(p.matrix).tolist() for n,p in er.pose.bones.items()},\n                      body={n:matrix(body.pose.bones[n].matrix).tolist() for n in meta['bones']}))":"",
"        contacts={};bad=[]":"        contacts={};bad=list(numeric_refusals)",
"                 actual_weapon_surface_pairs=contacts,actual_arm_body_pairs=arm_contacts,violations=bad)":
"                 native_parent_affine_matrix_error=affine_error,guide_native_mace_max_matrix_error=guide_matrix_error,original_guide_matrix_limit=4e-6,guide_gate_pass=guide_matrix_error<4e-6,\n                 actual_weapon_surface_pairs=contacts,actual_arm_body_pairs=arm_contacts,violations=bad)",
"    except Exception as error:\n        (out/'FAILURE.json')":
"""    except Exception as error:
        partial_arrays={};partial_map={}
        for index,name in enumerate(capture_names):
            if not actual_points[name]:continue
            prefix='surface_'+str(index).zfill(3);partial_arrays[prefix+'_world']=np.array(actual_points[name]);partial_arrays[prefix+'_triangles']=actual_topology[name]
            partial_map[name]=dict(prefix=prefix,samples=len(actual_points[name]))
        if partial_arrays:np.savez_compressed(out/'PARTIAL_ACTUAL_SURFACES.npz',**partial_arrays)
        (out/'PARTIAL_ACTUAL_MATRICES.json').write_text(json.dumps(dict(source_sha256=SOURCE_SHA,plan_sha256=sha(PLAN),rows=actual_matrices),indent=2)+'\\n',encoding='utf-8')
        (out/'PARTIAL_CAPTURE_MAP.json').write_text(json.dumps(partial_map,indent=2)+'\\n',encoding='utf-8')
        (out/'FAILURE.json')"""
}
for a,b in replacements.items():assert text.count(a)==1,('Ambiguous observer derivation',a);text=text.replace(a,b)
builder=OWN/'observe_overhead_v9.py';freeze=OWN/'OVERHEAD_V9_FREEZE.json'
assert not builder.exists() and not freeze.exists(),'Fresh V9 observer required'
ast.parse(text);builder.write_text(text,encoding='utf-8')
result=dict(f);result.update(status='FROZEN V9 EXACT-NATIVE-MATRIX OBSERVER; UNLAUNCHED, root grant required',
    parent_v8_freeze_sha256=sha(f8),sha256={**f['sha256'],**{p.as_posix():sha(p) for p in [builder,Path(__file__),f8]}},
    changes='Strict4e-6 native-vs-guide matrix criterion unchanged and stays a failure. Records actual violating matrices and independently actual-derived original parent/axial affine equation before comparison. Continues only observation of this failed numeric guide criterion; original hard model/anatomy/grasp/physical criteria unchanged. Any numeric refusal prevents keys/save. Partial actual matrices/surfaces retained on exception. Original actual rotation/scale/parent inverse/constraints/action/NLA/drivers captured read-only.',
    limitations='No native run or181-phase data yet. No matrix mismatch reclassified as pass, tolerance widening, closed-fist/neutral-wrist/anatomy/model change, contact waiver, actor approval, movie or cape.')
freeze.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('FROZEN',freeze,sha(freeze),'builder',sha(builder))
