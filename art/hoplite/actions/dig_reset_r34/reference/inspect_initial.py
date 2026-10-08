"""Read-only R34 ONE initial pose: unchanged source checks plus stricter guard.

The saved candidate is never fitted, keyed or saved here. Actual evaluated
surface crossings and conservative convex nesting refusals have separate scope.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ACTION = HERE.parent
REPO = ACTION.parents[3]
R31 = ACTION.parent / 'dig_pose_r31/reference/inspect_static_pair.py'
R33 = ACTION.parent / 'dig_initial_pose_r33/reference/inspect_initial_pose.py'


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


prior = module('r34_unchanged_original_r31_checks', R31)
wood = module('r34_unchanged_actual_wood_helpers', R33)
SOURCE, KEY, CAL = prior.SOURCE, prior.KEY, prior.CAL
REJECTED = ACTION.parent / 'dig_initial_pose_r33/out/initial_pose.blend'
GUARD = HERE / 'guard_upper_body.py'
SYMMETRY_SCRIPT = ACTION / 'out/wood_contact_symmetry.py'
SYMMETRY_RECEIPT = ACTION / 'out/wood_contact_symmetry.json'
PROOF_CASE_ARCHIVE = ACTION / 'out/case_definition_v6.json'
PREVIOUS_TARGET_CASE_ARCHIVE = ACTION / 'out/case_definition_v7.json'
PREVIOUS_MECHANICAL_CASE_ARCHIVE = ACTION / 'out/case_definition_v8.json'
PREVIOUS_CLEARANCE_CASE_ARCHIVE = ACTION / 'out/case_definition_v9.json'
POLICY_SHA = '280e04bdc83c9469c6e0483e8db3da8043357dcbc88d7726f71b43d0bf7ec4f2'
CALIBRATION_SHA = '0b034c5939d5c51ea075a467566d3ee14d1f622a982767f64bd921dd4ebad46f'
HISTORICAL_FOREARM_RECEIPT = ACTION / 'out/left_forearm_nesting_independent.json'
HISTORICAL_FOREARM_SHA = '75bc2e698fe52535e196366b73a922f3a4bcf6531a2b4620c72f05edb30efd7f'
PORTABLE_FOREARM_RECEIPT = ACTION / 'out/left_forearm_nesting_independent_portable.json'
FIXED = {
    SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
    KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
    REJECTED: 'e3194cb2bb30b8a9c236e3cb65798406533683e6f580eaaade517c04b220bf4c',
    R31: '1dda5cec6edccd1cedc2865e27ad894a8a2ca90a7dc70516653977659e8d2f42',
    R33: '34aaf5c9196a5d0bcac3f9ec313230aa869bbc533a541aee29e11c077b887f60',
    wood.AUDIT: 'a4f99c83f898a6f6f83a4f85232487702d0cb602fa5b15a1d995605ec60ad494',
    prior.HELPERS / 'arm_solver.py': '826783e3b46181aa30f2ff2889f18664fd0bb991e863bd4afc1357925d5a0d19',
    prior.HELPERS / 'validate_cycle.py': '1e72de1eda0b4315daa39477a043eacb8fa2ca6c17570691647726052314d30a',
    prior.HELPERS / 'contact_path.py': 'c097c0c11ec054e72058fbb0aabf235061f1b08bb044bd6f481ef77b04634c02',
    prior.MOTION / 'inspect_motion.py': '61206be14806cf07e62e41bcd7bb4ea0cdd316bfd27555af373d60577db91852',
    CAL: '62df73c613b0d75684b8b9c26baec5489139927901307b93d759efcb6cfef98a',
    GUARD: '2b20cd282bf7a82f8a4ee6b061f11cc349599fa50c9cd89e77518f14e1abeb59',
    ACTION / 'case.json': '012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61',
    PROOF_CASE_ARCHIVE: '65cedc238276df600de60ce30feec064618eb3d68ce9015b340c332e373ce875',
    PREVIOUS_TARGET_CASE_ARCHIVE: '50b4cd9af25ca2b618db8cb07e2aba6d3d2606c61b776c56ec298805eb47e65f',
    PREVIOUS_MECHANICAL_CASE_ARCHIVE: '6c4c130a071d6a8cbe0fae4931b9cc05a0105f230d2c80b3b10708453e5f52c3',
    PREVIOUS_CLEARANCE_CASE_ARCHIVE: '9ab57f38e2d39c04674e94d01a53afebb2e9011131e0fa7da4bf68fdf989960a',
    ACTION / 'out/neutral_chest_yaw_geometry.json': 'dcd4d4755b375bdffeaac1512846a43608dbc927bd246e41501a4bd4260c5a00',
    ACTION / 'out/diagnostic_AD/inspect_initial_with_containment.py': '2a2a2f3219ca3d986bf226d343180ebb0fc09c013ec829dec58e2922e97dabad',
    ACTION / 'out/inspect_AD_containment_refusal.json': '698151ed9d1dd578809294a16af34cc2a8673ab6d476fe9b2ff1ac621f6693cd',
    PORTABLE_FOREARM_RECEIPT: '9f49a376b95bfd09b0da4078f8292916f0ac63da1c453d068e5e9176b19402ab',
    ACTION / 'out/diagnostic_AD/inspect_initial_prior_mechanical.py': '045ec965d43199d61dfab9ff8bd23600fad3157ed7403d2a080e726d74559811',
    ACTION / 'out/source_comparison.json': '2f627b4155f61ae7003c768105e73cef7b230d67e5e0f0c7c7e40e9681f11d68',
    ACTION / 'out/inspect_initial_failed_skin_witness.py': 'd27663149b8c47c94516e1b01362bd1988c654798a1f8576e054c950556f4768',
    ACTION / 'out/toe_reference_diagnostic.json': 'dd3b6b87a89e9eca8df533252f4764ad185123caa0990be29dc483b58024c1bf',
    SYMMETRY_SCRIPT: '0e5bce956db5a1c27552ad0cc76a2465a33d5b9bd570831f0d2c6c0577eda127',
    SYMMETRY_RECEIPT: '9bcaef1701ff3e6f6f98b1bd8b58ea5b81f80967daa994cb49b83d3a3e1360f1',
    ACTION / 'out/wood_contact_symmetry_both_signed45.py': 'cf13854bc394ef27cf95afc3a01b6f67aedded252f52b973a246fcd1ed3005d6',
    ACTION / 'out/wood_contact_symmetry_both_signed45.json': 'b6d387f6ed369f846c285d8229b4b77d6819291fd3855e14186503b2408eabed',
    ACTION / 'out/wood_contact_symmetry_LH_only.py': 'ae4ca93399c84f56615881b7db5f53560c35ab350f898035d2f295fbf82bb7d2',
    ACTION / 'out/wood_contact_symmetry_LH_only.json': 'b59eb2cc89682231f8f1a4282c805f58126c40b7cb5bf53b083e8c02c5a599dd',
}


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def receipt(file):
    return {'path': file.resolve().relative_to(REPO).as_posix(), 'sha256': sha(file)}


def path(raw):
    file = Path(raw)
    file = file.resolve() if file.is_absolute() else (REPO / file).resolve()
    if not file.is_relative_to(REPO):
        raise ValueError('References must remain in repository')
    return file


def vec(value):
    return [float(q) for q in value]


def nonempty_surface(vertices, faces, selection):
    if not vertices or not faces or not selection:
        raise ValueError('Required evaluated geometry selection is empty')
    if any(row['selected_triangles'] <= 0 for row in selection):
        raise ValueError('Every declared evaluated object must contribute triangles')
    if any(not all(math.isfinite(q) for q in point) for point in vertices):
        raise ValueError('Nonfinite evaluated geometry')
    if any(len(set(tri)) != 3 or (vertices[tri[1]]-vertices[tri[0]]).cross(vertices[tri[2]]-vertices[tri[0]]).length <= 1e-12 for tri in faces):
        raise ValueError('Degenerate evaluated triangle in required coverage')
    return {'verts': vertices, 'faces': faces, 'selection': selection,
            'tree': BVHTree.FromPolygons(vertices, faces, all_triangles=True)}


def left_surface(name):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != 'MESH':
        raise ValueError('Missing actual left boot/leg object: ' + name)
    names = {'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'ball_leaf_l'}
    ids = {g.index for g in obj.vertex_groups if g.name in names}
    if not ids:
        raise ValueError('Missing left-side native weights: ' + name)
    eo = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = eo.to_mesh()
    try:
        me.calc_loop_triangles()
        keep = {v.index for v in me.vertices
                if sum(g.weight for g in v.groups if g.group in ids) > .75}
        original = [tuple(t.vertices) for t in me.loop_triangles
                    if all(i in keep for i in t.vertices)]
        mixed = sum(any(i in keep for i in t.vertices) and not all(i in keep for i in t.vertices) for t in me.loop_triangles)
        used = sorted({i for tri in original for i in tri})
        remap = {old: new for new, old in enumerate(used)}
        vertices = [eo.matrix_world @ me.vertices[i].co for i in used]
        faces = [tuple(remap[i] for i in tri) for tri in original]
        selection = [{'object': name, 'evaluated_vertices': len(me.vertices),
                      'selected_vertices': len(used), 'selected_triangles': len(faces),
                      'original_vertex_indices': used,
                      'evaluated_triangles_total': len(me.loop_triangles),
                      'excluded_mixed_left_weight_boundary_triangles': mixed,
                      'left_native_weight_groups': sorted(g.name for g in obj.vertex_groups if g.index in ids),
                      'left_weight_threshold_exclusive': .75}]
        return nonempty_surface(vertices, faces, selection)
    finally:
        eo.to_mesh_clear()


def blade_surface():
    obj = bpy.data.objects.get('B3_Shovel')
    if obj is None or obj.type != 'MESH' or len(obj.data.vertices) != 44:
        raise ValueError('Original 44-vertex shovel required')
    eo = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = eo.to_mesh()
    try:
        if len(me.vertices) != 44:
            raise ValueError('Evaluated original shovel topology changed')
        me.calc_loop_triangles()
        original = [tuple(t.vertices) for t in me.loop_triangles
                    if all(i >= 32 for i in t.vertices)]
        used = sorted({i for tri in original for i in tri})
        if set(used) != set(range(32, 44)):
            raise ValueError('Nonempty complete original iron blade selection required')
        remap = {old: new for new, old in enumerate(used)}
        vertices = [eo.matrix_world @ me.vertices[i].co for i in used]
        faces = [tuple(remap[i] for i in tri) for tri in original]
        surface = nonempty_surface(vertices, faces, [{'object': obj.name,
            'selected_triangles': len(faces), 'selected_vertices': len(used),
            'original_vertex_indices': used}])
        furthest = max(obj.data.vertices[i].co.z for i in used)
        edge_ids = [i for i in used if abs(obj.data.vertices[i].co.z - furthest) <= 1e-6]
        edge_world = [eo.matrix_world @ me.vertices[i].co for i in edge_ids]
        if len(edge_ids) < 2 or max((a-b).length for a in edge_world for b in edge_world) < .05:
            raise ValueError('Nonempty actual cutting-edge span required')
        surface['cutting_edge'] = {'selection': 'Original blade vertices at maximum bladeward local Z',
            'original_vertex_indices': edge_ids, 'local_z_m': furthest,
            'world_vertices_m': [vec(v) for v in edge_world],
            'midpoint_world_m': vec(sum(edge_world, Vector()) / len(edge_world))}
        return surface
    finally:
        eo.to_mesh_clear()


def boundary(surface):
    edges = {}
    for tri in surface['faces']:
        for i in range(3):
            key = tuple(sorted((tri[i], tri[(i+1) % 3])))
            edges[key] = edges.get(key, 0) + 1
    return {'edges': len(edges), 'boundary_edges': sum(n == 1 for n in edges.values()),
            'nonmanifold_edges': sum(n != 2 for n in edges.values()),
            'closed_original_selected_surface': all(n == 2 for n in edges.values())}


def surface_samples(surface):
    # Original vertices, triangle centroids and edge midpoints; no scene edits.
    points = list(surface['verts'])
    for tri in surface['faces']:
        a, b, c = [surface['verts'][i] for i in tri]
        points.extend(((a+b+c)/3, (a+b)/2, (a+c)/2, (b+c)/2))
    if not points:
        raise ValueError('Empty actual surface containment samples')
    return points


def containment(points, planes):
    if not points or not planes:
        raise ValueError('Empty convex containment coverage')
    rows = [max((p-center).dot(normal) for center, normal in planes) for p in points]
    inside = [i for i, value in enumerate(rows) if value < -1e-6]
    return {'sample_count': len(points), 'inside_sample_count': len(inside),
            'inside_examples': [{'sample': i, 'world_m': vec(points[i]),
                'max_outward_plane_m': rows[i]} for i in inside[:8]],
            'minimum_max_outward_plane_m': min(rows)}


def closed_convex_surface(surface):
    """Memory-only conservative envelope, including triangle intersection coverage."""
    bm = bmesh.new()
    try:
        vertices = [bm.verts.new(v) for v in surface['verts']]
        result = bmesh.ops.convex_hull(bm, input=vertices, use_existing_faces=False)
        interior = list(set(result.get('geom_unused', [])+result.get('geom_interior', [])))
        if interior:
            bmesh.ops.delete(bm, geom=interior, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        volume = bm.calc_volume(signed=True)
        if volume <= 1e-8 or not bm.faces or any(len(e.link_faces) != 2 for e in bm.edges):
            raise ValueError('Nonempty closed outward convex envelope required')
        planes = [(f.calc_center_median().copy(), f.normal.copy()) for f in bm.faces]
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        verts = [v.co.copy() for v in bm.verts]
        faces = [tuple(v.index for v in f.verts) for f in bm.faces]
        hull = nonempty_surface(verts, faces, [{'object': 'memory_only_convex_envelope',
            'selected_vertices': len(verts), 'selected_triangles': len(faces)}])
        return planes, hull, {'vertices': len(verts), 'triangles': len(faces),
            'signed_volume_m3': volume, 'closed_two_faces_per_edge': True}
    finally:
        bm.free()


def forearm_clearance_rule(case):
    rule = case['initial_forearm_body_clearance']
    required = {'sides': ['l', 'r'], 'centerline_samples': 33,
        'skin_object': 'Male_Peasant_Arms', 'skin_weight_threshold_exclusive': .5,
        'inside_signed_distance_threshold_m': -2e-5,
        'maximum_new_inside_centerline_samples': 0, 'maximum_new_inside_forearm_skin_vertices': 0}
    if any(rule[name] != value for name, value in required.items()):
        raise ValueError('Exact predeclared stronger forearm containment rule required')
    if rule['reference']['sha256'] != HISTORICAL_FOREARM_SHA or path(rule['reference']['path']) != HISTORICAL_FOREARM_RECEIPT.resolve():
        raise ValueError('Forearm containment declaration lost its frozen diagnostic provenance')
    portable = json.loads(PORTABLE_FOREARM_RECEIPT.read_bytes())
    if (portable['historical_raw_sha256'] != HISTORICAL_FOREARM_SHA
            or path(portable['historical_raw_path']) != HISTORICAL_FOREARM_RECEIPT.resolve()
            or portable['changed_input_key_count'] != 4
            or portable['numeric_or_verdict_changes'] != 0):
        raise ValueError('Portable historical receipt lost its exact raw lineage')
    return rule


def forearm_clearance_snapshot(case, immutable_selector=None):
    """Actual current geometry; selector is copied numerically from native p14."""
    rule = forearm_clearance_rule(case)
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    skin = bpy.data.objects.get(rule['skin_object'])
    if skin is None or skin.type != 'MESH' or not skin.data.vertices:
        raise ValueError('Nonempty original forearm skin mesh required')
    raw_count = len(skin.data.vertices)
    if immutable_selector is None:
        groups = {group.name: group.index for group in skin.vertex_groups}
        ids = {}
        for side in rule['sides']:
            name = 'lowerarm_'+side
            if name not in groups:
                raise ValueError('Required original lowerarm weight group missing: '+name)
            ids[side] = [vertex.index for vertex in skin.data.vertices if any(
                weight.group == groups[name] and weight.weight > rule['skin_weight_threshold_exclusive'] for weight in vertex.groups)]
        immutable_selector = {'skin_object': rule['skin_object'], 'original_vertex_count': raw_count,
            'source_lowerarm_weight_threshold_exclusive': rule['skin_weight_threshold_exclusive'],
            'source_vertex_ids': ids}
    elif immutable_selector['skin_object'] != rule['skin_object'] or immutable_selector['original_vertex_count'] != raw_count or immutable_selector['source_lowerarm_weight_threshold_exclusive'] != rule['skin_weight_threshold_exclusive']:
        raise ValueError('Candidate cannot alter original forearm selector topology or threshold')
    for side in rule['sides']:
        selected = immutable_selector['source_vertex_ids'][side]
        if not selected or len(selected) != len(set(selected)) or any(not isinstance(i, int) or not 0 <= i < raw_count for i in selected):
            raise ValueError('Nonempty distinct immutable source forearm IDs required: '+side)
    actual = prior.checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
    actual = nonempty_surface(actual['verts'], actual['faces'], actual['selection'])
    planes, hull, closure = closed_convex_surface(actual)
    threshold = rule['inside_signed_distance_threshold_m']
    def signed(point):
        value = max((point-center).dot(normal) for center, normal in planes)
        if not math.isfinite(value):
            raise ValueError('Nonfinite native signed forearm clearance')
        return value
    def surface_row(points, ids):
        if not points or len(points) != len(ids):
            raise ValueError('Missing current evaluated forearm containment coverage')
        rows = [{'vertex_id': identity, 'world_m': vec(point), 'max_outward_closed_hull_plane_m': signed(point)} for identity, point in zip(ids, points)]
        inside = [row for row in rows if row['max_outward_closed_hull_plane_m'] < threshold]
        return {'selected_vertices': len(rows), 'inside_vertex_ids': sorted(row['vertex_id'] for row in inside),
            'inside_vertex_count': len(inside), 'minimum_max_outward_closed_hull_plane_m': min(row['max_outward_closed_hull_plane_m'] for row in rows),
            'deepest_inside_examples': sorted(inside, key=lambda row: row['max_outward_closed_hull_plane_m'])[:8]}
    evaluated = skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        if len(mesh.vertices) != raw_count:
            raise ValueError('Original raw/evaluated skin vertex identities must correspond exactly')
        skin_points = {side: [evaluated.matrix_world @ mesh.vertices[i].co for i in immutable_selector['source_vertex_ids'][side]] for side in rule['sides']}
    finally:
        evaluated.to_mesh_clear()
    sides = {}
    for side in rule['sides']:
        E = (rig.matrix_world @ rig.pose.bones['lowerarm_'+side].matrix).translation.copy()
        W = (rig.matrix_world @ rig.pose.bones['hand_'+side].matrix).translation.copy()
        if (W-E).length <= 1e-6:
            raise ValueError('Nonzero native forearm centerline required')
        points = [E+(W-E)*i/(rule['centerline_samples']-1) for i in range(rule['centerline_samples'])]
        chain = [{'sample_id': i, 'elbow_to_wrist_fraction': i/32, 'world_m': vec(point), 'max_outward_closed_hull_plane_m': signed(point)} for i, point in enumerate(points)]
        sleeve = bpy.data.objects.get('Byzantine_Padded_Sleeve_'+side.upper())
        if sleeve is None or sleeve.type != 'MESH':
            raise ValueError('Original production sleeve required for separate containment report')
        group = sleeve.vertex_groups.get('lowerarm_'+side)
        if group is None:
            raise ValueError('Nonempty original sleeve lowerarm weights required')
        eo = sleeve.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = eo.to_mesh()
        try:
            cloth_ids = [vertex.index for vertex in me.vertices if any(weight.group == group.index and weight.weight > rule['skin_weight_threshold_exclusive'] for weight in vertex.groups)]
            cloth = surface_row([eo.matrix_world @ me.vertices[i].co for i in cloth_ids], cloth_ids)
        finally:
            eo.to_mesh_clear()
        sides[side] = {'E_world_m': vec(E), 'W_world_m': vec(W), 'centerline_samples': chain,
            'inside_centerline_sample_ids': [row['sample_id'] for row in chain if row['max_outward_closed_hull_plane_m'] < threshold],
            'immutable_source_selected_forearm_skin': surface_row(skin_points[side], immutable_selector['source_vertex_ids'][side]),
            'current_forearm_sleeve_containment_report_only': cloth}
    return {'native_frame': bpy.context.scene.frame_current, 'immutable_source_skin_selector': immutable_selector,
        'actual_original_cuirass_surface_selection': actual['selection'], 'actual_original_cuirass_surface_topology': boundary(actual),
        'closed_conservative_cuirass_hull': closure, 'signed_inside_threshold_m': threshold, 'sides': sides}


def untouched_source_pose_errors(key):
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError('Source calibration must initialize on untouched protected p14')
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    if set(key['basis']) != set(rig.pose.bones.keys()):
        raise ValueError('Original complete source pose-bone set required before calibration')
    basis_error = max(prior.error(rig.pose.bones[name].matrix_basis, Matrix(value))['maximum_matrix_element'] for name, value in key['basis'].items())
    original_pelvis = Matrix(json.loads((ACTION/'out/source_comparison.json').read_bytes())['poses']['p14']['body_world']['pelvis'])
    pelvis_error = prior.error(rig.matrix_world @ rig.pose.bones['pelvis'].matrix, original_pelvis)['maximum_matrix_element']
    if not math.isfinite(basis_error) or not math.isfinite(pelvis_error) or max(basis_error, pelvis_error) > 2e-5:
        raise ValueError('Fitted or mutated p14 pose cannot become a source baseline')
    return {'complete_basis': basis_error, 'pelvis_world': pelvis_error}


def source_forearm_clearance(case):
    errors = untouched_source_pose_errors(json.loads(KEY.read_bytes()))
    return {'source': receipt(SOURCE), 'immutable_source_pose_errors': errors,
        'snapshot': forearm_clearance_snapshot(case)}


def candidate_forearm_clearance(case, baseline):
    if baseline['source']['sha256'] != FIXED[SOURCE]:
        raise ValueError('Only immutable original source forearm clearance baseline permitted')
    current = forearm_clearance_snapshot(case, baseline['snapshot']['immutable_source_skin_selector'])
    comparisons = {}
    for side in forearm_clearance_rule(case)['sides']:
        original = baseline['snapshot']['sides'][side]
        candidate = current['sides'][side]
        new_chain = sorted(set(candidate['inside_centerline_sample_ids'])-set(original['inside_centerline_sample_ids']))
        new_skin = sorted(set(candidate['immutable_source_selected_forearm_skin']['inside_vertex_ids'])-set(original['immutable_source_selected_forearm_skin']['inside_vertex_ids']))
        comparisons[side] = {'new_inside_centerline_sample_ids': new_chain, 'new_inside_forearm_skin_vertex_ids': new_skin,
            'passed': not new_chain and not new_skin}
    return {'declaration': case['initial_forearm_body_clearance'], 'untouched_original_source_baseline': baseline,
        'candidate': current, 'source_identity_comparisons': comparisons,
        'passed': all(row['passed'] for row in comparisons.values()),
        'scope': 'Both actual native elbow-to-wrist chains and immutable original lowerarm-dominant skin IDs must have zero NEW enclosed identities relative to p14. Sleeve containment is separate report-only evidence for pixel review. Conservative cuirass envelope can include garment concavities; it is not a watertight anatomical body or future motion guarantee.'}


def working_task_correction_rule(case):
    rule = case['working_hold_task_floor_correction']
    if rule['old_LH_task_supination_degrees'] != [30., 95.] or rule['new_LH_task_supination_degrees'] != [-65., 95.] or rule['effective_candidate_supination_degrees'] != [-65., 65.]:
        raise ValueError('Only precisely predeclared prospective LH tucked-task floor correction permitted')
    evidence = ACTION/'out/neutral_chest_yaw_geometry.json'
    if rule['evidence']['sha256'] != FIXED[evidence] or path(rule['evidence']['path']) != evidence.resolve():
        raise ValueError('Prospective task correction lost its analytic provenance')
    return rule


def initialize_corrected_working_task(case, key):
    """Construct once on p14; retain numeric copies only across reopened files."""
    rule = working_task_correction_rule(case)
    errors = untouched_source_pose_errors(key)
    override = {'l': {'supination': tuple(rule['new_LH_task_supination_degrees'])}}
    solver = prior.ArmSolver(bpy.data.objects['Shared_Humanoid_CC0_Rig'], key, bounds=override)
    bounds = {side: {name: list(values) for name, values in solver.bounds[side].items()} for side in 'lr'}
    if bounds['l']['supination'] != rule['new_LH_task_supination_degrees']:
        raise ValueError('Constructor cannot expand the declared corrected LH task interval')
    result = {'source': receipt(SOURCE), 'immutable_key': receipt(KEY), 'source_pose_errors': errors,
        'sole_constructor_bound_override': {'l': {'supination': list(override['l']['supination'])}},
        'frozen_constructed_task_bounds': bounds,
        'immutable_source_hand_anatomical_axes': {side: [vec(axis) for axis in solver.axes[side]] for side in 'lr'},
        'source_baseline_anatomy': json.loads(json.dumps(solver.baseline)),
        'scope': 'Fresh ArmSolver constructed once from untouched p14 and original K with only declared LH task-floor override. No old solver/defaults/trial bound mutation; no live Blender references retained. Frozen NativeGuard remains a separate unchanged physical refusal.'}
    del solver
    return result


def corrected_working_task_measurement(case, calibration, initial):
    working_task_correction_rule(case)
    if calibration['source']['sha256'] != FIXED[SOURCE] or calibration['immutable_key']['sha256'] != FIXED[KEY]:
        raise ValueError('Corrected task interval requires immutable source calibration')
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    world = rig.matrix_world
    shaft = (bpy.data.objects['B3_Shovel'].matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    sides = {}
    for side in 'lr':
        original_bounds = initial['original_arm_bounds'][side]
        bounds = calibration['frozen_constructed_task_bounds'][side]
        S, E, W = [(world @ rig.pose.bones[name+side].matrix).translation.copy() for name in ('upperarm_', 'lowerarm_', 'hand_')]
        axes = [Vector(axis) for axis in calibration['immutable_source_hand_anatomical_axes'][side]]
        measured = prior.wrist_decomp(side, S, E, W, (world @ rig.pose.bones['hand_'+side].matrix).to_3x3(), axes, shaft)
        if measured is None:
            raise ValueError('Singular wrist refuses prospective task interval')
        measured['elbow_flexion'] = 180-math.degrees((S-E).angle(W-E))
        failures = []
        for name, (low, high) in bounds.items():
            if not math.isfinite(measured[name]) or not low-.001 <= measured[name] <= high+.001:
                failures.append({'check': name, 'value': measured[name], 'declared_limits': [low, high]})
            old = original_bounds[name]
            expected = working_task_correction_rule(case)['old_LH_task_supination_degrees'] if side == 'l' and name == 'supination' else [low, high]
            if any(abs(a-b) > .001 for a, b in zip(old, expected)):
                failures.append({'check': 'unexpected_other_original_task_bound_change', 'field': name, 'original': old, 'source_expected': expected})
            previous = initial['arms'][side]['anatomy'].get(name)
            if previous is None or not math.isfinite(previous) or abs(previous-measured[name]) > .001:
                failures.append({'check': 'independent_source_axis_measurement_mismatch', 'field': name, 'original_value': previous, 'source_axis_value': measured[name]})
        sides[side] = {'anatomy_measured_with_immutable_source_axes': measured,
            'frozen_corrected_task_bounds': bounds, 'unchanged_original_task_bounds': original_bounds,
            'passed': not failures, 'failures': failures}
    return {'declaration': case['working_hold_task_floor_correction'], 'source_constructed_calibration': calibration,
        'sides': sides, 'passed': all(row['passed'] for row in sides.values()),
        'scope': 'Corrected task intervals only. Physical NativeGuard and every contact/structural/equipment/containment gate must independently pass before a precisely matching original below30 LH floor failure can be named an expected prospective difference.'}


def prospective_task_failure_classification(case, contacts, task, strict_pass, extra_geometry_failures):
    old_limits = working_task_correction_rule(case)['old_LH_task_supination_degrees']
    measured = task['sides']['l']['anatomy_measured_with_immutable_source_axes']['supination']
    potential, unaffected = [], []
    for failure in contacts['all_other_original_failures']:
        value = failure.get('value')
        matched = failure['check'] == 'original_arm_supination' and failure.get('selection') == 'l' and isinstance(value, dict) and value.get('limits') == old_limits
        if matched:
            reported = value.get('value')
            matched = isinstance(reported, (int, float)) and math.isfinite(reported) and reported < old_limits[0]-.001 and abs(reported-measured) <= .001
        (potential if matched else unaffected).append(failure)
    eligible = task['passed'] and contacts['passed'] and strict_pass and not extra_geometry_failures and not unaffected
    expected = potential if eligible else []
    remaining = unaffected if eligible else contacts['all_other_original_failures']
    original_task_failures = [row for row in contacts['all_other_original_failures'] if row['check'].startswith('original_arm_')]
    return {'original_R26_task_interval_failures_retained': original_task_failures,
        'original_R26_task_intervals_passed': not original_task_failures,
        'precisely_matching_original_below30_LH_floor_failures': potential,
        'all_corrected_task_physical_contact_structural_geometry_gates_passed': eligible,
        'expected_prospective_LH_task_floor_differences': expected,
        'remaining_original_failures': remaining,
        'unchanged_original_checks_passed_apart_from_named_declared_changes': not remaining,
        'scope': 'Raw original task RED remains unchanged. Only finite, precisely named LH supination below its old30-degree tucked-task floor is expected, and only when corrected source-initialized task bounds and every frozen physical/contact/structural/mesh/containment gate pass. No other failure is waived.'}


def blade_leg_geometry(blade):
    blade_planes, blade_envelope, blade_hull = closed_convex_surface(blade)
    rows = {}
    for label, name in [('left_boot', 'Male_Peasant_Feet'), ('left_leg', 'Male_Peasant_Legs')]:
        surface = left_surface(name)
        planes, envelope, hull = closed_convex_surface(surface)
        crossing = prior.checks.overlap_report(blade, surface)
        near = [wood.workspace.nearest(surface['tree'], point) for point in surface_samples(blade)]
        rows[label] = {'selection': surface['selection'], 'original_surface_topology': boundary(surface),
            'actual_triangle_test': crossing, 'closed_conservative_hull': hull,
            'conservative_blade_left_hull_triangle_test': prior.checks.overlap_report(blade_envelope, envelope),
            'blade_samples_inside_left_hull': containment(surface_samples(blade), planes),
            'left_samples_inside_blade_hull': containment(surface_samples(surface), blade_planes),
            'minimum_sampled_actual_surface_distance_m': min(row['distance_m'] for row in near)}
    return {'blade_selection': blade['selection'], 'blade_surface_topology': boundary(blade),
            'blade_closed_convex_hull': blade_hull, 'pairs': rows,
            'scope': 'Actual evaluated triangle crossings plus conservative closed convex nesting refusal in both directions. Open garment surfaces are not declared watertight; envelopes may include concavities. Sampled unsigned distance is not global clearance.'}


def axial_roll(tool):
    rotation = tool.to_3x3().normalized()
    axis = rotation.col[2].normalized()
    x = axis.cross(Vector((0, 0, 1)))
    if x.length < 1e-7:
        raise ValueError('Singular vertical axial-roll comparison')
    x.normalize()
    canonical = Matrix((x, axis.cross(x), axis)).transposed()
    residual = canonical.inverted() @ rotation
    return math.degrees(math.atan2(residual[1][0], residual[0][0]))


def projection(point, axis):
    if not all(math.isfinite(v) for v in [*point, *axis]) or axis.z >= -1e-6:
        raise ValueError('Finite downward blade direction required')
    distance = -point.z / axis.z
    if distance < -2e-5:
        raise ValueError('Ground intersection must be forward along the bladeward ray')
    hit = point + axis * distance
    return hit


def target_geometry(blade, case, source_roll):
    target = case['foot_target']
    toe = Vector(target['left_distal_toe_world_m'])
    right = Vector(target['anatomical_right_world'])
    front = Vector(target['anatomical_forward_world'])
    if abs(right.length-1) > 2e-5 or abs(front.length-1) > 2e-5 or abs(right.dot(front)) > 2e-5:
        raise ValueError('Frozen anatomical horizontal axes must be orthonormal')
    if abs(right.z)+abs(front.z) > 1e-7:
        raise ValueError('Ground-target axes must be horizontal')
    bounds = [target['allowed_right_offset_from_distal_toe_m'], target['allowed_forward_offset_from_distal_toe_m']]
    if any(len(row) != 2 or not all(math.isfinite(float(q)) for q in row) or row[0] >= row[1] for row in bounds):
        raise ValueError('Explicit nonempty target rectangle required')
    def aim(point):
        delta = point-toe
        r, f = delta.dot(right), delta.dot(front)
        return {'ground_world_m': vec(point), 'right_from_left_distal_toe_m': r,
                'forward_from_left_distal_toe_m': f,
                'inside_declared_rectangle': bounds[0][0]-2e-5 <= r <= bounds[0][1]+2e-5 and bounds[1][0]-2e-5 <= f <= bounds[1][1]+2e-5}
    tool = bpy.data.objects['B3_Shovel'].matrix_world.copy()
    axis = tool.to_3x3().col[2].normalized()
    tip = tool @ Vector((0, 0, 1.3))
    edge = [Vector(q) for q in blade['cutting_edge']['world_vertices_m']]
    center = Vector(blade['cutting_edge']['midpoint_world_m'])
    pitch = math.degrees(math.asin(max(-1, min(1, -axis.z))))
    roll = axial_roll(tool)
    relative_roll = (roll-source_roll+180) % 360-180
    boot = left_surface('Male_Peasant_Feet')
    witness = min(boot['verts'], key=lambda q: (q-toe).length)
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    if 'ball_leaf_l' not in rig.pose.bones:
        raise ValueError('Required original skeletal toe reference missing')
    leaf_tail = rig.matrix_world @ rig.pose.bones['ball_leaf_l'].tail
    pitch_bounds = case['tool_orientation_preferences']['initial_downward_pitch_preference_deg']
    tip_bounds = target['initial_tip_height_preference_m']
    return {'actual_cutting_edge': blade['cutting_edge'],
            'shaft_axis_ground_ray': aim(projection(tip, axis)),
            'actual_cutting_edge_midpoint_ground_ray': aim(projection(center, axis)),
            'actual_cutting_edge_vertex_ground_rays': [aim(projection(q, axis)) for q in edge],
            'cutting_edge_vertical_ground_footprint': [aim(Vector((q.x, q.y, 0))) for q in edge],
            'axis_to_actual_edge_midpoint_ground_distance_m': (projection(tip, axis)-projection(center, axis)).length,
            'actual_blade_world_z_bounds_m': [min(q.z for q in blade['verts']), max(q.z for q in blade['verts'])],
            'nominal_initial_tip_world_m': vec(tip), 'actual_blade_pitch_deg': pitch,
            'downward_pitch_preference_met': pitch_bounds[0] <= pitch <= pitch_bounds[1],
            'nominal_initial_tip_hover_preference_met': tip_bounds[0] <= tip.z <= tip_bounds[1],
            'actual_blade_clear_of_ground': min(q.z for q in blade['verts']) >= -2e-5,
            'actual_rigid_axial_roll_deg': roll, 'source_rigid_axial_roll_deg': source_roll,
            'rigid_axial_roll_from_source_deg': relative_roll,
            'rigid_roll_within_case_max': abs(relative_roll) <= case['tool_orientation_preferences']['rigid_axial_roll_from_source_max_deg']+1e-4,
            'native_skeletal_toe_reference': {'bone': 'ball_leaf_l', 'kind': 'world bone tail',
                'world_m': vec(leaf_tail), 'error_to_frozen_source_reference_m': (leaf_tail-toe).length},
            'frozen_skeletal_toe_nearest_actual_left_boot_vertex': {'world_m': vec(witness),
                'distance_to_skeletal_reference_m': (witness-toe).length,
                'scope': 'Bone tail is not a boot skin vertex; this distance is reported, not required to vanish.'},
            'frozen_foot_target': target,
            'scope': 'Actual blade edge midpoint and shaft ray are separately gated. Full edge width/spread and vertical footprint are reported, not forced into the small aiming rectangle. No soil contact or motion is asserted.'}


def deformation_bindings(names=None):
    names = names or ('Male_Peasant_Feet', 'Male_Peasant_Legs', 'Male_Peasant_Arms',
             'Male_Peasant_Body', 'Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R',
             'Byzantine_Quilted_Cuirass')
    result = {}
    for name in names:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != 'MESH':
            raise ValueError('Missing original deformation object: '+name)
        modifiers = []
        for modifier in obj.modifiers:
            row = {field: getattr(modifier, field) for field in (
                'name', 'type', 'show_viewport', 'show_render',
                'use_deform_preserve_volume', 'use_vertex_groups', 'use_bone_envelopes',
                'vertex_group', 'invert_vertex_group', 'use_multi_modifier') if hasattr(modifier, field)}
            if hasattr(modifier, 'object'):
                row['object'] = modifier.object.name if modifier.object else None
            modifiers.append(row)
        result[name] = {'parent': obj.parent.name if obj.parent else None,
            'parent_type': obj.parent_type, 'parent_bone': obj.parent_bone,
            'matrix_basis': [vec(row) for row in obj.matrix_basis],
            'matrix_parent_inverse': [vec(row) for row in obj.matrix_parent_inverse],
            'modifiers': modifiers}
    return result


def compare_bindings(reference):
    candidate = deformation_bindings(tuple(reference))
    rows = []
    for name, source in reference.items():
        actual = candidate[name]
        fields = ('parent', 'parent_type', 'parent_bone', 'modifiers')
        equal = all(source[field] == actual[field] for field in fields)
        errors = {field: prior.error(Matrix(actual[field]), Matrix(source[field])) for field in ('matrix_basis', 'matrix_parent_inverse')}
        equal = equal and all(row['maximum_matrix_element'] <= 2e-5 for row in errors.values())
        rows.append({'object': name, 'preserved': equal, 'local_matrix_errors': errors,
                     'source': source, 'candidate': actual})
    return {'objects': rows, 'passed': bool(rows) and all(row['preserved'] for row in rows),
            'scope': 'Original mesh parent/local transforms and listed deformation modifier bindings/settings; coherent bone-driven world movement remains permitted.'}


def equipment_binding_check(reference, source_tool_gram, source_tool_det):
    current = deformation_bindings(tuple(reference))
    rows = []
    for name, record in reference.items():
        fields = ('parent', 'parent_type', 'parent_bone', 'modifiers')
        equal = all(record[field] == current[name][field] for field in fields)
        rows.append({'object': name, 'preserved': equal,
            'source_parent_and_modifiers': {field: record[field] for field in fields},
            'candidate_parent_and_modifiers': {field: current[name][field] for field in fields}})
    rotation = bpy.data.objects['B3_Shovel'].matrix_world.to_3x3()
    gram = rotation.transposed() @ rotation
    gram_error = max(abs(gram[i][j]-source_tool_gram[i][j]) for i in range(3) for j in range(3))
    determinant_error = abs(rotation.determinant()-source_tool_det)
    return {'objects': rows, 'tool_rigid_gram_matrix_error': gram_error,
            'tool_rigid_determinant_error': determinant_error,
            'passed': bool(rows) and all(row['preserved'] for row in rows) and gram_error <= 2e-5 and determinant_error <= 2e-5,
            'scope': 'Source shovel/shield parent and deformation stack retained. Source tool scale/shear metric retained while coherent rigid placement remains permitted; full shield mount matrix is separately gated.'}


def declared_orbits(case):
    """Read only the frozen case's exact discrete octagonal whitelist."""
    turns = {}
    for side, label in (('l', 'LH'), ('r', 'RH')):
        allowed = case['cylindrical_contact_rule']['allowed_'+label+'_orbital_turn_degrees']
        if not isinstance(allowed, list) or not allowed or any(isinstance(q, bool) or not isinstance(q, (int, float)) or not math.isfinite(q) or q % 45 != 0 or not -180 < q <= 180 for q in allowed):
            raise ValueError('Predeclared discrete source octagonal turns required: '+label)
        if len(allowed) != len(set(allowed)) or 0 not in allowed:
            raise ValueError('Distinct case orbit whitelist including original grip required: '+label)
        turns[side] = allowed
    return turns


