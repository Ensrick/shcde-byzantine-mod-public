"""Create a scoped static review native, preserving the rejected source."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H/'pose_audit'),str(H/'pose_audit/collar_audit'),str(H/'head_audit'),str(H.parent/'design_r89')]
import fit,append_authored_neck,neck_collar_fit,neck_normals,helmet_fit,preservation,anatomy_checks,palettes
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93')
dest=O/'Mameluke_R93_Full_Skull_Neck_Collar_Review.blend'
assert not dest.exists(), 'Never overwrite prior native evidence'
paths=[Path(q.__file__) for q in [fit,append_authored_neck,neck_collar_fit,neck_normals,helmet_fit,preservation,anatomy_checks]]
paths += [H/'pose_audit/original_neck_payload.json',H/'pose_audit/collar_audit/lower_neck_selection.json',H/'pose_audit/collar_audit/actual_opening.json',H/'pose_audit/collar_audit/normal_scope_receipt.json']
dependencies={str(p):fit.g.sha(p) for p in paths}
fit.open_source();before=preservation.snapshot();body_before=anatomy_checks.snapshot_body()
restored=fit.restore_original_neck_and_skull()
head=bpy.data.objects[fit.HEAD]
authored=append_authored_neck.apply(head,source_floor=1.49)
posture=fit.upright_native_neck(.015)
collar=neck_collar_fit.apply(head,bpy.data.objects[fit.TORSO],fit.head_frame(),.004,.007)
normals=neck_normals.apply(head)
rig=bpy.data.objects[fit.SOURCE['assembly']['actor_rig']]
kit=helmet_fit.pure_uniform_kit(rig,bpy.data.objects[fit.HELMET],bpy.data.objects[fit.WRAP],1.075,.009)
anatomy=anatomy_checks.evaluate(body_before,collar)
expected,protected=preservation.check_scope(before)
registry=json.loads(bpy.context.scene['Mameluke_R89_registry'])
assert len(registry)==10
bpy.context.scene['Mameluke_R93_scope']='Static head/skull and actual neck-collar fit review. Motion carrier remains pending; original animation bank is preserved, not certified.'
bpy.context.scene['Mameluke_R93_actor_rig']=rig.name
bpy.context.scene['Mameluke_R93_recipe_sha256']=fit.g.digest(dependencies)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
assert preservation.check_reopened(expected)
reopened_anatomy=anatomy_checks.evaluate(body_before,collar)
assert anatomy==reopened_anatomy
for key in registry:
    palettes.apply(registry,key)
    for z in registry[key]['bindings']:
        slot=bpy.data.objects[z['object']].material_slots[z['slot']]
        assert slot.material.name==z['material'] and slot.link=='OBJECT'
palettes.apply(registry,palettes.DEFAULT)
assert preservation.check_reopened(expected)
assert all(fit.g.sha(p)==sig for p,sig in dependencies.items())
assert fit.g.sha(fit.SOURCE['scene'])==fit.SOURCE['scene_sha256']
receipt=dict(scene=str(dest),scene_sha256=fit.g.sha(dest),source_scene=fit.SOURCE['scene'],source_sha256=fit.SOURCE['scene_sha256'],
    dependencies=dependencies,restored=restored,authored_source_neck=authored,posture=posture,
    actual_collar_fit=collar,neck_normal_transition=normals,helmet_and_wrap=kit,
    evaluated_anatomy=anatomy,protected=protected,registry=registry,ten_palette_sets_verified_after_reopen=True,
    saved_and_reopened=True,author_review='pending',independent_dressed_review='pending',
    motion_validation='not performed; old action bank retained on original rig',installed=False)
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2))
print('## R93 saved/reopened scoped static review',json.dumps(protected),flush=True)
