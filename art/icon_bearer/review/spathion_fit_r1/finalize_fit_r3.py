"""Verify and save R3 without rerendering the completed source-space views."""
import ast
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

sys.dont_write_bytecode=True
RECIPE=Path(__file__).resolve().parent;HERE=RECIPE/'r3'
sys.path.insert(0,str(RECIPE))
from hilt_adjust_r3 import adjust
R2=json.loads((RECIPE/'r2/receipt.json').read_text())
SOURCE=Path(R2['candidate']);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE)==R2['candidate_sha256'] and sha(R2['asset'])==R2['asset_sha256']
names=['grip_before','grip_after','grip_other_side','sheath_front','sheath_oblique','sheath_side',
       'sheath_back','sheath_opening','sheath_rings','sheath_tip','sheath_on_hip']
media={n+'.png':sha(HERE/(n+'.png')) for n in names}
tree=ast.parse((RECIPE/'build_review_r2.py').read_text())
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='data_signature'],type_ignores=[]),'<R2 signature>','exec'))
def load():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.scene.frame_set(265);bpy.context.view_layer.update()
load()
root=bpy.data.objects['SPATHION_SHEATHED__mouth_grip_origin']
old_basis=np.array(root.matrix_basis);old_world=root.matrix_world.copy()
root.matrix_world=Matrix.Translation((0,0,.99))@Matrix.Rotation(np.pi,4,'X')
bpy.context.view_layer.update();root.matrix_world=old_world;bpy.context.view_layer.update()
drift=float(np.max(np.abs(old_basis-np.array(root.matrix_basis))))
world_drift=float(np.max(np.abs(np.array(old_world)-np.array(root.matrix_world))))
assert drift>0 and world_drift<1e-6,(drift,world_drift)
load()
allowed={bpy.data.objects[p+'_Continuous_rounded_grip_and_pommel'].data.name for p in ('Drawn','Sheathed')}
meshes={m.name:data_signature(m) for m in bpy.data.meshes if m.name not in allowed}
actions={a.name:data_signature(a) for a in bpy.data.actions}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
pose={p.name:[list(r) for r in p.matrix_basis] for p in rig.pose.bones}
rests={b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}
transforms={o.name:[list(r) for r in o.matrix_basis] for o in bpy.data.collections['IB_Spathion_R11_Proposed'].objects}
mounts={n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in
        ('SPATHION_DRAWN__grip_origin','SPATHION_SHEATHED__mouth_grip_origin')}
edit=adjust()
assert meshes=={n:data_signature(bpy.data.meshes[n]) for n in meshes}
assert actions=={n:data_signature(bpy.data.actions[n]) for n in actions}
assert pose=={p.name:[list(r) for r in p.matrix_basis] for p in rig.pose.bones}
assert rests=={b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}
for n,before in transforms.items():
    if 'Pommel_rivet_' not in n:assert before==[list(r) for r in bpy.data.objects[n].matrix_basis],n
assert mounts=={n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in mounts}
OUT=Path(r'D:\CodexArtReviews\icon_bearer_spathion_fit_r3');OUT.mkdir(exist_ok=True)
candidate=OUT/'icon_bearer_spathion_fit_r3_LOCAL.blend';assert not candidate.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
assert sha(SOURCE)==R2['candidate_sha256'] and sha(R2['asset'])==R2['asset_sha256']
receipt=dict(state='PROPOSED; author review pending; not installed',author_report='The grip is a bit too large/long',
    source=str(SOURCE),source_sha256=R2['candidate_sha256'],candidate=str(candidate),candidate_sha256=sha(candidate),
    asset=R2['asset'],asset_sha256=R2['asset_sha256'],frame=265,edit=edit,
    protected_meshes=len(meshes),protected_actions=len(actions),protected_bones=len(pose),mounts_exactly_preserved=True,
    view_transform_probe=dict(baseline='RED: world-space inspection round trip changes local basis',
        maximum_basis_drift=drift,maximum_world_drift_m=world_drift,candidate='GREEN: realize from fresh input without inspection transforms'),
    preview_recipe='build_review_r3_preview_probe.py',finalize_recipe='finalize_fit_r3.py',
    hilt_recipe_sha256=sha(RECIPE/'hilt_adjust_r3.py'),preview_sha256=media,
    check_coverage='Static equipped pose; unchanged non-hilt mesh/UV/shape keys, actions, rig rest/pose and exact grip/mouth transforms. R2/shared asset unchanged.',
    pending=['Author smaller-grip review','Complete action/clearance checks','Visibility routing','Sprite export/install'])
(HERE/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('R3_FINALIZED',len(meshes),len(actions),len(pose),'drift caught',drift,flush=True)