def original_wood_orbital_symmetry(case):
    """Independently prove every declared step preserves source wood surface."""
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError('Actual wood orbit proof must initialize on protected p14')
    obj = bpy.data.objects['B3_Shovel']
    if len(obj.data.vertices) != 44:
        raise ValueError('Original shovel topology required for wood orbit proof')
    points = [v.co.copy() for v in obj.data.vertices[:16]]
    polygons = [tuple(poly.vertices) for poly in obj.data.polygons if all(i < 16 for i in poly.vertices)]
    original = {tuple(sorted(poly)) for poly in polygons}
    levels = sorted({round(v.z, 6) for v in points})
    rings = {str(z): sum(abs(v.z-z) < 2e-6 for v in points) for z in levels}
    turns = []
    for angle in sorted(set(sum(declared_orbits(case).values(), []))):
        rotation = Matrix.Rotation(math.radians(angle), 4, 'Z')
        mapping = {}
        errors = []
        for i, point in enumerate(points):
            turned = rotation @ point
            j = min(range(len(points)), key=lambda q: (turned-points[q]).length)
            mapping[i] = j
            errors.append((turned-points[j]).length)
        turned = {tuple(sorted(mapping[i] for i in poly)) for poly in polygons}
        passed = len(mapping) == 16 and len(set(mapping.values())) == 16 and max(errors) <= 2e-5 and bool(polygons) and original == turned and len(levels) == 2 and all(n == 8 for n in rings.values())
        turns.append({'angle_deg': angle, 'vertex_permutation': mapping,
            'maximum_vertex_permutation_error_m': max(errors),
            'wood_polygon_count': len(polygons), 'polygon_surface_preserved': original == turned,
            'passed': passed})
    passed = all(turn['passed'] for turn in turns)
    row = {'source': receipt(SOURCE), 'declared_signed_turns': turns, 'original_wood_vertex_count': 16,
        'source_octagonal_rings': rings, 'passed': passed,
        'scope': 'Source wood surface symmetry only; no wrist/anatomy, contact force or future turning motion is certified.'}
    if not passed:
        raise ValueError('Actual source wooden octagon does not prove every permitted orbit symmetry: '+json.dumps(row))
    return row


