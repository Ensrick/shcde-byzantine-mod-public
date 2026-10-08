"""Fresh source/candidate bone and visible-mesh comparison at equal action phases."""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np

R = Path(__file__).resolve().parents[4]
O = R / 'art/border_rider/review/attack_timing_r129'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sample(start, count):
    phases = []
    for phase in np.linspace(0., 1., 19):
        frame = start + phase * count
        bpy.context.scene.frame_set(int(frame), subframe=frame-int(frame))
        graph = bpy.context.evaluated_depsgraph_get()
        bones = {}
        meshes = {}
        for obj in bpy.data.objects:
            evaluated = obj.evaluated_get(graph)
            if obj.type == 'ARMATURE':
                for bone in evaluated.pose.bones:
                    bones[obj.name + '/' + bone.name] = np.array(bone.matrix)
            elif obj.type == 'MESH' and not obj.hide_render:
                mesh = evaluated.to_mesh()
                vertices = np.empty(len(mesh.vertices)*3)
                mesh.vertices.foreach_get('co', vertices)
                meshes[obj.name] = vertices
                evaluated.to_mesh_clear()
        phases.append((bones, meshes))
    return phases


receipt = json.loads((O/'timing_receipt.json').read_text())
results = {}
for name, row in receipt['actions'].items():
    for kind in ('source', 'candidate'):
        assert sha(R/row[kind]) == row[kind+'_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(R/row['source']))
    source = sample(row['start'], row['sample_count'])
    bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']))
    candidate = sample(row['start'], row['sample_count'])
    bone_error = mesh_error = 0.
    bone_checks = mesh_checks = 0
    for (bones_a, meshes_a), (bones_b, meshes_b) in zip(source, candidate):
        assert bones_a.keys() == bones_b.keys()
        assert meshes_a.keys() == meshes_b.keys()
        for key, value in bones_a.items():
            bone_error = max(bone_error, float(np.max(np.abs(value-bones_b[key]))))
            bone_checks += 1
        for key, value in meshes_a.items():
            assert value.shape == meshes_b[key].shape
            mesh_error = max(mesh_error, float(np.max(np.abs(value-meshes_b[key]))))
            mesh_checks += 1
    assert bone_checks and mesh_checks
    assert bone_error < 2e-6 and mesh_error < 2e-6, (name, bone_error, mesh_error)
    results[name] = dict(phases=19, bone_matrix_comparisons=bone_checks,
                         visible_mesh_comparisons=mesh_checks,
                         max_bone_matrix_error=bone_error,
                         max_mesh_vertex_error_m=mesh_error,
                         loop_seconds=row['sample_count']/bpy.context.scene.render.fps)
    print('## R129 fresh pose preservation', name, bone_error, mesh_error, flush=True)
(O/'pose_audit.json').write_text(json.dumps(dict(
    actions=results, recipe_sha256=sha(__file__),
    timing_receipt_sha256=sha(O/'timing_receipt.json'),
    coverage='19 equal frame phases, all evaluated armature pose matrices and visible local mesh vertices; source/candidate hashes verified. Not a new velocity or fast-cloth simulation pass.',
    author_review='pending', installed=False), indent=2)+'\n', newline='\n')
