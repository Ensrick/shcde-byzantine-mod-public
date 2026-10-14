"""Read-only red contact capture with original source face/binding authority.

Counts are never acceptance. This records current original phase 240 joint
frames, reuses the shared unchanged original surface arrays, and captures every
half phase of the failed greeting in memory. No native scene is written.
"""
from pathlib import Path
import bpy, json, math, hashlib
import numpy as np
from mathutils.bvhtree import BVHTree

SOURCE_RECEIPT = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json')
SOURCE_SURFACES = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/SURFACES.npz')
SOURCE_WITNESS = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/source_contact_offline_v1/SOURCE_WITNESS.json')
NAMES = ['Lord_R30_Scale_shoulder_r', 'Lord_R30_Scale_upper_r', 'Lord_R30_Scale_lower_r',
         'Lord_R26_Rigid_Bracer_r', 'Lord_R30_Original_Closed_Hands', 'Lord_Mace',
         'Lord_R14_Lamellar_Torso', 'Lord_R14_Waist_Cushion', 'Lord_R12_Articulated_Lamellar_Skirt',
         'Male_Peasant_Legs', 'Lord_R30_Scale_upper_l', 'Lord_R30_Scale_lower_l', 'Lord_R26_Rigid_Bracer_l']
RIGS = ['Shared_Humanoid_CC0_Rig', 'Lord_R26_Original_Quaternius_Arm_Rig']
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
matrix = lambda m: [list(row) for row in m]

def joint_frames():
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    result = {}
    for name in RIGS:
        rig = bpy.data.objects[name].evaluated_get(dg)
        result[name] = dict(world=matrix(rig.matrix_world),
                            pose={p.name: matrix(p.matrix) for p in rig.pose.bones})
    return result

def mesh_metadata(obj):
    groups = {g.index: g.name for g in obj.vertex_groups}
    dg = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(dg)
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        triangles = [list(t.vertices) for t in mesh.loop_triangles]
        material_ids = [t.material_index for t in mesh.loop_triangles]
        polygon_ids = [t.polygon_index for t in mesh.loop_triangles]
        evaluated_count = len(mesh.vertices)
    finally:
        evaluated.to_mesh_clear()
    obj.data.calc_loop_triangles()
    raw_triangles = [list(t.vertices) for t in obj.data.loop_triangles]
    topology_modifiers = [m.name for m in obj.modifiers
                          if m.show_viewport and m.type not in ('ARMATURE', 'COLLISION')]
    direct_ids = (len(obj.data.vertices) == evaluated_count and raw_triangles == triangles
                  and not topology_modifiers)
    return dict(raw_vertices=[list(v.co) for v in obj.data.vertices],
                weights=[{groups[g.group]: g.weight for g in v.groups} for v in obj.data.vertices],
                raw_polygons=[list(p.vertices) for p in obj.data.polygons],
                evaluated_triangles=triangles, triangle_material_ids=material_ids,
                triangle_polygon_ids=polygon_ids, evaluated_vertices=evaluated_count,
                raw_to_evaluated_vertex_identity_verified=direct_ids,
                topology_modifiers_requiring_separate_map=topology_modifiers,
                materials=[dict(slot=i, material=s.material.name if s.material else None, link=s.link)
                           for i,s in enumerate(obj.material_slots)],
                parent=obj.parent.name if obj.parent else None, parent_type=obj.parent_type,
                parent_bone=obj.parent_bone, matrix_basis=matrix(obj.matrix_basis),
                parent_inverse=matrix(obj.matrix_parent_inverse),
                modifiers=[dict(name=m.name, type=m.type,
                                rig=m.object.name if m.type == 'ARMATURE' and m.object else None,
                                preserve_volume=m.use_deform_preserve_volume if m.type == 'ARMATURE' else None)
                           for m in obj.modifiers])

