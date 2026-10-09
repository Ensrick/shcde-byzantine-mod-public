"""Read-only TWO saved X poses: material, original identity and surface witnesses."""
import hashlib
import importlib.util
import json
import math
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector

H = Path(__file__).resolve().parent.parent
ROOT = H.parents[3]
SOURCE = H.parent / 'dig_r20/out/key/p14.blend'
KEY = ROOT / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
CANDIDATE = H / 'out/hoplite_natural_arms_r38_x.blend'
HELPER = H / 'inspect_motion_stow_reference.py'
CASE = H.parent / 'dig_reset_r34/case.json'
OUT = H / 'out/classify_x_left_coat.json'
PINS = {
    SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
    KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
    CANDIDATE: '4ac5b314608cfe0baf2ae45f33652dad5639364996a3716c0715003ae3a6e604',
    HELPER: '5a7f506111ee3ff7f187511d3cd97bc2188cd8e63836400208a4d261fd537ef6',
    CASE: '012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61',
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def vec(p):
    return [float(v) for v in p]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def winding(p, coat):
    """Float64 solid-angle diagnostic; open surfaces do not define signed solids."""
    total = 0.0
    for tri in coat['faces']:
        a, b, c = [tuple(float(coat['verts'][i][k]-p[k]) for k in range(3)) for i in tri]
        na, nb, nc = [math.sqrt(dot(x, x)) for x in (a, b, c)]
        total += 2*math.atan2(dot(a, cross(b, c)), na*nb*nc+dot(a,b)*nc+dot(b,c)*na+dot(c,a)*nb)
    return total/(4*math.pi)


def raw_weights(name, ids):
    obj = bpy.data.objects[name]
    names = {g.index: g.name for g in obj.vertex_groups}
    return {str(i): {names[g.group]: float(g.weight) for g in obj.data.vertices[i].groups if g.weight > 1e-4}
            for i in sorted(ids)}


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if k != 'image_path'}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


if OUT.exists() or any(sha(p) != value for p, value in PINS.items()):
    raise ValueError('Fresh output and exact original/X/helper receipts required')
spec = importlib.util.spec_from_file_location('_x_two_pose_readonly_inspector', HELPER)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
rig = bpy.data.objects[m.g.RIG_NAME]
guard = m.BothBindHingeGuard(rig, json.loads(KEY.read_bytes()))
case = json.loads(CASE.read_bytes())
source_assets = m.c.capture_assets()
source_enclosure = m.inspection.source_forearm_clearance(case)
source_guard = guard.audit(rig)
NAMES = ('Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_L')
source_contact = {n: m.crossing_material_witnesses(n, 'Byzantine_Quilted_Cuirass', rig, 'l') for n in NAMES}
source_meta = {n: m.material_metadata(n) for n in NAMES}
source_cross_ids = {n: {r['arm_loop_triangle'] for r in source_contact[n]['all_actual_triangle_ids']} for n in NAMES}
source_faces = {n: {row['evaluated_loop_triangle_index']: row for row in source_meta[n]['faces'].values()} for n in NAMES}
source_forearm_ids = source_enclosure['snapshot']['immutable_source_skin_selector']['source_vertex_ids']['l']
source_weights = raw_weights(NAMES[0], source_forearm_ids)
source_points = {i: source_meta[NAMES[0]]['points'][i] for i in source_forearm_ids}
source_topology = m.inspection.boundary(m.c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig))
baseline = {'actual_coat_surface_topology': source_topology,
            'crossings': {n: {'crossing_pairs': r['crossing_pairs'], 'material_pair_counts': r['material_pair_counts'],
                'crossed_original_arm_loop_triangle_ids': sorted(source_cross_ids[n]),
                'eight_actual_world_witnesses': clean(r['world_witnesses'])} for n, r in source_contact.items()},
            'forearm_original_selected_vertex_count': len(source_forearm_ids),
            'source_inside_original_forearm_ids': source_enclosure['snapshot']['sides']['l']['immutable_source_selected_forearm_skin']['inside_vertex_ids'],
            'source_inside_centerline_ids': source_enclosure['snapshot']['sides']['l']['inside_centerline_sample_ids'],
            'historical_strict_source_guard_passed': source_guard['passed'],
            'historical_strict_source_guard_failures': source_guard['failures']}
bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
rig, scene = bpy.data.objects[m.g.RIG_NAME], bpy.context.scene
rows = []
for f in (100, 142):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    audited = guard.audit(rig)
    coat = m.c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
    topology = m.inspection.boundary(coat)
    planes, hull, closure = m.inspection.closed_convex_surface(coat)
    enclosure = m.inspection.candidate_forearm_clearance(case, source_enclosure)
    new_ids = enclosure['source_identity_comparisons']['l']['new_inside_forearm_skin_vertex_ids']
    meta = m.material_metadata(NAMES[0])
    E = (rig.matrix_world @ rig.pose.bones['lowerarm_l'].matrix).translation
    W = (rig.matrix_world @ rig.pose.bones['hand_l'].matrix).translation
    axis = (W-E).normalized()
    length = (W-E).length
    contacts = {}
    for name in NAMES:
        result = m.crossing_material_witnesses(name, 'Byzantine_Quilted_Cuirass', rig, 'l')
        local_meta = m.material_metadata(name)
        face_by_id = {r['evaluated_loop_triangle_index']: r for r in local_meta['faces'].values()}
        ids = sorted({r['arm_loop_triangle'] for r in result['all_actual_triangle_ids']})
        classifications = []
        for identity in ids:
            info = face_by_id[identity]
            points = [local_meta['points'][i] for i in info['evaluated_vertex_ids']]
            centroid = sum(points, Vector())/3
            inherited = identity in source_cross_ids[name]
            classifications.append({'original_loop_triangle_id': identity,
                'original_polygon_id': info['evaluated_polygon_index'], 'original_vertex_ids': info['evaluated_vertex_ids'],
                'source_material': source_faces[name][identity]['material'],
                'candidate_material': info['material'], 'crossed_coat_in_original_p14': inherited,
                'centroid_elbow_to_wrist_longitudinal_fraction': (centroid-E).dot(axis)/length})
        contacts[name] = {'actual_crossing_pairs': result['crossing_pairs'],
            'material_pair_counts': result['material_pair_counts'],
            'unique_original_crossed_triangle_count': len(ids),
            'new_original_crossed_triangle_count_vs_p14': sum(not r['crossed_coat_in_original_p14'] for r in classifications),
            'original_crossed_triangle_classification': classifications,
            'largest_actual_two_sided_triangle_plane_cut_extent_m': result['largest_local_plane_cut_extent_m'],
            'eight_actual_world_witnesses': clean(result['world_witnesses'])}
    vertices = []
    for identity in new_ids:
        p = meta['points'][identity]
        nearest, normal, triangle, distance = coat['tree'].find_nearest(p)
        value = winding(p, coat)
        closed = topology['closed_original_selected_surface']
        signed_actual = (-distance if abs(value) > .5 else distance) if closed else None
        vertices.append({'original_vertex_id': identity, 'source_adjacent_materials': source_meta[NAMES[0]]['vertex_materials'][identity],
            'candidate_adjacent_materials': meta['vertex_materials'][identity],
            'original_raw_bone_weights': source_weights[str(identity)], 'p14_world_m': vec(source_points[identity]),
            'X_world_m': vec(p), 'elbow_to_wrist_longitudinal_fraction': (p-E).dot(axis)/length,
            'convex_hull_max_plane_signed_distance_m': max((p-center).dot(n) for center, n in planes),
            'actual_nearest_surface_unsigned_distance_m': distance,
            'actual_nearest_triangle_signed_plane_distance_m': (p-nearest).dot(normal),
            'actual_nearest_coat_world_m': vec(nearest), 'actual_nearest_coat_normal_world': vec(normal),
            'actual_nearest_coat_selected_triangle_id': triangle, 'actual_nearest_coat_original_vertex_ids': coat['faces'][triangle],
            'actual_surface_generalized_winding_number': value,
            'actual_closed_surface_signed_distance_m': signed_actual,
            'signed_solid_depth_available': closed,
            'nearest_plane_limitation': 'Local face halfspace only, not solid depth for an open/concave garment.'})
    rows.append({'frame': f, 'time_s': (f-1)/(scene.render.fps/scene.render.fps_base),
        'original_strict_both_guard_passed': audited['passed'], 'original_strict_both_guard_failures': audited['failures'],
        'actual_LH_distal_contacts': contacts, 'actual_coat_surface_topology': topology,
        'closed_convex_coat_receipt': closure, 'new_inside_original_forearm_vertex_count': len(vertices),
        'new_inside_original_forearm_vertices': vertices,
        'new_inside_centerline_ids': enclosure['source_identity_comparisons']['l']['new_inside_centerline_sample_ids'],
        'all_inside_original_forearm_ids': enclosure['candidate']['sides']['l']['immutable_source_selected_forearm_skin']['inside_vertex_ids'],
        'original_assets_unchanged': m.c.capture_assets() == source_assets})
if any(sha(p) != value for p, value in PINS.items()):
    raise ValueError('Frozen input changed during bounded classification')
report = {'schema': 'hoplite_r38_X_two_pose_left_coat_material_and_actual_surface_classification/1',
    'scope': 'ONLY saved X100 and142 plus original p14 baseline. Original anatomy/assets/fingers/source selector unchanged. No motion audit duplication, scene writes, mesh repairs, new acceptance or count waiver.',
    'inputs': [{'path': p.relative_to(ROOT).as_posix(), 'sha256': value} for p, value in PINS.items()],
    'script_sha256': sha(Path(__file__)), 'source_policy_sha256': guard.policy_receipt()['policy_sha256'],
    'source_baseline': baseline, 'rows': rows, 'scene_saved': False, 'native_modified': False,
    'original_refusal_counts_waived': False, 'author_approved': False,
    'limitations': ['Actual edge/triangle intersections are surface-crossing witnesses independent of conservative hull enclosure.',
                    'Generalized winding on an open garment is reported diagnostically. Signed actual-solid depth is available only when the actual selected coat has no boundary/nonmanifold edges.',
                    'Donor-clothing material is not exposed skin, but cloth/coat intersections remain real render geometry findings. Classification does not waive them.',
                    'Eight witnesses per object are representative; original face IDs/materials and aggregate counts cover all actual crossing pairs.',
                    'Only two X frames are classified. The independent whole-action checker owns full/half coverage and acceptance refusals.']}
OUT.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
print('R38_X_LEFT_COAT_CLASSIFICATION', json.dumps({'receipt_sha256': sha(OUT),
    'source_topology': source_topology,
    'source_contacts': {n: r['crossing_pairs'] for n, r in source_contact.items()},
    'rows': [{'frame': r['frame'], 'contacts': {n: x['material_pair_counts'] for n, x in r['actual_LH_distal_contacts'].items()},
             'enclosed_vertices': r['new_inside_original_forearm_vertex_count'], 'centerlines': r['new_inside_centerline_ids'],
             'actual_coat_topology': r['actual_coat_surface_topology']} for r in rows]}), flush=True)