def frozen_proof_case_applicability(proof, case):
    historical = proof['case_declared_before_fit']
    if historical['sha256'] != FIXED[PROOF_CASE_ARCHIVE] or path(historical['path']) != (ACTION/'case.json').resolve():
        raise ValueError('Frozen proof must retain its actual original case provenance')
    original = json.loads(PROOF_CASE_ARCHIVE.read_bytes())
    differences = []
    def compare(old, current, prefix=''):
        if isinstance(old, dict) and isinstance(current, dict):
            for key in sorted(set(old)|set(current)):
                field = prefix+'/'+key
                if key not in old or key not in current:
                    differences.append({'field': field, 'original_present': key in old,
                        'current_present': key in current, 'original': old.get(key), 'current': current.get(key)})
                else:
                    compare(old[key], current[key], field)
        elif json.dumps(old, sort_keys=True, separators=(',', ':')) != json.dumps(current, sort_keys=True, separators=(',', ':')):
            differences.append({'field': prefix, 'original_present': True, 'current_present': True,
                'original': old, 'current': current})
    compare(original, case)
    permitted = {'/foot_target/allowed_forward_offset_from_distal_toe_m',
                 '/foot_target/preferred_ground_world_m', '/foot_target/calibration',
                 '/foot_target/target_declaration_history', '/foot_target_interpretation',
                 '/tool_orientation_preferences/rigid_axial_roll_from_source_max_deg',
                 '/tool_orientation_preferences/reason', '/initial_forearm_body_clearance',
                 '/working_hold_task_floor_correction', '/preserved', '/allowed_changes'}
    if {row['field'] for row in differences} != permitted:
        raise ValueError('Current case differs from frozen proof beyond exactly declared object-target fields: '+json.dumps(differences))
    original_proof_differences = list(differences)
    differences.clear()
    compare(json.loads(PREVIOUS_TARGET_CASE_ARCHIVE.read_bytes()), case)
    latest_orientation_fields = {'/tool_orientation_preferences/rigid_axial_roll_from_source_max_deg',
                                 '/tool_orientation_preferences/reason', '/initial_forearm_body_clearance',
                                 '/working_hold_task_floor_correction', '/preserved', '/allowed_changes'}
    if {row['field'] for row in differences} != latest_orientation_fields:
        raise ValueError('Case changes beyond declared orientation and stronger containment fields: '+json.dumps(differences))
    orientation_and_clearance_differences = list(differences)
    differences.clear()
    compare(json.loads(PREVIOUS_MECHANICAL_CASE_ARCHIVE.read_bytes()), case)
    prospective_fields = {'/working_hold_task_floor_correction', '/preserved', '/allowed_changes'}
    if {row['field'] for row in differences} != {'/initial_forearm_body_clearance'}|prospective_fields:
        raise ValueError('Case differs beyond declared containment/task correction fields: '+json.dumps(differences))
    clearance_and_task_differences = list(differences)
    differences.clear()
    compare(json.loads(PREVIOUS_CLEARANCE_CASE_ARCHIVE.read_bytes()), case)
    if {row['field'] for row in differences} != prospective_fields:
        raise ValueError('Latest pre-fit case must add only the declared prospective task floor and preservation text: '+json.dumps(differences))
    fields = ('source', 'source_sha256', 'upper_body_guard', 'cylindrical_contact_rule',
              'station_preference')
    identical = {field: json.dumps(original[field], sort_keys=True, separators=(',', ':')) == json.dumps(case[field], sort_keys=True, separators=(',', ':')) for field in fields}
    if not all(identical.values()):
        raise ValueError('Source/contact-domain/guard changed after frozen proof')
    return {'frozen_proof_original_case_provenance': historical,
        'exact_original_case_archive': receipt(PROOF_CASE_ARCHIVE), 'current_case': receipt(ACTION/'case.json'),
        'previous_pre_fit_target_case_archive': receipt(PREVIOUS_TARGET_CASE_ARCHIVE),
        'previous_partial_mechanical_case_archive': receipt(PREVIOUS_MECHANICAL_CASE_ARCHIVE),
        'previous_stronger_clearance_case_archive': receipt(PREVIOUS_CLEARANCE_CASE_ARCHIVE),
        'source_contact_and_guard_fields_serialized_identically': identical,
        'exact_declared_object_target_differences_from_original_proof': original_proof_differences,
        'declared_orientation_and_stronger_clearance_changes_since_target_case': orientation_and_clearance_differences,
        'stronger_clearance_and_prospective_task_changes_since_partial_mechanical_case': clearance_and_task_differences,
        'latest_prospective_task_correction_and_preservation_text_only': differences,
        'applicable_to_current_source_contact_domain': True,
        'scope': 'Frozen proof retains its original case hash. Separately declared object-target preferences, stronger forearm containment refusal and prospective LH tucked-task supination floor correction differ. Source model, object-local grip domain, station range, frozen physical NativeGuard, toe, axes and right offset are identical. Source local octagonal/fist proof does not depend on an elbow task floor or whole-tool rigid placement. Candidate corrected task interval, physical guard, wrist roles and all geometry gates remain separate; original task failures stay explicit. This does not approve a target or candidate.'}


