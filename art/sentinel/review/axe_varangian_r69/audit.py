"""Reopen R69 and compare native controls, original fists and equipped surfaces."""
import bpy, importlib.util, json, math
from pathlib import Path
from mathutils import Matrix, Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
MEDIA=Path('D:/CodexArtReviews/sentinel_axe_varangian_r69')
spec=importlib.util.spec_from_file_location('r69_audit_fit',UNIT/'review/axe_chop_r51/r51.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
base=UNIT/'game_ready_r66/render.py';m=type(old)('r69_audit_renderer');m.__file__=str(base)
exec(compile(base.read_text(encoding='utf-8').split('\ndef main():')[0],str(base),'exec'),m.__dict__)
approved=m.Approved('chop');sen=approved.sen
fit=m.read(MEDIA/'fitted.json');source=m.read(MEDIA/'donor_motion.json')
assert m.sha(fit['candidate'])==fit['candidate_sha256']
action=m.append_action(sen,Path(fit['candidate']),fit['candidate_action'])
sen.axe_mount=Matrix(fit['axe_mount']);sen.held_mount=Matrix(fit['held_mount'])
original_digits,_=old.fists(sen)
# The separately imported historical contact module has its own mesh cache;
# this Sentinel instance clears the renderer's cache instead. Read fresh meshes.
while old.a.v.c.evaluated.__name__=='cached_mesh':
    old.a.v.c.evaluated=old.a.v.c.evaluated.__globals__['_evaluated']
sel=old.a.v.c.regions(sen);allowed=old.a.v.seam_permissions(sen);boot=old.a.boots(sen)
bone_error=0;finger_error=0;rows=[];previous=None;maximum_step=0;raw_error=0
for phase in range(65):
    sen.rig.animation_data.action=action
    if action.slots:sen.rig.animation_data.action_slot=action.slots[0]
    frame=1+48*phase/64;bpy.context.scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update()
    basis={b.name:b.matrix_basis.copy() for b in sen.rig.pose.bones}
    for name,expected in original_digits.items():finger_error=max(finger_error,max(abs(x-y) for a,b in zip(basis[name],expected) for x,y in zip(a,b)))
    for name,expected in source['basis'][phase].items():
        if name in original_digits or name=='pelvis':continue
        raw=Matrix(expected)
        raw_error=max(raw_error,max(abs(x-y) for a,b in zip(basis[name],raw) for x,y in zip(a,b)))
        native=Matrix.LocRotScale(raw.translation,raw.to_quaternion().normalized(),Vector((1,1,1)))
        bone_error=max(bone_error,max(abs(x-y) for a,b in zip(basis[name],native) for x,y in zip(a,b)))
    if previous:
        for name,mat in basis.items():
            angle=previous[name].to_quaternion().rotation_difference(mat.to_quaternion()).angle
            maximum_step=max(maximum_step,math.degrees(min(angle,2*math.pi-angle)))
    previous=basis;sen.rig.animation_data.action=None;pose=old.pose(sen,basis);sen.apply(pose);bpy.context.view_layer.update()
    contact=old.r.contacts(sen,pose,phase,sel,allowed,boot);contact['sample']=phase;rows.append(contact)
    print('R69 equipped audit',phase,'body',contact['body_hits'],'axe',contact['axe'],'shield',contact['shield'],flush=True)
report={'candidate_sha256':fit['candidate_sha256'],'samples':65,'native_nonfinger_nonpelvis_basis_error':bone_error,'raw_matrix_decomposition_error':raw_error,
    'original_finger_basis_error':finger_error,'maximum_adjacent_bone_step_deg':maximum_step,
    'body_hits_max':max(r['body_hits'] for r in rows),'equipped':rows,
    'limitations':'Sampled triangle intersections, seam permissions and 12 cm gripping-hand exemption only; no continuous contact, containment or clinical-anatomy certificate.',
    'status':'candidate_pending_author_review','installed':False}
(MEDIA/'audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
assert bone_error<2e-5 and finger_error<2e-5
print('R69 saved source/finger preservation checks passed',bone_error,finger_error,flush=True)
