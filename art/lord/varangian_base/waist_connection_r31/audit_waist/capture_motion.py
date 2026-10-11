"""Read-only full-cycle R30 waist/attachment capture; no scene saves."""
import bpy, sys, hashlib, json
from pathlib import Path
import numpy as np

repo = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0] = [str(repo/'art/tools'), str(repo/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk
from protected_skirt import snapshot
from evidence import write_evidence

source = Path(bpy.data.filepath)
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
assert source_hash == '160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
names = ['Lord_R14_Belt', 'Lord_R14_Waist_Cushion', 'Lord_R14_Lamellar_Torso', 'Lord_R12_Articulated_Lamellar_Skirt']
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; scene = bpy.context.scene
bones = [b.name for b in rig.data.bones]
objects = {}; arrays = {}; native = {n: [] for n in names}; matrices = []
for index, name in enumerate(names):
    obj = bpy.data.objects[name]
    state = snapshot(obj); obj.data.calc_loop_triangles()
    tri = [list(t.vertices) for t in obj.data.loop_triangles]
    edges = [list(e.vertices) for e in obj.data.edges]
    objects[name] = dict(index=index, state=state, triangles=tri, edges=edges,
                         matrix_world=[list(row) for row in obj.matrix_world],
                         modifiers=[dict(name=m.name, type=m.type,
                                         rig=m.object.name if m.type == 'ARMATURE' and m.object else None,
                                         preserve_volume=m.use_deform_preserve_volume if m.type == 'ARMATURE' else None)
                                    for m in obj.modifiers])
    arrays['raw_'+str(index)] = np.asarray(state['co'])
    arrays['tri_'+str(index)] = np.asarray(tri)
    arrays['edges_'+str(index)] = np.asarray(edges)
    arrays['weights_'+str(index)] = np.array([[w.get(b, 0) for b in bones] for w in state['weights']])

for frame in range(240, 361):
    scene.frame_set(frame); bpy.context.view_layer.update()
    matrices.append(np.array([np.array(rig.matrix_world @ rig.pose.bones[b].matrix @ rig.data.bones[b].matrix_local.inverted() @ rig.matrix_world.inverted()) for b in bones]))
    for name in names: native[name].append(np.asarray(gk.world_mesh(bpy.data.objects[name])[0]))
    if (frame-240) % 30 == 0: print('## R31 native carry capture', frame, flush=True)

arrays['bone_matrices'] = np.asarray(matrices)
arrays['frames'] = np.arange(240, 361)
reproduction = {}
for name in names:
    index = objects[name]['index']; q = arrays['raw_'+str(index)]
    vertices = np.asarray(native[name]); arrays['native_'+str(index)] = vertices
    homogeneous = np.column_stack([q, np.ones(len(q))])
    per_bone = np.einsum('fbij,vj->fbvi', arrays['bone_matrices'], homogeneous)
    predicted = np.einsum('vb,fbvi->fvi', arrays['weights_'+str(index)], per_bone)[:, :, :3]
    reproduction[name] = float(np.max(np.linalg.norm(predicted-vertices, axis=2)))
np.savez_compressed(out/'native_motion.npz', **arrays)
write_evidence(out/'native_capture.json', dict(status='READ-ONLY NATIVE CAPTURE',
    source=str(source), source_sha256=source_hash, frames=list(range(240,361)),
    objects=objects, bones=bones, analytic_reproduction_error_m=reproduction,
    scope='Actual saved source integer phases; no model, rig or skin mutation; no scene save. Matrix replay accepted only if it reproduces actual native geometry.'))
assert max(reproduction.values()) < 1e-6, ('Analytic replay does not reproduce native', reproduction)
assert all(snapshot(bpy.data.objects[n]) == objects[n]['state'] for n in names)
print('## R31 source replay errors', reproduction, flush=True)