def frozen_external_orbital_proof(case):
    proof = json.loads(SYMMETRY_RECEIPT.read_bytes())
    if proof['schema'] != 'hoplite_r34_original_wood_discrete_grip_orbit_proof/3':
        raise ValueError('Frozen both-hand source orbital proof schema required')
    expected = {'source': SOURCE, 'key': KEY, 'calibration': CAL, 'proof_script': SYMMETRY_SCRIPT}
    for field, file in expected.items():
        if proof[field]['sha256'] != FIXED[file] or path(proof[field]['path']) != file.resolve():
            raise ValueError('Frozen orbital proof provenance mismatch: '+field)
    applicability = frozen_proof_case_applicability(proof, case)
    sealed = proof['guard_policy_receipt']
    if sealed['policy_sha256'] != POLICY_SHA or sealed['source_calibration_sha256'] != CALIBRATION_SHA:
        raise ValueError('Orbital proof changed immutable native guard calibration')
    if proof['geometric_proof_passed'] is not True or proof['finger_count'] != 40:
        raise ValueError('Nonempty frozen source orbital proof must pass')
    allowed = declared_orbits(case)
    slides = case['station_preference']['LH_source_relative_axial_offset_search_m']
    transforms = proof['declared_contact_transform_proofs']
    declared = {('l', turn, slide) for turn in allowed['l'] for slide in slides}
    declared.update({('r', turn, 0) for turn in allowed['r']})
    if len(transforms) != len(declared) or {(q['hand'], q['turn_deg'], q['slide_m']) for q in transforms} != declared:
        raise ValueError('Frozen source orbital proof is missing exact both-hand discrete coverage')
    coverage = {'l': {'turn_degrees': allowed['l'], 'slide_samples_m': slides, 'proof_row_count': len(allowed['l'])*len(slides)},
                'r': {'turn_degrees': allowed['r'], 'slide_samples_m': [0], 'proof_row_count': len(allowed['r']), 'source_station_fixed': True}}
    if proof['explicit_coverage'] != coverage or set(proof['source_fist_proxy_coverage']) != {'l', 'r'}:
        raise ValueError('Frozen signed proof must explicitly cover both original fists and fixed RH station')
    for side in 'lr':
        fist = proof['source_fist_proxy_coverage'][side]
        if not 0 < fist['wood_wrap_proxy_vertex_count'] <= fist['full_hand_finger_dominated_vertex_count']:
            raise ValueError('Empty original full-fist or wood-wrap proof coverage: '+side)
    if any(q['geometric_preservation_passed'] is not True for q in transforms):
        raise ValueError('Frozen declared source contact transform proof did not pass')
    key = json.loads(KEY.read_bytes())
    derived_rows = []
    for row in transforms:
        side, turn, slide = row['hand'], row['turn_deg'], row['slide_m']
        expected = Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix(key['hand_rel'][side])
        if side == 'l':
            expected.translation.z -= slide
        error = prior.error(Matrix(row['complete_derived_hand_G']), expected)
        if any(not math.isfinite(value) for value in error.values()) or error['maximum_matrix_element'] > 2e-5 or error['position_m'] > 2e-5 or error['rotation_deg'] > .02:
            raise ValueError('Frozen proof full grip matrix does not reproduce immutable source derivation')
        if any(not math.isfinite(row[field]) or row[field] >= 2e-6 for field in (
                'wrist_radius_error_m', 'channel_radius_error_m', 'declared_axial_station_error_m',
                'maximum_source_fist_point_pair_distance_error_m', 'orbital_only_wood_distance_invariance_error_m')):
            raise ValueError('Frozen proof source geometry invariant did not pass')
        if not math.isfinite(row['channel_angle_error_deg']) or row['channel_angle_error_deg'] >= .001 or not math.isfinite(row['original_fingers_basis_error_max']) or row['original_fingers_basis_error_max'] >= 2e-6:
            raise ValueError('Frozen proof source channel or fingers changed')
        derived_rows.append({'hand': side, 'turn_deg': turn, 'slide_m': slide, 'independent_complete_derived_G_error': error})
    helper = module('r34_frozen_signed_wood_proof', SYMMETRY_SCRIPT)
    wood_angles = sorted(set(sum(allowed.values(), [])))
    stored_wood = proof['source_wood_octant_symmetries']
    if len(stored_wood) != len(wood_angles) or {row['orbital_angle_deg'] for row in stored_wood} != set(wood_angles) or any(row['passed'] is not True for row in stored_wood):
        raise ValueError('Frozen source wood proof must cover every declared octagonal step')
    native = [helper.verify_wood_octant_symmetry(bpy.data.objects['B3_Shovel'], angle) for angle in wood_angles]
    if any(q['passed'] is not True for q in native):
        raise ValueError('Frozen proof helper failed reopened original wood symmetry')
    return {'receipt': receipt(SYMMETRY_RECEIPT), 'script': receipt(SYMMETRY_SCRIPT),
        'explicit_original_proof_applicability_to_current_case': applicability,
        'source_geometric_proof_passed': True, 'explicit_both_hand_coverage': coverage,
        'source_full_fist_and_wrap_coverage': proof['source_fist_proxy_coverage'],
        'independently_reconstructed_source_contact_proof_rows': derived_rows,
        'independently_recomputed_all_declared_native_wood': native,
        'scope': 'Stationary signed orbital symmetry and source rigid-fist geometry only. Extra combined axial-slide BVH comparisons remain diagnostics; evaluated candidate blended wrist/hand skin and motion are not certified.'}