def original_source_metadata(gk):
    """Called before any temporary motion edits, at original approved frame 240."""
    assert bpy.context.scene.frame_current == 240
    receipt = json.loads(SOURCE_RECEIPT.read_text(encoding='utf-8'))
    assert receipt['source_sha256'] == '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
    assert receipt['phase'] == 240 and sha(SOURCE_SURFACES) == receipt['surfaces_sha256']
    objects = {r['name']: r for r in receipt['objects']}
    surfaces = np.load(SOURCE_SURFACES, allow_pickle=False)
    trees = {}; metadata = {}
    for name in NAMES:
        obj = bpy.data.objects[name]
        prefix = objects[name]['array_prefix']
        original_v = surfaces[prefix+'_world']; original_t = surfaces[prefix+'_triangles']
        current_v, current_t = gk.world_mesh(obj)
        assert np.array_equal(current_t, original_t), ('Source face identity drift', name)
        assert np.max(np.abs(current_v-original_v)) < 3e-6, ('Shared source evaluated geometry drift', name)
        metadata[name] = mesh_metadata(obj)
        assert np.array_equal(metadata[name]['evaluated_triangles'], original_t)
        trees[name] = BVHTree.FromPolygons(original_v.tolist(), original_t.tolist(), all_triangles=True)
    targets = NAMES[6:10]
    affected = NAMES[:6]+NAMES[10:]
    pairs = {a+'/'+b: [list(p) for p in sorted(trees[a].overlap(trees[b]))]
             for a in affected for b in targets if a != b}
    rest = {n: {b.name: dict(matrix=matrix(b.matrix_local), parent=b.parent.name if b.parent else None)
                for b in bpy.data.objects[n].data.bones} for n in RIGS}
    result = dict(phase=240, receipt=str(SOURCE_RECEIPT), receipt_sha256=sha(SOURCE_RECEIPT),
                  surfaces=str(SOURCE_SURFACES), surfaces_sha256=sha(SOURCE_SURFACES),
                  inclusive_witness=str(SOURCE_WITNESS), inclusive_witness_sha256=sha(SOURCE_WITNESS),
                  native_original_bvh_triangle_pairs=pairs, source_joints=joint_frames(),
                  rest=rest, raw=metadata,
                  limitations='Original face indices and joint frames only. Source overlap inheritance is evidence, never acceptance. Raw to evaluated identity needs actual modifier/topology verification before assigning vertex weights.')
    print('R39 original source face and binding authority captured', flush=True)
    return result

def capture(root, gk, build_info, original, diagnostic_poses):
    root = Path(root); root.mkdir(parents=True, exist_ok=False)
    scene = bpy.context.scene
    topology = {}; buffers = {}; poses = []; contacts = []
    for name in NAMES:
        meta = original['raw'][name]
        topology[name] = np.asarray(meta['evaluated_triangles'], dtype=np.int32)
        buffers[name] = np.empty((565, meta['evaluated_vertices'], 3), dtype=np.float64)
    (root/'ORIGINAL_SOURCE.json').write_text(json.dumps(original, indent=2), encoding='utf-8')
    for index in range(565):
        frame = index/2
        scene.frame_set(math.floor(frame), subframe=frame%1)
        from fit_observer import apply_half_phase
        apply_half_phase(frame,diagnostic_poses); bpy.context.view_layer.update()
        trees = {}
        for name in NAMES:
            vertices, triangles = gk.world_mesh(bpy.data.objects[name])
            assert np.array_equal(triangles, topology[name]), ('Triangle identity changed', name, frame)
            buffers[name][index] = vertices
            trees[name] = BVHTree.FromPolygons(vertices.tolist(), triangles.tolist(), all_triangles=True)
        pairs = {a+'/'+b: [list(p) for p in sorted(trees[a].overlap(trees[b]))]
                 for a in NAMES[:6]+NAMES[10:] for b in NAMES[6:10] if a != b}
        contacts.append(dict(frame=frame, triangle_pairs=pairs))
        frames = joint_frames()
        poses.append(dict(frame=frame, joints=frames,
                          arm_basis={p.name: matrix(p.matrix_basis) for p in bpy.data.objects[RIGS[1]].pose.bones},
                          mace_world=matrix(bpy.data.objects['Lord_Mace'].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)))
        if index%120 == 0:
            print('R39 actual red geometry capture', index, '/564', flush=True)
    files = {}
    for name in NAMES:
        path = root/(name+'.npz')
        np.savez_compressed(path, world=buffers[name], triangles=topology[name])
        files[path.name] = dict(sha256=sha(path), bytes=path.stat().st_size,
                               vertices=buffers[name].shape[1], triangles=len(topology[name]))
    (root/'POSES.json').write_text(json.dumps(poses), encoding='utf-8')
    (root/'CONTACTS.json').write_text(json.dumps(contacts), encoding='utf-8')
    for name in ('ORIGINAL_SOURCE.json', 'POSES.json', 'CONTACTS.json'):
        path = root/name; files[name] = dict(sha256=sha(path), bytes=path.stat().st_size)
    report = dict(status='RED diagnostic observer only; original failed V5 motion retained',
                  input=build_info, frames=565, range=[0,282], step=.5,
                  files=files, total_bytes=sum(row['bytes'] for row in files.values()),
                  source_saved=False, candidate_saved=False, rendered=False, action_curves_created=False,
                  limits='No collision waiver or actor acceptance. Evaluated original face identity, raw source bindings/material indices and current body/arm joint frames support exact joint-local witnesses offline. Triangle overlap is not containment, visibility, continuous clearance or author approval.')
    (root/'CAPTURE.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('R39 red complete capture finished', root, report['total_bytes'], flush=True)
