"""ONE geometry-derived combined back-shield stow proposal; R and anatomy stay immutable."""
import hashlib
import importlib.util
import json
import math
import sys
import traceback
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
SOURCE = H.parent / 'dig_r20/out/key/p14.blend'
KEY = ROOT / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
CANDIDATE = H / 'out/hoplite_natural_arms_r38_r.blend'
MEASURE_ONLY = '--measure' in sys.argv
OUT = H / ('out/stow_w2_projection.json' if MEASURE_ONLY else 'out/stow_w2.json')
DEST = H / 'out/stow_w2_frame257.blend'
RIG = 'Shared_Humanoid_CC0_Rig'
SHIELD = 'Byzantine_Left_Forearm_Shield'
TOOL = 'B3_Shovel'
COAT = 'Byzantine_Quilted_Cuirass'
PINS = {
    SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
    KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
    CANDIDATE: 'af6978045d0d5071d97f52a28580f4613d27eaf9307c45eb437bb0e1ac974881',
    H / 'out/independent_r_geometry.json': 'f112a136e297f18f28c2ed631afdf5ca23106c69575aa26951e8bece53464197',
    H / 'reference/native_both_arm_solver.py': '9fa46a5a05062cfee79ee86c99a65891a3e6e894e2d78ebf4f2dbe0ce3c5baa5',
    H / 'reference/guard_both_bind_hinge.py': 'd6ed5fc4293dbf4032b789fd81b46971f6ae1162979b6209bfa41977ac2fb755',
    H.parent / 'dig_arm_push_r26/validate_cycle.py': '1e72de1eda0b4315daa39477a043eacb8fa2ca6c17570691647726052314d30a',
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def mat(m):
    return [list(row) for row in m]


def err(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def world_bones(rig):
    return {p.name: (rig.matrix_world @ p.matrix).copy() for p in rig.pose.bones}


def samples(surface):
    points = [surface['verts'][i] for i in sorted({i for f in surface['faces'] for i in f})]
    for f in surface['faces']:
        a, b, c = [surface['verts'][i] for i in f]
        points.extend(((a+b+c)/3, (a+b)/2, (a+c)/2, (b+c)/2))
    if not points:
        raise ValueError('Empty actual surface sample coverage')
    return points


def hull_planes(surface, return_tree=False):
    bm = bmesh.new()
    try:
        verts = [bm.verts.new(v) for v in surface['verts']]
        result = bmesh.ops.convex_hull(bm, input=verts, use_existing_faces=False)
        unused = list(set(result.get('geom_unused', []) + result.get('geom_interior', [])))
        if unused:
            bmesh.ops.delete(bm, geom=unused, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        if bm.calc_volume(signed=True) <= 1e-8 or any(len(e.link_faces) != 2 for e in bm.edges):
            raise ValueError('Nonempty closed outward torso envelope required')
        planes = [(f.calc_center_median().copy(), f.normal.copy()) for f in bm.faces]
        if not return_tree:
            return planes
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.verts.ensure_lookup_table(); bm.verts.index_update()
        V = [v.co.copy() for v in bm.verts]
        F = [tuple(v.index for v in face.verts) for face in bm.faces]
        return planes, {'verts': V, 'faces': F, 'tree': BVHTree.FromPolygons(V, F, all_triangles=True)}
    finally:
        bm.free()


def mesh_row(rig, checks):
    shield = checks.evaluated_triangles([SHIELD], rig)
    coat = checks.evaluated_triangles([COAT], rig)
    arms = {}
    for side in 'lr':
        arm = checks.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_'+side.upper()],
                                        rig, side, distal=False)
        arms[side] = checks.overlap_report(arm, shield)
        arms[side]['selected_triangles'] = len(arm['faces'])
        arms[side]['selection_query'] = {'objects':['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()], 'side':side,'distal':False, 'dominant_arm_weight_greater_than':.8}
        arms[side]['nonempty_selection_receipt'] = arm['selection']
    sh = samples(shield)
    planes = hull_planes(coat)
    signed = [max((p-center).dot(n) for center, n in planes) for p in sh]
    distances = [coat['tree'].find_nearest(p)[3] for p in sh]
    if any(d is None for d in distances):
        raise ValueError('No nearest actual outfit surface')
    return {'arms_vs_shield': arms, 'shield_vs_coat': checks.overlap_report(shield, coat),
            'selected_shield_triangles': len(shield['faces']), 'selected_coat_triangles': len(coat['faces']),
            'shield_actual_surface_samples': len(sh),
            'sampled_unsigned_actual_coat_gap_min_m': min(distances),
            'shield_samples_inside_closed_convex_coat': sum(v < -1e-6 for v in signed),
            'minimum_convex_outward_plane_m': min(signed)}


report = {'schema': 'hoplite_r38_back_shield_stow_w2/1',
          'scope': 'ONE unapproved fixed prop-mount proposal at four saved poses; no animation approval, native skin/weight edit or changed physical caps.',
          'source_pins': {p.relative_to(ROOT).as_posix(): d for p, d in PINS.items()},
          'script_sha256': sha(Path(__file__)), 'author_approved': False, 'installed': False,
          'original_shield_mount_preserved': False, 'rows': [], 'scene_saved': False,
          'limitations': ['Actual FULL dominant arm-weight arm/padded-sleeve triangles include proximal upper arms. Mixed-weight boundaries remain excluded by the original >0.8 selection.',
                          'Unsigned nearest gaps are sampled, not global separation. Closed convex coat containment is conservative and can include actual concavities.',
                          'Shield rotation is unchanged and normal distance deliberately changes to fit the back; flush appearance needs native pixels. Only four poses are inspected, not the complete changed animation.',
                          'R has independent LEFT coat/forearm refusals. This proposal only investigates shield stow.']}
try:
    if OUT.exists() or DEST.exists():
        raise ValueError('Fresh U output required; preserve historical report')
    for p, digest in PINS.items():
        if sha(p) != digest:
            raise ValueError('Frozen input differs: '+p.relative_to(ROOT).as_posix())
    sys.path.insert(0, str(H / 'reference'))
    from native_both_arm_solver import NativeBothArmSolver
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    rig = bpy.data.objects[RIG]
    solver = NativeBothArmSolver(rig, json.loads(KEY.read_text(encoding='utf-8')))
    checks = load('_stow_w2_mesh_checks', H.parent / 'dig_arm_push_r26/validate_cycle.py')
    source_assets = checks.capture_assets()
    W = rig.matrix_world
    spine = (W @ rig.pose.bones['spine_02'].matrix).copy()
    shield = bpy.data.objects[SHIELD]
    original_mount = spine.inverted() @ shield.matrix_world
    source_frame = Matrix(solver.guard.audit(rig)['moving_torso_frame_columns_left_back_up'])
    local_bounds = [max(v.co[i] for v in shield.data.vertices) - min(v.co[i] for v in shield.data.vertices) for i in range(3)]
    thin = min(range(3), key=lambda i: local_bounds[i])
    normal = shield.matrix_world.to_3x3().col[thin].normalized()
    if normal.dot(source_frame.col[1]) < 0:
        normal.negate()
    up = spine.to_3x3().col[1].normalized()
    up = (up-normal*up.dot(normal)).normalized()
    left = normal.cross(up).normalized()
    if left.dot(source_frame.col[0]) < 0:
        left.negate()
    source_spine = spine.copy()
    direction_l = spine.to_3x3().inverted() @ left
    direction_n = spine.to_3x3().inverted() @ normal
    projections = []
    for f in (1,55,142,257):
        bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        r = bpy.data.objects[RIG]
        P = r.matrix_world @ r.pose.bones['spine_02'].matrix
        L = (P.to_3x3() @ direction_l).normalized()
        old_shield = checks.evaluated_triangles([SHIELD],r)
        right = checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_R'],r,'r',distal=False)
        shield_ids = {i for face in old_shield['faces'] for i in face}
        right_ids = {i for face in right['faces'] for i in face}
        center = (P @ original_mount).translation
        shield_x = [(old_shield['verts'][i]-center).dot(L) for i in shield_ids]
        right_x = [(right['verts'][i]-center).dot(L) for i in right_ids]
        required = max(right_x)-min(shield_x)+.008
        projections.append({'frame': f,'shield_left_interval_m':[min(shield_x),max(shield_x)],
            'actual_full_selected_R_left_interval_m':[min(right_x),max(right_x)],
            'required_left_shift_for8mm_projected_separation_m': required,
            'selected_R_vertices':len(right_ids),'selected_shield_vertices':len(shield_ids)})
    lateral = max(0,max(row['required_left_shift_for8mm_projected_separation_m'] for row in projections))
    report['projected_footprint_measurement'] = {
        'method':'Exact intervals of ALL selected actual full-arm triangle vertices and ALL shield triangle vertices, projected onto original back-plane LEFT. Max arm coordinate +8mm minus shield right edge gives a separating plane, not a blind offset grid.',
        'rows':projections,'derived_left_shift_m':lateral}
    if MEASURE_ONLY:
        report.update(completed=True,measure_only=True)
        OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print('R38_STOW_W2_PROJECTION',json.dumps(report['projected_footprint_measurement']),flush=True)
        raise SystemExit(0)
    # Fit a single inner-face approach in this geometry-derived lateral region.
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    r=bpy.data.objects[RIG];P=r.matrix_world@r.pose.bones['spine_02'].matrix
    sw=bpy.data.objects[SHIELD];sw.animation_data_clear()
    lateral_mount=Matrix.Translation(direction_l*lateral)@original_mount
    sw.matrix_world=P@lateral_mount;bpy.context.view_layer.update()
    actual_shield=checks.evaluated_triangles([SHIELD],r)
    actual_coat=checks.evaluated_triangles([COAT],r)
    planes,hull=hull_planes(actual_coat,return_tree=True)
    N=(P.to_3x3()@direction_n).normalized()
    witness=[]
    for point in samples(actual_shield):
        hit,_,triangle,distance=hull['tree'].ray_cast(point,-N,1.0)
        if hit is not None:
            witness.append((distance,point,hit))
    if not witness:
        raise ValueError('Derived shield footprint misses the back completely; not a flush stow')
    first=min(witness,key=lambda row:row[0])
    inward=first[0]-.008
    if inward<=0:
        raise ValueError('Derived lateral shield is already at torso envelope')
    report['flush_geometry_measurement']={
        'method':'First inward-normal hit of closed outward convex actual-R coat hull from actual shield surface samples after lateral separation. Leave8mm normal ray reserve, then require actual triangle and enclosure tests.',
        'sample_hit_count':len(witness),'first_normal_ray_distance_m':first[0],
        'shield_witness_world_m':list(first[1]),'coat_hull_witness_world_m':list(first[2]),
        'derived_inward_shift_m':inward,'normal_ray_reserve_m':.008}
    delta_world = lateral*left-inward*normal
    spine=source_spine
    delta_local = spine.to_3x3().inverted() @ delta_world
    proposed_mount = Matrix.Translation(delta_local) @ original_mount
    report['mount_proposal'] = {'original_p14_spine02_mount': mat(original_mount),
        'proposed_spine02_mount': mat(proposed_mount), 'source_world_plane_left': list(left),
        'source_world_plane_up': list(up), 'source_world_normal_back': list(normal),
        'source_shield_object_thin_axis': thin, 'source_local_extent_m': local_bounds,
        'translation_source_world_m': list(delta_world), 'translation_spine02_local_m': list(delta_local),
        'left_m': lateral, 'down_m': 0, 'normal_translation_m': delta_world.dot(normal),
        'mount_rotation_matrix_error': max(abs(original_mount[i][j]-proposed_mount[i][j]) for i in range(3) for j in range(3))}
    for frame in (1, 55, 142, 257):
        bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        rig, shield, tool = [bpy.data.objects[n] for n in (RIG, SHIELD, TOOL)]
        spine = (rig.matrix_world @ rig.pose.bones['spine_02'].matrix).copy()
        before_world = world_bones(rig)
        before_basis = {p.name: p.matrix_basis.copy() for p in rig.pose.bones}
        T = tool.matrix_world.copy()
        G = {s: T.inverted() @ before_world['hand_'+s] for s in 'lr'}
        old_M = shield.matrix_world.copy()
        old_guard = solver.guard.audit(rig)
        old_mesh = mesh_row(rig, checks)
        shield.animation_data_clear()
        shield.matrix_world = spine @ proposed_mount
        bpy.context.view_layer.update()
        new_guard = solver.guard.audit(rig)
        new_mesh = mesh_row(rig, checks)
        after_world = world_bones(rig)
        row = {'frame': frame, 'old': old_mesh, 'proposed': new_mesh,
            'old_source_mount_error': err(spine.inverted() @ old_M, original_mount),
            'new_declared_mount_error': err(spine.inverted() @ shield.matrix_world, proposed_mount),
            'new_offset_from_original_mount_m': list((spine.inverted() @ shield.matrix_world).translation-original_mount.translation),
            'shield_rotation_world_matrix_error': max(abs(old_M[i][j]-shield.matrix_world[i][j]) for i in range(3) for j in range(3)),
            'body_world_matrix_error': max(err(before_world[n], after_world[n]) for n in before_world),
            'body_local_basis_error': max(err(before_basis[p.name], p.matrix_basis) for p in rig.pose.bones),
            'full_tool_matrix_error': err(T, tool.matrix_world),
            'full_G_matrix_error': {s: err(G[s], tool.matrix_world.inverted() @ after_world['hand_'+s]) for s in 'lr'},
            'old_guard_passed': old_guard['passed'], 'new_guard_passed': new_guard['passed'],
            'new_guard_failures': new_guard['failures']}
        report['rows'].append(row)
        if not old_guard['passed'] or not new_guard['passed'] or row['body_world_matrix_error'] > 2e-6 or row['body_local_basis_error'] > 2e-6 or row['full_tool_matrix_error'] > 2e-6 or max(row['full_G_matrix_error'].values()) > 2e-6:
            raise ValueError('Unchanged body/hand guard required')
        if frame == 257:
            old_cross = sum(old_mesh['arms_vs_shield'][s]['narrow_phase']['crossing'] for s in 'lr')
            new_cross = sum(new_mesh['arms_vs_shield'][s]['narrow_phase']['crossing'] for s in 'lr')
            proposal_clear = all(all(row['proposed']['arms_vs_shield'][side]['narrow_phase'][k] == 0
                for side in 'lr' for k in ('crossing','coplanar_overlap','touching','degenerate'))
                and all(row['proposed']['shield_vs_coat']['narrow_phase'][k] == 0 for k in ('crossing','coplanar_overlap','touching','degenerate'))
                and row['proposed']['shield_samples_inside_closed_convex_coat'] == 0
                and row['proposed']['sampled_unsigned_actual_coat_gap_min_m'] <= .015
                for row in report['rows'])
            report['four_pose_stow_geometry_passed'] = proposal_clear
            if proposal_clear:
                for name in (RIG, TOOL, SHIELD, 'B3_Soil_Lump'):
                    bpy.data.objects[name].animation_data_clear()
                scene = bpy.context.scene
                scene.frame_start = scene.frame_end = 1
                scene.frame_set(1)
                bpy.context.view_layer.update()
                row['static_body_world_matrix_error'] = max(err(before_world[n], world_bones(rig)[n]) for n in before_world)
                if row['static_body_world_matrix_error'] > 2e-6:
                    raise ValueError('Freezing changed static body')
                scene['hoplite_motion_status'] = 'DIAGNOSTIC_UNAPPROVED_STATIC_CHECKPOINT_ONLY'
                scene['hoplite_static_scope'] = 'ONE_PROP_STOW_PROPOSAL_FROM_R_FRAME257'
                scene['hoplite_shield_mount_changed'] = True
                bpy.ops.wm.save_as_mainfile(filepath=str(DEST))
                report.update(scene_saved=True, scene={'path': DEST.relative_to(ROOT).as_posix(), 'sha256': sha(DEST),
                    'frame_start': 1, 'frame_end': 1, 'frame_current': 1, 'from_motion_frame': 257})
    current_assets = checks.capture_assets()
    report['original_raw_asset_fingerprints_unchanged'] = source_assets == current_assets
    report['source_guard_policy_sha256'] = solver.guard.policy_receipt()['policy_sha256']
    report['sampled_native_body_and_contact_preserved'] = True
    for p, digest in PINS.items():
        if sha(p) != digest:
            raise ValueError('Input changed during U proposal')
    report['completed'] = True
except Exception as exc:
    report.update(completed=False, error=str(exc), traceback=traceback.format_exc())
OUT.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
print('R38_STOW_W2', json.dumps({'completed': report.get('completed'), 'error': report.get('error'),
    'scene': report.get('scene'), 'rows': [{'frame': r['frame'],
        'old_R': r['old']['arms_vs_shield']['r']['narrow_phase'],
        'new_R': r['proposed']['arms_vs_shield']['r']['narrow_phase'],
        'old_coat': r['old']['shield_vs_coat']['narrow_phase'],
        'new_coat': r['proposed']['shield_vs_coat']['narrow_phase']} for r in report['rows']]}), flush=True)