def declared_complete_contacts(key, cal, params, case, initial):
    """Derive each declared grip orbit without altering the source solver/guard key."""
    allowed_turns = declared_orbits(case)
    turns = {}
    for side, label in (('l', 'LH'), ('r', 'RH')):
        allowed = allowed_turns[side]
        field = 'grip_turn_'+side+'_deg'
        if field not in params or isinstance(params[field], bool):
            raise ValueError('Explicit predeclared source '+label+' orbital turn required')
        turns[side] = float(params[field])
        if not math.isfinite(turns[side]) or turns[side] not in allowed:
            raise ValueError(label+' contact turn must exactly match its case whitelist; no continuous search range')
    if isinstance(params['slide_l'], bool):
        raise ValueError('Declared LH axial slide must be numeric, not a boolean')
    slide = float(params['slide_l'])
    slide_range = case['station_preference']['LH_source_relative_axial_offset_search_m']
    if not math.isfinite(slide) or not slide_range[0] <= slide <= slide_range[1]:
        raise ValueError('LH axial slide must remain inside its predeclared range')
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    tool = bpy.data.objects['B3_Shovel'].matrix_world.copy()
    world = rig.matrix_world
    rows = {}
    for side in 'lr':
        original = Matrix(key['hand_rel'][side])
        legacy = prior.contact_matrix(original, side, slide)
        expected = Matrix.Rotation(math.radians(turns[side]), 4, 'Z') @ original
        if side == 'l':
            expected.translation.z -= slide
        actual = tool.inverted() @ (world @ rig.pose.bones['hand_'+side].matrix)
        contact_error = prior.error(actual, expected)
        expected_legacy_error = prior.error(expected, legacy)
        actual_legacy_error = initial['complete_contacts'][side]
        normal_local = Vector(cal[side]['normal_hand_local'])
        palm_world = ((world @ rig.pose.bones['hand_'+side].matrix).to_3x3() @ normal_local).normalized()
        source_channel = original @ Matrix(cal[side]['channel_hand_local'])
        channel = actual @ Matrix(cal[side]['channel_hand_local'])
        z = Vector((0, 0, 1))
        def channel_angle(matrix):
            return math.degrees(matrix.to_3x3().col[2].normalized().angle(z))
        source_radius = math.hypot(original.translation.x, original.translation.y)
        actual_radius = math.hypot(actual.translation.x, actual.translation.y)
        source_channel_radius = math.hypot(source_channel.translation.x, source_channel.translation.y)
        actual_channel_radius = math.hypot(channel.translation.x, channel.translation.y)
        expected_station = original.translation.z-(slide if side == 'l' else 0)
        anatomy_palm_up = initial['arms'][side]['anatomy'].get('palm_up')
        role = 'underhand' if side == 'l' else 'overhand'
        role_pass = (palm_world.z > 1e-6 and anatomy_palm_up is not None and anatomy_palm_up > 1e-6) if side == 'l' else (palm_world.z < -1e-6 and anatomy_palm_up is not None and anatomy_palm_up < -1e-6)
        invariants = {'wrist_radial_distance_error_m': abs(actual_radius-source_radius),
            'calibrated_channel_radial_distance_error_m': abs(actual_channel_radius-source_channel_radius),
            'wrist_axial_station_error_m': abs(actual.translation.z-expected_station),
            'calibrated_channel_station_error_m': abs(channel.translation.z-(source_channel.translation.z-(slide if side == 'l' else 0))),
            'source_channel_to_shaft_angle_error_deg': abs(channel_angle(channel)-channel_angle(source_channel))}
        invariant_pass = all(v <= (.02 if n.endswith('_deg') else 2e-5) for n, v in invariants.items())
        legacy_match = all(abs(actual_legacy_error[name]-expected_legacy_error[name]) <= limit for name, limit in (
            ('position_m', 2e-5), ('rotation_deg', .02), ('maximum_matrix_element', 2e-5)))
        passed = contact_error['maximum_matrix_element'] <= 2e-5 and contact_error['position_m'] <= 2e-5 and contact_error['rotation_deg'] <= .02 and invariant_pass and role_pass and legacy_match
        rows[side] = {'declared_orbital_turn_deg': turns[side],
            'declared_source_relative_axial_slide_m': slide if side == 'l' else 0,
            'derived_expected_full_contact': [vec(row) for row in expected],
            'actual_full_contact': [vec(row) for row in actual], 'derived_full_contact_error': contact_error,
            'expected_legacy_original_full_matrix_difference': expected_legacy_error,
            'reported_legacy_original_full_matrix_difference': actual_legacy_error,
            'legacy_difference_matches_declared_transform': legacy_match,
            'source_wrist_radial_distance_m': source_radius, 'actual_wrist_radial_distance_m': actual_radius,
            'source_calibrated_channel_to_shaft_angle_deg': channel_angle(source_channel),
            'actual_calibrated_channel_to_shaft_angle_deg': channel_angle(channel),
            'source_geometry_invariants': invariants, 'source_geometry_invariants_passed': invariant_pass,
            'role': role, 'calibrated_palm_normal_world': vec(palm_world),
            'original_anatomical_palm_up': anatomy_palm_up, 'required_role_preserved': role_pass,
            'passed': passed}
    expected_changes = []
    remaining = []
    allowed_names = {'original_complete_contact_position_m': 'position_m',
                     'original_complete_contact_rotation_deg': 'rotation_deg'}
    for failure in initial['failures']:
        metric = allowed_names.get(failure['check'])
        side = failure.get('selection')
        expected_change = side in rows and turns[side] != 0 and metric is not None and rows[side]['passed']
        if expected_change:
            actual_value = failure['value']['value']
            expected_value = rows[side]['expected_legacy_original_full_matrix_difference'][metric]
            limit = 2e-5 if metric == 'position_m' else .02
            expected_change = math.isfinite(actual_value) and abs(actual_value-expected_value) <= limit
        if expected_change:
            expected_changes.append({'original_failure_retained': failure,
                'side': side,
                'reason': 'Precisely matches this side\'s declared discrete whole-source grip orbit; separately derived full matrix passed. Immutable source key/calibration was not replaced.'})
        else:
            remaining.append(failure)
    return {'immutable_source_key': receipt(KEY), 'rule': case['cylindrical_contact_rule'],
        'contacts': rows, 'passed': all(row['passed'] for row in rows.values()),
        'expected_legacy_declared_contact_differences': expected_changes,
        'all_other_original_failures': remaining,
        'original_checks_passed_apart_from_named_declared_contact_changes': not remaining,
        'scope': 'Only specifically matching legacy full-contact position/rotation differences for each independently passing declared grip are named expected changes. Every other original failure refuses. All source solver and stricter guard calibration remain unchanged.'}


