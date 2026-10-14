"""Full precision-RED observer; frozen V8/V9 refusals stay historical failures."""
from pathlib import Path
import json,hashlib,ast
OWN=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
f9=OWN/'OVERHEAD_V9_FREEZE.json';f=json.loads(f9.read_text())
for p,h in f['sha256'].items():assert sha(p)==h,('Frozen V9 changed',p)
source=OWN/'observe_overhead_v9.py';text=source.read_text()
changes={
"OWN/'OVERHEAD_V9_FREEZE.json'":"OWN/'OVERHEAD_V10_FREEZE.json'",
"    before=signature();initial_actions=set(bpy.data.actions);initial_objects=set(bpy.data.objects)":
"""    # Actual source-basis negative case: raw changed finger must refuse even
    # when native constraints would clamp the evaluated result. Restore before
    # any new action, calibration reference or source signature is captured.
    negative_bone=rig.pose.bones['middle_01_l'];negative_original=tuple(negative_bone.rotation_euler)
    negative_refused=False;negative_reason=None
    try:
        negative_bone.rotation_euler.x+=math.radians(1.)
        bpy.context.view_layer.update()
        try:source_guard(rig,rawarm,reset)
        except Exception as error:negative_refused=True;negative_reason=str(error)
    finally:
        negative_bone.rotation_euler=negative_original;bpy.context.view_layer.update()
    require(negative_refused and 'Protected source fist changed' in negative_reason,'Changed actual source finger was not rejected')
    source_guard(rig,rawarm,reset);check_clavicles(rig,profile)
    (out/'NATIVE_CHANGED_FINGER_NEGATIVE.json').write_text(json.dumps(dict(status='PASS actual raw changed-finger refusal and exact raw restoration',bone=negative_bone.name,delta_deg=1.,reason=negative_reason,restored_euler=list(negative_bone.rotation_euler),limitations='One native raw-basis guard case only; no new numerical precision envelope or animation acceptance.'),indent=2)+'\\n',encoding='utf-8')
    original_basis_receipt={p.name:dict(matrix_basis=matrix(p.matrix_basis).tolist(),matrix=matrix(p.matrix).tolist(),mode=p.rotation_mode,rotation_euler=list(p.rotation_euler),rotation_quaternion=list(p.rotation_quaternion),location=list(p.location),scale=list(p.scale),
            rest=matrix(p.bone.matrix_local).tolist(),parent=p.bone.parent.name if p.bone.parent else None,inherit_scale=p.bone.inherit_scale,use_inherit_rotation=p.bone.use_inherit_rotation,use_deform=p.bone.use_deform) for p in rig.pose.bones}
    (out/'ORIGINAL_ARM_BASES_REST_CONSTRAINTS.json').write_text(json.dumps(dict(source_sha256=SOURCE_SHA,bones=original_basis_receipt,constraints=seals(rig)),indent=2)+'\\n',encoding='utf-8')
    before=signature();initial_actions=set(bpy.data.actions);initial_objects=set(bpy.data.objects)
    (out/'ORIGINAL_STATIC_SIGNATURE.json').write_text(json.dumps(before,indent=2)+'\\n',encoding='utf-8')""",
"           arms={n:matrix(p.matrix).tolist() for n,p in er.pose.bones.items()},body={n:matrix(body.pose.bones[n].matrix).tolist() for n in meta['bones']})":
"           arms={n:matrix(p.matrix).tolist() for n,p in er.pose.bones.items()},raw_arm_bases={n:matrix(p.matrix_basis).tolist() for n,p in rig.pose.bones.items()},raw_finger_angles={n:list(rig.pose.bones[n].rotation_euler) for n in reset['bind']['fingers']},body={n:matrix(body.pose.bones[n].matrix).tolist() for n in meta['bones']})",
"        require(finger_error<4e-6,'Actual evaluated original fist changed')":
"""        # Exact immutable raw basis/constraints remain the hard anatomy gate.
        # The old evaluated matrix criterion stays RED and forbids saving; its
        # physical hand-local vertex effect is measured over the full action.
        raw_finger_basis_error=max(float(np.max(abs(matrix(rig.pose.bones[n].matrix_basis)-original_basis[n]))) for n in reset['bind']['fingers'])
        require(raw_finger_basis_error<1e-7,'Actual protected source finger basis changed')
        early_native.update(finger_relative_matrix_error=finger_error,original_finger_matrix_limit=4e-6,finger_matrix_gate_pass=finger_error<4e-6,raw_finger_basis_error=raw_finger_basis_error)
        if finger_error>=4e-6:
            numeric_refusals.append(dict(kind='strict_numeric_finger_refusal',metric='evaluated_finger_relative_matrix',measured=finger_error,limit=4e-6,
                disposition='FAILED original criterion; full geometry observation under exact unchanged raw-basis/anatomy guards, NO KEYS OR SAVE'))""",
"        rows.append(rec)\n        violations.extend(dict(frame=frame,**v) for v in bad)":
"""        rows.append(rec)
        violations.extend(dict(frame=frame,**v) for v in bad)
        critical=[v for v in bad if v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface')]
        require(not critical,'Actual critical weapon/body/helmet/nonpalm-hand contact; observation stopped')"""
}
for a,b in changes.items():assert text.count(a)==1,('Ambiguous V10 derivation',a);text=text.replace(a,b)
builder=OWN/'observe_overhead_v10.py';freeze=OWN/'OVERHEAD_V10_FREEZE.json'
assert not builder.exists() and not freeze.exists(),'Fresh V10 observer required'
ast.parse(text);builder.write_text(text,encoding='utf-8')
result=dict(f);result.update(status='FROZEN V10 FULL PRECISION-RED OBSERVER; UNLAUNCHED, root exclusive grant required',parent_v9_freeze_sha256=sha(f9),
    sha256={**f['sha256'],**{p.as_posix():sha(p) for p in [builder,Path(__file__),f9]}},
    changes='No numerical threshold increased: both original4e-6 guide and evaluated-finger criteria stay failed/no keys/save, with complete native physical observation allowed under unchanged exact raw-fist-basis/source-geometry/rest/constraints/bounds/neutral-wrist/finite/grasp guards. Actual changed-finger raw-basis negative case refuses and restores before reference snapshots. All bone raw bases/rest/inherited-scale/constraints recorded. Critical weapon/body/helmet/nonpalm contacts stop immediately with partial evidence retained.',
    limitations='Not a precision envelope, rigidity certification, complete181 data, actor approval, movie or cape. Actual geometric displacement/full source-equivalent native baseline and changed-finger refusal remain required evidence before any future math-precision calibration.')
freeze.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('FROZEN',freeze,sha(freeze),'builder',sha(builder))
