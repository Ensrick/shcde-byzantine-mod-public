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
POLICY_SHA = '280e04bdc83c9469c6e0483e8db3da8043357dcbc88d7726f71b43d0bf7ec4f2'
CALIBRATION_SHA = '0b034c5939d5c51ea075a467566d3ee14d1f622a982767f64bd921dd4ebad46f'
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
    ACTION / 'case.json': '2cf7537e1edc4d2efcb22404dfabac557bf57df614e5bf9fed5ae3c52baacb36',
    ACTION / 'out/source_comparison.json': '2f627b4155f61ae7003c768105e73cef7b230d67e5e0f0c7c7e40e9681f11d68',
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
            'declared_distal_toe_nearest_actual_left_boot_vertex': {'world_m': vec(witness), 'error_m': (witness-toe).length},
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


def source_target_calibration(case, comparison):
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    world = rig.matrix_world
    rest_left = (rig.data.bones['upperarm_l'].head_local-rig.data.bones['upperarm_r'].head_local).normalized()
    relative = (world @ rig.pose.bones['pelvis'].matrix).to_3x3().normalized() @ rig.data.bones['pelvis'].matrix_local.to_3x3().normalized().inverted()
    left = relative @ rest_left
    left.z = 0
    left.normalize()
    right = -left
    front = Vector((0, 0, 1)).cross(right).normalized()
    target = case['foot_target']
    toe = Vector(target['left_distal_toe_world_m'])
    boot = left_surface('Male_Peasant_Feet')
    witness = min(boot['verts'], key=lambda q: (q-toe).length)
    pelvis = world @ rig.pose.bones['pelvis'].matrix
    comparison_pelvis = Matrix(comparison['poses']['p14']['body_world']['pelvis'])
    errors = {'anatomical_right_axis_error': (right-Vector(target['anatomical_right_world'])).length,
              'anatomical_forward_axis_error': (front-Vector(target['anatomical_forward_world'])).length,
              'declared_toe_nearest_actual_boot_vertex_error_m': (witness-toe).length,
              'source_comparison_pelvis_matrix_error': prior.error(pelvis, comparison_pelvis)['maximum_matrix_element']}
    if any(not math.isfinite(q) or q > 2e-5 for q in errors.values()):
        raise ValueError('Frozen foot target does not reproduce source geometry: '+json.dumps(errors))
    if comparison['source']['sha256'] != FIXED[SOURCE]:
        raise ValueError('Source-comparison provenance mismatch')
    return {'derived_source_right_world': vec(right), 'derived_source_forward_world': vec(front),
            'source_actual_distal_toe_vertex_witness_world_m': vec(witness), 'source_boot_selection': boot['selection'],
            'frozen_source_calibration_errors': errors,
            'scope': 'Axes independently derive from native rest shoulder naming and original posed pelvis. Frozen toe is witnessed on actual evaluated left boot; it is not recalibrated on the candidate.'}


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
    source_target = source_target_calibration(case, json.loads(files['comparison'].read_bytes()))
    bpy.ops.wm.open_mainfile(filepath=str(REJECTED))
    bpy.context.view_layer.update()
    rejected = strict_check(guard, bpy.data.objects['Shared_Humanoid_CC0_Rig'])
    if rejected['passed'] or not rejected['failures']:
        raise ValueError('Rejected R33 failed to reproduce stricter-guard RED')
    initial = prior.inspect_pose(files['scene'], files['params'], source, key, cal, 'R34_initial_ONLY')
    candidate = strict_check(guard, bpy.data.objects['Shared_Humanoid_CC0_Rig'])
    bindings = compare_bindings(original_bindings)
    equipment = equipment_binding_check(original_equipment_bindings, source_tool_gram, source_tool_det)
    shaft = wood.shaft_body_geometry(cal)
    blade = blade_surface()
    target = target_geometry(blade, case, source_roll)
    blade_leg = blade_leg_geometry(blade)
    failures = []
    def require(condition, name, value=None):
        if not condition:
            failures.append({'check': name, 'value': value})
    def clear_triangle(row, name):
        for field in ('crossing', 'coplanar_overlap', 'touching', 'degenerate'):
            require(row['narrow_phase'][field] == 0, name+'_'+field, row['narrow_phase'][field])
    for side in 'lr':
        require(initial['complete_contacts'][side]['maximum_matrix_element'] <= 2e-5,
                'original_full_contact_matrix_elements_'+side, initial['complete_contacts'][side])
    require(initial['shield_mount_error']['maximum_matrix_element'] <= 2e-5,
            'original_full_backshield_mount_matrix_elements', initial['shield_mount_error'])
    require(equipment['passed'], 'rigid_original_tool_and_equipment_bindings', equipment)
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
    require(target['declared_distal_toe_nearest_actual_left_boot_vertex']['error_m'] <= 2e-5, 'source_distal_toe_geometry_preserved', target['declared_distal_toe_nearest_actual_left_boot_vertex'])
    require(bindings['passed'], 'source_mesh_deformation_bindings_and_local_transforms', bindings)
    near = shaft['minimum_working_octagon_surface_gap_m'] <= case['review_targets']['haft_near_working_torso_surface_max_m']+2e-5
    # Near-body/pitch/hover ranges are reported as authoring preferences, while
    # stricter anatomy, downward near-foot aim and actual clearance are refusals.
    original_pass = initial['mechanical_pose_checks_passed']
    strict_pass = candidate['passed'] and candidate['strict_candidate_passed']
    passed = original_pass and strict_pass and not failures
    for file, digest in pinned.items():
        if sha(file) != digest:
            raise ValueError('Pinned input/helper changed during inspection: '+file.name)
    report = {'schema': 'hoplite_r34_one_initial_reopened_checks/1',
        'scope': 'ONE saved initial static pose only. No destination, interpolation, motion, force, full action, export/install or author approval.',
        'scene': receipt(files['scene']), 'params': receipt(files['params']), 'case': receipt(files['case']),
        'source': receipt(SOURCE), 'key': receipt(KEY), 'source_comparison': receipt(files['comparison']),
        'script': receipt(Path(__file__).resolve()), 'helpers': [receipt(file) for file in FIXED if file not in (SOURCE, KEY, REJECTED, ACTION/'case.json', files['comparison'])],
        'new_guard_frozen_policy_and_calibration': policy,
        'source_stricter_wrist_audit_separate_from_original_calibration': source_strict,
        'exact_source_historical_exception_separately_labeled': historical,
        'rejected_R33': {'scene': receipt(REJECTED), 'strict_guard': rejected, 'expected_RED_confirmed': not rejected['passed']},
        'original_source_foot_target_calibration': source_target,
        'initial_original_source_checks': initial, 'initial_new_strict_guard': candidate,
        'mesh_local_transform_and_deformation_binding_preservation': bindings,
        'rigid_tool_and_equipment_binding_preservation': equipment,
        'actual_wooden_shaft_geometry': shaft, 'actual_blade_target': target,
        'actual_blade_left_boot_leg_geometry': blade_leg,
        'review_preferences': {'near_body_haft_preference_met': near,
            'downward_pitch_preference_met': target['downward_pitch_preference_met'],
            'initial_tip_hover_preference_met': target['nominal_initial_tip_hover_preference_met']},
        'original_source_checks_passed': original_pass, 'new_stricter_guard_passed': strict_pass,
        'additional_geometry_failures': failures, 'one_initial_native_checks_passed': passed,
        'limitations': [
            'New guard is conservative task protection, not clinical anatomy or visual approval. Historical source-only exception is never used for the candidate.',
            'Original distal arm selectors omit proximal65percent upperarm and intended garment joins; inherited left skin identities remain explicitly reported by unchanged R31 checks.',
            'Dominant>.75left-weight boot/leg selection excludes mixed-weight boundary triangles; counts and original surface boundaries are reported. Convex envelopes are conservative and may reject actual concavities.',
            'Blade/boot/leg actual triangle intersections and conservative convex envelope intersections plus nesting are separate. Sampled distances do not establish universal collision freedom.',
            'Shaft geometry is actual wooden octagon with actual surface intersections and conservative cuirass nesting samples; garment concavity/contact forces are not certified.',
            'Foot aim uses actual edge midpoint and shaft ray separately. Edge endpoint spread/vertical footprint are reported, not constrained to fit inside the narrow rectangle.',
            'One reopened saved pose only; no safe motion or future hand-slide path follows from it. Native production pixels and author verdict remain separate.'
        ], 'scene_saved': False, 'author_approved': False, 'installed': False}
    files['out'].parent.mkdir(parents=True, exist_ok=True)
    files['out'].write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    print('R34_INITIAL_REOPENED', json.dumps({'output': receipt(files['out']), 'passed': passed,
        'original_source_pass': original_pass, 'new_stricter_guard_pass': strict_pass,
        'R33_RED': not rejected['passed'], 'additional_failures': failures,
        'original_failures': initial['failures'], 'new_guard_failures': candidate['failures'],
        'shaft_ray': target['shaft_axis_ground_ray'],
        'actual_edge_midpoint': target['actual_cutting_edge_midpoint_ground_ray']}), flush=True)
    if not passed:
        raise ValueError('Saved initial source/strictguard/target/geometry refusal; report retained')


if __name__ == '__main__':
    main()