def source_target_calibration(case, comparison):
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    world = rig.matrix_world
    # The frozen rectangle uses the native pelvis transverse axis, not the
    # stricter guard's independently calibrated shoulder/torso neutral frame.
    rest_left = (rig.data.bones['thigh_l'].head_local-rig.data.bones['thigh_r'].head_local).normalized()
    native_rest_transverse = rig.data.bones['pelvis'].matrix_local.to_3x3().col[0].normalized()
    if abs(native_rest_transverse.dot(rest_left)) <= .5:
        raise ValueError('Named rest hips do not resolve native pelvis transverse-axis sign')
    sign = 1 if native_rest_transverse.dot(rest_left) > 0 else -1
    left = (world @ rig.pose.bones['pelvis'].matrix).to_3x3().col[0] * sign
    left.z = 0
    left.normalize()
    right = -left
    front = Vector((0, 0, 1)).cross(right).normalized()
    target = case['foot_target']
    if target['toe_reference_kind'] != 'Protected p14 native ball_leaf_l bone tail, not a boot mesh vertex':
        raise ValueError('Frozen skeletal toe reference kind required')
    toe = Vector(target['left_distal_toe_world_m'])
    if 'ball_leaf_l' not in rig.pose.bones:
        raise ValueError('Required protected skeletal toe reference missing')
    leaf_tail = world @ rig.pose.bones['ball_leaf_l'].tail
    boot = left_surface('Male_Peasant_Feet')
    witness = min(boot['verts'], key=lambda q: (q-toe).length)
    pelvis = world @ rig.pose.bones['pelvis'].matrix
    comparison_pelvis = Matrix(comparison['poses']['p14']['body_world']['pelvis'])
    right_range = target['allowed_right_offset_from_distal_toe_m']
    front_range = target['allowed_forward_offset_from_distal_toe_m']
    for label, bounds in (('right', right_range), ('forward', front_range)):
        if len(bounds) != 2 or any(not math.isfinite(q) for q in bounds) or bounds[0] >= bounds[1]:
            raise ValueError('Finite increasing predeclared foot-target range required: '+label)
    preferred_right = sum(right_range)/2
    preferred_front = sum(front_range)/2
    preferred = toe+right*preferred_right+front*preferred_front
    preferred.z = 0
    errors = {'anatomical_right_axis_error': (right-Vector(target['anatomical_right_world'])).length,
              'anatomical_forward_axis_error': (front-Vector(target['anatomical_forward_world'])).length,
              'declared_toe_native_leaf_tail_error_m': (leaf_tail-toe).length,
              'case_preferred_ground_rectangle_center_error_m': (preferred-Vector(target['preferred_ground_world_m'])).length,
              'source_comparison_pelvis_matrix_error': prior.error(pelvis, comparison_pelvis)['maximum_matrix_element']}
    if any(not math.isfinite(q) or q > 2e-5 for q in errors.values()):
        raise ValueError('Frozen foot target does not reproduce source geometry: '+json.dumps(errors))
    if comparison['source']['sha256'] != FIXED[SOURCE]:
        raise ValueError('Source-comparison provenance mismatch')
    return {'derived_source_right_world': vec(right), 'derived_source_forward_world': vec(front),
            'source_native_skeletal_toe_tail_witness_world_m': vec(leaf_tail),
            'preferred_ground_rectangle_center': {'world_m': vec(preferred),
                'anatomical_right_offset_m': preferred_right, 'anatomical_forward_offset_m': preferred_front,
                'case_declared_world_m': target['preferred_ground_world_m']},
            'source_skeletal_toe_nearest_actual_left_boot_vertex': {'world_m': vec(witness),
                'distance_to_skeletal_reference_m': (witness-toe).length},
            'source_boot_selection': boot['selection'],
            'frozen_source_calibration_errors': errors,
            'scope': 'Axes derive from native original posed pelvis transverse column with named rest hips confirming its anatomical-left sign, matching the frozen pelvic target frame rather than the guard shoulder neutral frame. Frozen toe is witnessed on original native ball_leaf_l tail, never recalibrated on the candidate. Evaluated boot skin is measured separately and is not assumed coincident with this skeletal landmark.'}


