"""Transfer the fitted source arrow; keep the approved axe fall immutable."""
import bpy, sys, json, hashlib, importlib.util
import numpy as np
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
require_sources()
assert not (O / 'candidate.blend').exists()

spec = importlib.util.spec_from_file_location('preservation', R / 'art/reference_workflow/checks/compare_preservation.py')
preservation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preservation)

def normalized(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    bpy.data.objects[TURN].rotation_euler.z = 0
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()

def arrow_signature():
    return {n: {'vertices': [list(v.co) for v in bpy.data.objects[n].data.vertices],
                'faces': [list(p.vertices) for p in bpy.data.objects[n].data.polygons]}
            for n in ARROWS}

normalized(SOURCE)
original_arrow = arrow_signature()
arrow_samples = []
body_samples = []
rig = bpy.data.objects[RIG]
names = list(rig.pose.bones.keys())
for i in range(325):
    bpy.context.scene.frame_set(i // 2, subframe=(i % 2) / 2)
    bpy.context.view_layer.update()
    body_samples.append([mat(rig.pose.bones[n].matrix) for n in names])
    arrow_samples.append([mat(bpy.data.objects[n].matrix_world) for n in ARROWS])
np.savez_compressed(O / 'source_samples.npz', poses=np.array(body_samples),
                    arrows=np.array(arrow_samples), names=np.array(names))
source_basis = {n: mat(bpy.data.objects[n].matrix_basis) for n in ARROWS}
source_parent = {n: bpy.data.objects[n].parent.name for n in ARROWS}

normalized(BASE)
protected, unsupported = preservation.snapshot(RIG)
(O / 'protected_assets.json').write_text(json.dumps(protected))
expected = np.load(R / 'art/varangian/review/axe_weighted_death_r1/protected_source.npz')
hands = json.loads((R / 'art/varangian/review/axe_weighted_death_r1/build_receipt.json').read_text())['normal_local_hands']
body_error = 0
for i, poses in enumerate(body_samples):
    for j, name in enumerate(names):
        if name not in hands:
            body_error = max(body_error, error(poses[j], expected['pose'][i, list(expected['names']).index(name)]))
assert body_error < 3e-6, ('Arrow source uses a different body fall', body_error)

blood = [o.name for o in bpy.context.scene.objects if o.name.startswith('Overnight melee')]
assert len(blood) == 5, blood
for name in blood:
    obj = bpy.data.objects[name]
    if obj.animation_data and obj.animation_data.action:
        obj.animation_data.action.use_fake_user = True
    bpy.data.objects.remove(obj, do_unlink=True)
assert not any(name in bpy.data.objects for name in ARROWS)
with bpy.data.libraries.load(str(SOURCE), link=False) as (a, b):
    # Blender replaces entries in this input list with Object references.
    b.objects = list(ARROWS)
assert {o.name for o in b.objects} == set(ARROWS)
for obj in b.objects:
    bpy.context.scene.collection.objects.link(obj)
shaft = bpy.data.objects[ARROWS[0]]
imported_rig = shaft.parent
assert imported_rig.type == 'ARMATURE' and imported_rig != bpy.data.objects[RIG]
shaft.parent = bpy.data.objects[RIG]
assert shaft.parent_type == 'BONE' and shaft.parent_bone == 'spine_03'
assert bpy.data.objects[ARROWS[1]].parent == shaft
assert arrow_signature() == original_arrow
bpy.data.objects.remove(imported_rig, do_unlink=True)
sc = bpy.context.scene
sc.frame_start = 0
sc.frame_end = 162
sc.render.fps = 30
sc.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(O / 'candidate.blend'), compress=True)
write('manifest.json', {'candidate': 'candidate.blend', 'candidate_sha256': sha(O / 'candidate.blend'),
                       'axe_fall': BASE.relative_to(R).as_posix(), 'axe_fall_sha256': sha(BASE),
                       'arrow_source': SOURCE.relative_to(R).as_posix(), 'arrow_source_sha256': sha(SOURCE),
                       'source_body_error': body_error, 'source_parent': source_parent,
                       'source_basis': source_basis, 'arrow_geometry_unchanged': True,
                       'removed_melee_blood': blood, 'asset_snapshot_unsupported': unsupported,
                       'frames': [0, 162], 'fps': 30, 'author_approved': False,
                       'scope': 'Add the original fitted arrow to the author-approved axe fall; remove five melee blood effects. No body, hand, cloak, shield or axe track edits.'})
print('AXE_ARROW_CANDIDATE_SAVED', body_error, flush=True)