def strict_check(guard, rig):
    try:
        result = guard.check(rig)
    except ValueError as ex:
        if not hasattr(ex, 'report'):
            raise
        result = ex.report
    if result['historical_exact_source_exception']:
        raise ValueError('Historical-source exception forbidden for candidate/rejected check')
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('scene', 'params', 'scene-sha', 'params-sha', 'case-sha', 'out'):
        ap.add_argument('--'+name, required=True)
    ap.add_argument('--case', default=str(ACTION/'case.json'))
    ap.add_argument('--comparison', default=str(ACTION/'out/source_comparison.json'))
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    files = {name: path(getattr(args, name)) for name in ('scene', 'params', 'case', 'comparison', 'out')}
    if files['case'] != (ACTION/'case.json').resolve() or files['comparison'] != (ACTION/'out/source_comparison.json').resolve():
        raise ValueError('Frozen canonical R34 case/source comparison only; no alternate target policy')
    if files['out'].exists() or not files['out'].is_relative_to(ACTION/'out'):
        raise ValueError('Fresh ignored R34 output only')
    if any(not files[name].is_relative_to(ACTION) for name in files if name != 'out'):
        raise ValueError('Inspect only owned R34 inputs')
    pinned = {file: sha(file) for file in set([*FIXED, Path(__file__).resolve(), *[f for n, f in files.items() if n != 'out']])}
    for file, digest in FIXED.items():
        if pinned[file] != digest:
            raise ValueError('Protected source/helper changed: '+file.name)
    for name in ('scene', 'params', 'case'):
        if pinned[files[name]] != getattr(args, name+'_sha').lower():
            raise ValueError('Predeclared input hash mismatch: '+name)
    case = json.loads(files['case'].read_bytes())
    key = json.loads(KEY.read_bytes())
    cal = json.loads(CAL.read_bytes())
    params_raw = json.loads(files['params'].read_bytes())
    params = params_raw.get('params', params_raw)
    slide = float(params['slide_l'])
    slide_bounds = case['station_preference']['LH_source_relative_axial_offset_search_m']
    if not math.isfinite(slide) or not slide_bounds[0] <= slide <= slide_bounds[1]:
        raise ValueError('Source-relative LH station change must be explicit and authorized')
    guard_module = module('r34_frozen_upper_body_guard', GUARD)
    source = prior.shared.isolated_snapshot(SOURCE, True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    bpy.context.view_layer.update()
    source_roll = axial_roll(bpy.data.objects['B3_Shovel'].matrix_world)
    source_tool_rotation = bpy.data.objects['B3_Shovel'].matrix_world.to_3x3()
    source_tool_gram = source_tool_rotation.transposed() @ source_tool_rotation
    source_tool_det = source_tool_rotation.determinant()
    guard = guard_module.NativeGuard(bpy.data.objects['Shared_Humanoid_CC0_Rig'], key)
    policy = guard.policy_receipt()
    if policy['policy_sha256'] != POLICY_SHA or policy['source_calibration_sha256'] != CALIBRATION_SHA:
        raise ValueError('Frozen stricter policy/source calibration mismatch')
    source_strict = guard.audit(bpy.data.objects['Shared_Humanoid_CC0_Rig'])
    historical = guard.audit(bpy.data.objects['Shared_Humanoid_CC0_Rig'], allow_exact_historical_source=True)
    if not historical['passed'] or not historical['historical_exact_source_exception']:
        raise ValueError('Protected exact historical source audit did not reproduce')
    original_bindings = deformation_bindings()
    original_equipment_bindings = deformation_bindings(('B3_Shovel', 'Byzantine_Left_Forearm_Shield'))
    orbit_symmetry = original_wood_orbital_symmetry(case)
    external_orbit = frozen_external_orbital_proof(case)
    source_target = source_target_calibration(case, json.loads(files['comparison'].read_bytes()))
    source_forearms = source_forearm_clearance(case)
    corrected_task_calibration = initialize_corrected_working_task(case, key)
    bpy.ops.wm.open_mainfile(filepath=str(REJECTED))
    bpy.context.view_layer.update()
    rejected = strict_check(guard, bpy.data.objects['Shared_Humanoid_CC0_Rig'])
    if rejected['passed'] or not rejected['failures']:
        raise ValueError('Rejected R33 failed to reproduce stricter-guard RED')
    initial = prior.inspect_pose(files['scene'], files['params'], source, key, cal, 'R34_initial_ONLY')
    contacts = declared_complete_contacts(key, cal, params, case, initial)
    corrected_task = corrected_working_task_measurement(case, corrected_task_calibration, initial)
    candidate = strict_check(guard, bpy.data.objects['Shared_Humanoid_CC0_Rig'])
    strict_pass = candidate['passed'] and candidate['strict_candidate_passed']
    bindings = compare_bindings(original_bindings)
    equipment = equipment_binding_check(original_equipment_bindings, source_tool_gram, source_tool_det)
    shaft = wood.shaft_body_geometry(cal)
    blade = blade_surface()
    target = target_geometry(blade, case, source_roll)
    blade_leg = blade_leg_geometry(blade)
    forearms = candidate_forearm_clearance(case, source_forearms)
    failures = []
    def require(condition, name, value=None):
        if not condition:
            failures.append({'check': name, 'value': value})
    def clear_triangle(row, name):
        for field in ('crossing', 'coplanar_overlap', 'touching', 'degenerate'):
            require(row['narrow_phase'][field] == 0, name+'_'+field, row['narrow_phase'][field])
    require(contacts['passed'], 'independent_declared_complete_grips', contacts)
    require(corrected_task['passed'], 'source_initialized_corrected_working_task_intervals', corrected_task)
    require(initial['shield_mount_error']['maximum_matrix_element'] <= 2e-5,
            'original_full_backshield_mount_matrix_elements', initial['shield_mount_error'])
    require(equipment['passed'], 'rigid_original_tool_and_equipment_bindings', equipment)
    for side, row in forearms['source_identity_comparisons'].items():
        require(not row['new_inside_centerline_sample_ids'], 'zero_new_enclosed_forearm_centerline_ids_'+side, row['new_inside_centerline_sample_ids'])
        require(not row['new_inside_forearm_skin_vertex_ids'], 'zero_new_enclosed_forearm_skin_vertex_ids_'+side, row['new_inside_forearm_skin_vertex_ids'])
    for pair in ('r_cuirass', 'r_shield', 'l_shield'):
        clear_triangle(initial['actual_mesh_pairs'][pair], 'strict_original_combined_skin_sleeve_'+pair)
    clear_triangle(shaft['shaft_cuirass_actual_triangle_test'], 'actual_wood_cuirass')
    require(shaft['closed_hull_inside_sample_count'] == 0, 'conservative_whole_wood_cuirass_nesting', shaft['closed_hull_inside_sample_count'])
    for label, pair in blade_leg['pairs'].items():
        clear_triangle(pair['actual_triangle_test'], 'actual_blade_'+label)
        clear_triangle(pair['conservative_blade_left_hull_triangle_test'], 'conservative_blade_'+label+'_hull')
        for field in ('blade_samples_inside_left_hull', 'left_samples_inside_blade_hull'):
            require(pair[field]['inside_sample_count'] == 0, label+'_'+field, pair[field]['inside_sample_count'])
    require(target['shaft_axis_ground_ray']['inside_declared_rectangle'], 'shaft_ray_inside_frozen_foot_rectangle', target['shaft_axis_ground_ray'])
    require(target['actual_cutting_edge_midpoint_ground_ray']['inside_declared_rectangle'], 'actual_cutting_edge_midpoint_inside_frozen_foot_rectangle', target['actual_cutting_edge_midpoint_ground_ray'])
    require(target['rigid_roll_within_case_max'], 'source_relative_rigid_tool_roll', target['rigid_axial_roll_from_source_deg'])
    require(target['actual_blade_clear_of_ground'], 'initial_blade_not_buried', target['actual_blade_world_z_bounds_m'])
    require(target['nominal_initial_tip_world_m'][2] > 0, 'initial_tip_hover_above_ground', target['nominal_initial_tip_world_m'])
    require(target['native_skeletal_toe_reference']['error_to_frozen_source_reference_m'] <= 2e-5,
            'source_native_skeletal_toe_tail_preserved', target['native_skeletal_toe_reference'])
    require(bindings['passed'], 'source_mesh_deformation_bindings_and_local_transforms', bindings)
    near = shaft['minimum_working_octagon_surface_gap_m'] <= case['review_targets']['haft_near_working_torso_surface_max_m']+2e-5
    # Near-body/pitch/hover ranges are reported as authoring preferences, while
    # stricter anatomy, downward near-foot aim and actual clearance are refusals.
    task_classification = prospective_task_failure_classification(case, contacts, corrected_task, strict_pass, failures)
    original_pass = task_classification['unchanged_original_checks_passed_apart_from_named_declared_changes'] and contacts['passed']
    passed = original_pass and strict_pass and not failures
    for file, digest in pinned.items():
        if sha(file) != digest:
            raise ValueError('Pinned input/helper changed during inspection: '+file.name)
    report = {'schema': 'hoplite_r34_one_initial_reopened_checks/3',
        'scope': 'ONE saved initial static pose only. No destination, interpolation, motion, force, full action, export/install or author approval.',
        'scene': receipt(files['scene']), 'params': receipt(files['params']), 'case': receipt(files['case']),
        'source': receipt(SOURCE), 'key': receipt(KEY), 'source_comparison': receipt(files['comparison']),
        'script': receipt(Path(__file__).resolve()), 'helpers': [receipt(file) for file in FIXED if file not in (SOURCE, KEY, REJECTED, ACTION/'case.json', files['comparison'])],
        'metadata_portability': {'portable_historical_forearm_receipt': receipt(PORTABLE_FOREARM_RECEIPT),
            'historical_raw_receipt': {'path': HISTORICAL_FOREARM_RECEIPT.relative_to(REPO).as_posix(), 'sha256': HISTORICAL_FOREARM_SHA},
            'scope': 'Four repository-root pin-path dictionary keys normalized; no numerical measurement, verdict, case, pose or physical rule changed. Source and candidate geometry are independently remeasured below.'},
        'new_guard_frozen_policy_and_calibration': policy,
        'source_stricter_wrist_audit_separate_from_original_calibration': source_strict,
        'exact_source_historical_exception_separately_labeled': historical,
        'rejected_R33': {'scene': receipt(REJECTED), 'strict_guard': rejected, 'expected_RED_confirmed': not rejected['passed']},
        'original_source_foot_target_calibration': source_target,
        'failed_skin_coincidence_check_regression': {
            'failed_inspector_checkpoint': receipt(ACTION/'out/inspect_initial_failed_skin_witness.py'),
            'native_source_and_candidate_diagnostic': receipt(ACTION/'out/toe_reference_diagnostic.json'),
            'original_source_reproduced_RED': json.loads((ACTION/'out/toe_reference_diagnostic.json').read_bytes())['reference_skin_witness_failure_reproduced_on_untouched_source'],
            'correction': 'Fixed native ball_leaf_l tail remains the skeletal target reference. Actual boot skin distance is separately reported; no target coordinate, rectangle, guard or anatomy bound changed.'},
        'initial_original_source_checks': initial, 'initial_new_strict_guard': candidate,
        'source_actual_declared_wood_orbital_symmetry_proof': orbit_symmetry,
        'frozen_external_signed_orbital_proof': external_orbit,
        'independent_declared_complete_contact_rule': contacts,
        'source_initialized_corrected_working_task_intervals': corrected_task,
        'explicit_prospective_task_failure_classification': task_classification,
        'mesh_local_transform_and_deformation_binding_preservation': bindings,
        'rigid_tool_and_equipment_binding_preservation': equipment,
        'actual_wooden_shaft_geometry': shaft, 'actual_blade_target': target,
        'actual_blade_left_boot_leg_geometry': blade_leg,
        'source_identity_forearm_body_clearance': forearms,
        'review_preferences': {'near_body_haft_preference_met': near,
            'downward_pitch_preference_met': target['downward_pitch_preference_met'],
            'initial_tip_hover_preference_met': target['nominal_initial_tip_hover_preference_met']},
        'all_raw_original_checks_passed_without_declared_changes': initial['mechanical_pose_checks_passed'],
        'original_R26_task_intervals_passed_without_correction': task_classification['original_R26_task_intervals_passed'],
        'original_R26_task_interval_failures_retained': task_classification['original_R26_task_interval_failures_retained'],
        'unchanged_original_checks_passed_with_explicit_declared_grip_and_prospective_task_rules': original_pass,
        'new_stricter_guard_passed': strict_pass,
        'additional_geometry_failures': failures, 'one_initial_native_checks_passed': passed,
        'limitations': [
            'New guard is conservative task protection, not clinical anatomy or visual approval. Historical source-only exception is never used for the candidate.',
            'Each closed-fist turn must exactly match the pinned case octagonal-step whitelist around source wood localZ, independently proven on its actual surface. Each exact source-derived full matrix and all original fingers remain enforced; RH axial station stays fixed and no turn animation is certified.',
            'Original R26 tucked-LH task intervals remain separately labeled, including RED when LH supination falls below30. Only that finite precisely matching lower-floor failure can be an expected prospective difference after the source-initialized corrected interval and every frozen physical/contact/structural/mesh/containment refusal passes. No physical guard, old solver or original key is widened or replaced.',
            'Original distal arm selectors omit proximal65percent upperarm and intended garment joins; inherited left skin identities remain explicitly reported by unchanged R31 checks.',
            'Dominant>.75left-weight boot/leg selection excludes mixed-weight boundary triangles; counts and original surface boundaries are reported. Convex envelopes are conservative and may reject actual concavities.',
            'Blade/boot/leg actual triangle intersections and conservative convex envelope intersections plus nesting are separate. Sampled distances do not establish universal collision freedom.',
            'Shaft geometry is actual wooden octagon with actual surface intersections and conservative cuirass nesting samples; garment concavity/contact forces are not certified.',
            'Both33sample native forearm chains and nonempty immutable-source lowerarm>.5 skin IDs must have zero NEW enclosure under the stronger conservative cuirass-hull rule. It may reject real garment concavities; source sleeve contacts remain separately reported and full posture still needs pixel review.',
            'Foot aim uses actual edge midpoint and shaft ray separately. Edge endpoint spread/vertical footprint are reported, not constrained to fit inside the narrow rectangle.',
            'One reopened saved pose only; no safe motion or future hand-slide path follows from it. Native production pixels and author verdict remain separate.'
        ], 'scene_saved': False, 'author_approved': False, 'installed': False}
    files['out'].parent.mkdir(parents=True, exist_ok=True)
    files['out'].write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    print('R34_INITIAL_REOPENED', json.dumps({'output': receipt(files['out']), 'passed': passed,
        'unchanged_original_pass_with_named_declared_grip_and_prospective_task_rules': original_pass,
        'original_R26_task_interval_pass_without_correction': task_classification['original_R26_task_intervals_passed'],
        'expected_prospective_LH_task_floor_differences': task_classification['expected_prospective_LH_task_floor_differences'],
        'remaining_original_failures': task_classification['remaining_original_failures'],
        'new_stricter_guard_pass': strict_pass,
        'R33_RED': not rejected['passed'], 'additional_failures': failures,
        'original_failures': initial['failures'], 'new_guard_failures': candidate['failures'],
        'new_enclosed_forearm_identity_counts': {side: {'centerline': len(row['new_inside_centerline_sample_ids']), 'skin': len(row['new_inside_forearm_skin_vertex_ids'])} for side, row in forearms['source_identity_comparisons'].items()},
        'shaft_ray': target['shaft_axis_ground_ray'],
        'actual_edge_midpoint': target['actual_cutting_edge_midpoint_ground_ray']}), flush=True)
    if not passed:
        raise ValueError('Saved initial source/strictguard/target/geometry refusal; report retained')


if __name__ == '__main__':
    main()
