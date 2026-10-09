"""Read-only saved R38 motion with explicit unapproved shield-stow reference.

Forked from frozen independent R37 inspector. Original p14 defines anatomy,
assets, feet and shield mount; the pinned corrected R36 BOTH seed defines the
historical locked hand/tool contacts. The author requested a new high-hip
starting posture. First/last loop equality and physical caps remain strict.

Initialize the original p14 BOTH-bind guard before opening a candidate. Inspect
native full/half frames without running the builder, IK solver, scene drivers,
pose resets, or saving. Original-source contacts remain RED independently of
the already-refused starting pose. Numeric coverage is not author acceptance.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import intersect_ray_tri

H = Path(__file__).resolve().parent
A = H.parent
REPO = A.parents[2]
R34 = A / 'dig_reset_r34'
R35 = A / 'dig_left_hinge_r35'
sys.path[:0] = [str(R35), str(R34 / 'reference'), str(A / 'dig_arm_push_r26')]
import guard_upper_body as g
import validate_cycle as c
import inspect_initial as inspection
_both_guard_path = A / 'dig_complete_r36_motion/reference/guard_both_bind_hinge.py'
_both_spec = importlib.util.spec_from_file_location('_independent_both_bind_guard', _both_guard_path)
_both_module = importlib.util.module_from_spec(_both_spec)
_both_spec.loader.exec_module(_both_module)
BothBindHingeGuard = _both_module.BothBindHingeGuard

SEED = A / 'dig_elbow_outward_r36/out/initial_elbow_outward.blend'
SEED_SHA = '2c9a501f28e595c9a0c4e62912e04c7f3de7f75dfa0d08fc38fac648fc119969'
SOIL = 'B3_Soil_Lump'
TOOL = 'B3_Shovel'
SHIELD = 'Byzantine_Left_Forearm_Shield'
ORIGINAL_SOURCE_SHA = '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
ORIGINAL_KEY_SHA = 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'
CONTACT_PROVENANCE = H / 'out/independent_prefix_e_current_contacts.json'
CONTACT_PROVENANCE_SHA = '0997d6c63f6e5fff553d615cf225713b3c3837f1f450f6c5d12ff11539828287'
BOTH_GUARD_SHA = 'd6ed5fc4293dbf4032b789fd81b46971f6ae1162979b6209bfa41977ac2fb755'
ORIGINAL_POLICY_SHA = '280e04bdc83c9469c6e0483e8db3da8043357dcbc88d7726f71b43d0bf7ec4f2'
ROLE_PROOF = H / 'out/independent_r_role_reference.json'
ROLE_PROOF_SHA = '85304e71b1a6a744212cdd6ec51fce2ce4f97f94d28f3a4140b01139ffe77940'
RAW_R_CANDIDATE = H / 'out/hoplite_natural_arms_r38_r.blend'
RAW_R_CANDIDATE_SHA = 'af6978045d0d5071d97f52a28580f4613d27eaf9307c45eb437bb0e1ac974881'
RAW_R_GEOMETRY = H / 'out/independent_r_geometry.json'
RAW_R_GEOMETRY_SHA = 'f112a136e297f18f28c2ed631afdf5ca23106c69575aa26951e8bece53464197'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt(path):
    path = path.resolve()
    return {'path': path.relative_to(REPO).as_posix(), 'sha256': sha(path),
            'bytes': path.stat().st_size}


def vec(v):
    return [float(x) for x in v]


def qangle(a, b):
    q = a.rotation_difference(b).normalized()
    return math.degrees(2 * math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w)))


def crossed(a, b):
    return {tuple(a['faces'][i]) for i, j in a['tree'].overlap(b['tree'])
            if c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],
                                    [b['verts'][k] for k in b['faces'][j]]) == 'crossing'}


def geometry(rig, source_skin, seed_skin=None):
    coat = c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
    shield = c.evaluated_triangles([SHIELD], rig)
    result = {}
    result['shield_cuirass'] = {'narrow_phase': c.overlap_report(shield, coat)['narrow_phase'],
                               'selected_shield_triangles': len(shield['faces']),
                               'selected_coat_triangles': len(coat['faces'])}
    for s in 'lr':
        skin = c.evaluated_triangles(['Male_Peasant_Arms'], rig, s, distal=True)
        arm = c.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + s.upper()],
                                    rig, s, distal=True)
        full_arm = c.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + s.upper()],
                                        rig, s, distal=False)
        if not all(row['faces'] for row in (skin, arm, full_arm, coat, shield)):
            raise ValueError('Nonempty actual evaluated equipped selections required: ' + s)
        current = crossed(skin, coat)
        result[s] = {'new_skin_faces_vs_original': [list(f) for f in sorted(current - source_skin[s])],
                     'new_skin_faces_vs_refused_seed': [list(f) for f in sorted(current - seed_skin[s])]
                     if seed_skin is not None else None,
                     'coat': c.overlap_report(arm, coat)['narrow_phase'],
                     'shield': c.overlap_report(arm, shield)['narrow_phase'],
                     'full_arm_shield': c.overlap_report(full_arm, shield)['narrow_phase'],
                     'full_arm_shield_selection': {
                         'objects': full_arm['selection'],
                         'selected_triangles': len(full_arm['faces']),
                         'selected_vertices': len({i for face in full_arm['faces'] for i in face}),
                         'distal_filter': False,
                         'dominant_side_arm_weight_exclusive': .8,
                         'required_native_groups': ['upperarm_' + s, 'lowerarm_' + s, 'hand_' + s],
                         'boundary_exclusion': 'All three triangle vertices require summed side upperarm/lowerarm/hand weight >0.8. Opposite side, low/mixed arm-weight torso attachments and mixed-boundary triangles remain outside this selection. No proximal65percent crop.'},
                     'skin_selected_triangles': len(skin['faces']),
                     'equipped_selected_triangles': len(arm['faces'])}
    return result


def world_mesh_points(name):
    obj = bpy.data.objects[name]
    eo = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = eo.to_mesh()
    try:
        return [eo.matrix_world @ v.co for v in me.vertices]
    finally:
        eo.to_mesh_clear()


def read_stow_reference(recipe):
    """Only exact pinned declarations are allowed; never derive a mount from a candidate."""
    ref = recipe.get('shield_stow_reference')
    if ref is None:
        return None, None, {}
    if not isinstance(ref, dict) or set(('path', 'sha256')) - set(ref):
        raise ValueError('Shield stow requires an exact path/SHA receipt')
    path = (REPO / ref['path']).resolve()
    if not path.is_relative_to(REPO) or sha(path) != ref['sha256']:
        raise ValueError('Shield-stow reference path/hash differs')
    doc = json.loads(path.read_bytes())
    pins = {}

    def record_pin(path, digest):
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('Stow dependency requires a complete lowercase SHA256')
        if path in pins and pins[path] != digest:
            raise ValueError('Contradictory duplicate stow-reference pin')
        pins[path] = digest

    def collect(value):
        if isinstance(value, dict):
            if 'path' in value and 'sha256' in value:
                p = (REPO / value['path']).resolve()
                if not p.is_relative_to(REPO):
                    raise ValueError('Stow reference dependency leaves repository')
                record_pin(p, value['sha256'])
            for field, child in value.items():
                if field == 'source_pins' and isinstance(child, dict):
                    for name, digest in child.items():
                        p = (REPO / name).resolve()
                        if not p.is_relative_to(REPO):
                            raise ValueError('Stow source pin leaves repository')
                        record_pin(p, digest)
                else:
                    collect(child)
        elif isinstance(value, list):
            for child in value:
                collect(child)

    collect(doc)
    for p, digest in pins.items():
        if sha(p) != digest:
            raise ValueError('Exact stow-reference dependency changed: ' + str(p))
    for p, expected in ((g.SOURCE.resolve(), ORIGINAL_SOURCE_SHA),
                        (g.KEY.resolve(), ORIGINAL_KEY_SHA),
                        (RAW_R_CANDIDATE.resolve(), RAW_R_CANDIDATE_SHA),
                        (RAW_R_GEOMETRY.resolve(), RAW_R_GEOMETRY_SHA)):
        if pins.get(p) != expected:
            raise ValueError('Stow reference lacks original p14/key/raw R geometry authority: ' + str(p))
    if not doc.get('completed') or not doc.get('sampled_native_body_and_contact_preserved'):
        raise ValueError('Stow declaration requires completed unchanged-body/contact proof')
    if doc.get('source_guard_policy_sha256') != ORIGINAL_POLICY_SHA:
        raise ValueError('Stow declaration changed source physical policy')
    if not doc.get('original_raw_asset_fingerprints_unchanged'):
        raise ValueError('Stow declaration changed original rest/mesh assets')
    if doc.get('author_approved') or doc.get('installed'):
        raise ValueError('Only explicitly unapproved stow proposal is supported')
    if not doc.get('four_pose_stow_geometry_passed'):
        raise ValueError('Stow reference lacks completed four-pose actual equipment clearance')
    rows = doc.get('rows', [])
    if len(rows) != 4 or len({row['frame'] for row in rows}) != 4:
        raise ValueError('Stow proposal requires four separately sampled actual poses')
    for row in rows:
        if not row.get('old_guard_passed') or not row.get('new_guard_passed'):
            raise ValueError('Stow proposal native-source guard refusal')
        if max(row.get('body_world_matrix_error', float('inf')),
               row.get('body_local_basis_error', float('inf')),
               row.get('full_tool_matrix_error', float('inf')),
               max(row.get('full_G_matrix_error', {}).values(), default=float('inf'))) > 2e-6:
            raise ValueError('Stow proposal moved the body or changed complete grips')
        if 'old' not in row or 'proposed' not in row:
            raise ValueError('Stow proposal lacks raw original/proposed equipment witnesses')
        actual = row['proposed']
        for side in 'lr':
            pair = actual['arms_vs_shield'][side]
            query = pair.get('selection_query', {})
            if query.get('distal') is not False or query.get('side') != side or query.get('dominant_arm_weight_greater_than') != .8:
                raise ValueError('Stow reference must validate complete side-dominant arms, not the old proximal-cropped selection')
            if pair.get('selected_triangles', 0) <= 0 or not pair.get('nonempty_selection_receipt'):
                raise ValueError('Stow reference complete-arm selection is empty')
        for pair in (actual['arms_vs_shield']['l'], actual['arms_vs_shield']['r'], actual['shield_vs_coat']):
            if any(pair['narrow_phase'][kind] for kind in ('crossing', 'coplanar_overlap', 'touching', 'degenerate')):
                raise ValueError('Stow reference four-pose actual arm/shield/coat refusal')
        if min(actual['selected_shield_triangles'], actual['selected_coat_triangles'], actual['shield_actual_surface_samples']) <= 0:
            raise ValueError('Stow reference has empty actual equipment witness selection')
        if actual['shield_samples_inside_closed_convex_coat'] or actual['minimum_convex_outward_plane_m'] < -1e-6:
            raise ValueError('Stow reference shield is enclosed by the conservative coat envelope')
    if 'mount_proposal' not in doc:
        raise ValueError('Stow receipt lacks explicit original/proposed mount and delta')
    return path, doc, pins


def validate_stow_mount(doc, original_mount, source_spine):
    """Reconstruct the recorded pure prop translation in original p14 coordinates."""
    proposal = doc['mount_proposal']
    original_recorded = Matrix(proposal['original_p14_spine02_mount'])
    proposed = Matrix(proposal['proposed_spine02_mount'])
    if any(not math.isfinite(float(value)) for matrix in (original_recorded, proposed)
           for row in matrix for value in row):
        raise ValueError('Nonfinite stow mount matrix')
    if c.matrix_error(original_recorded, original_mount)[2] > 2e-5:
        raise ValueError('Stow reference rebased original p14 shield mount')
    local = Vector(proposal['translation_spine02_local_m'])
    world = Vector(proposal['translation_source_world_m'])
    if any(not math.isfinite(float(v)) for vector in (local, world) for v in vector):
        raise ValueError('Nonfinite declared stow translation')
    reconstructed_world = source_spine.to_3x3() @ local
    proposed_from_delta = Matrix.Translation(local) @ original_mount
    if (world - reconstructed_world).length > 2e-5:
        raise ValueError('Stow source-world and original spine02-local deltas disagree')
    delta_error = c.matrix_error(proposed, proposed_from_delta)
    if delta_error[2] > 2e-5:
        raise ValueError('Proposed stow mount is not the exact recorded source-relative translation')
    actual_local_delta = proposed.translation - original_mount.translation
    rotation_error = max(abs(proposed[r][column] - original_mount[r][column])
                         for r in range(3) for column in range(3))
    if (actual_local_delta - local).length > 2e-5 or rotation_error > 2e-5:
        raise ValueError('Shield proposal silently rotates, stretches or moves beyond recorded offset')
    recorded_rotation_error = float(proposal['mount_rotation_matrix_error'])
    if abs(recorded_rotation_error - rotation_error) > 2e-5:
        raise ValueError('Shield proposal rotation diagnostic disagrees with actual recorded matrices')
    return proposed.copy(), {
        'original_p14_mount_error': c.matrix_error(original_recorded, original_mount),
        'recorded_vs_reconstructed_proposed_mount_error': delta_error,
        'declared_source_world_translation_m': vec(world),
        'independently_reconstructed_source_world_translation_m': vec(reconstructed_world),
        'declared_spine02_local_translation_m': vec(local),
        'actual_recorded_mount_local_translation_m': vec(actual_local_delta),
        'source_relative_mount_rotation_element_error': rotation_error,
        'original_mount_preserved': c.matrix_error(proposed, original_mount)[2] <= 2e-5,
        'physical_anatomy_caps_or_G_changed': False,
        'scope': 'Unapproved rigid shield prop translation only. Original p14 mount remains a separate diagnostic; no candidate-derived anatomy or contact calibration.'
    }


def declared_phase_times(recipe):
    boundaries = dict(recipe['phase_times'])
    duration = recipe.get('arm_post_burial_rejoin_duration_s', 0)
    if duration:
        end = boundaries['shove'] + duration
        if duration <= 0 or not end < boundaries['lever']:
            raise ValueError('Declared post-burial rejoin must end before lever end')
        boundaries['post_burial_rejoin'] = end
    return dict(sorted(boundaries.items(), key=lambda item: item[1]))


def recipe_phase(t, recipe):
    previous = 0.0
    for name, end in declared_phase_times(recipe).items():
        if t <= end + 1e-7:
            return name
        previous = end
    return 'after recipe'


def compact_arm(row):
    fields = ('S_world_m', 'E_world_m', 'W_world_m', 'elbow_flexion_deg', 'wrist_ellipse',
              'native_lowerarm_axial_deg', 'native_hand_axial_deg',
              'native_split_twist_difference_deg', 'humerus_elevation_from_torso_down_deg',
              'humerus_neutral_transported_roll_deg', 'native_hinge_plane_error_deg',
              'clavicle_source_relative_rotation_deg')
    result = {n: row[n] for n in fields}
    result['wrist'] = {n: row['wrist'][n] for n in ('extension', 'deviation_radial', 'supination', 'palm_up')}
    return result


def source_bind_proof(output):
    """Independent original geometry, immutable caps, signed negative controls.

    No rig channels/guard axes are changed. The reversal negative is an explicit
    mathematical vector control, not an authored reversed-arm scene.
    """
    paths = (g.SOURCE, g.KEY, SEED, R34 / 'reference/guard_upper_body.py',
             R35 / 'guard_left_bind_hinge.py', _both_guard_path, Path(__file__))
    before = {p: sha(p) for p in paths}
    if before[SEED] != SEED_SHA:
        raise ValueError('Protected historical R36 changed')
    bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
    rig = bpy.data.objects[g.RIG_NAME]
    key = json.loads(g.KEY.read_bytes())
    historical, corrected = g.NativeGuard(rig, key), BothBindHingeGuard(rig, key)
    old_receipt, new_receipt = historical.policy_receipt(), corrected.policy_receipt()
    if old_receipt['policy_sha256'] != new_receipt['policy_sha256'] or historical.policy != corrected.policy:
        raise ValueError('Both-bind correction changed physical policy')
    strict_source = corrected.audit(rig)
    exact_source = corrected.audit(rig, allow_exact_historical_source=True)
    source_bindings = inspection.deformation_bindings()
    source_assets = c.capture_assets()
    source_contacts = {s: bpy.data.objects[TOOL].matrix_world.inverted() @
                       (rig.matrix_world @ rig.pose.bones['hand_' + s].matrix) for s in 'lr'}
    rows, checks = {}, {}
    for s in 'lr':
        bl, W = rig.data.bones, rig.matrix_world
        S, E, Wr = [W @ bl[n + s].head_local for n in ('upperarm_', 'lowerarm_', 'hand_')]
        direct = (S - E).cross(Wr - E)
        magnitude = direct.length
        if magnitude < 1e-8:
            raise ValueError('Singular independent original bind ' + s)
        direct.normalize()
        Ru = (W @ bl['upperarm_' + s].matrix_local).to_3x3()
        guard_h = (Ru @ corrected._upper_hinge_local[s]).normalized()
        old_h = (Ru @ historical._upper_hinge_local[s]).normalized()
        cap = corrected.policy['native_hinge_plane_error_max_deg']
        alignment = math.degrees(direct.angle(guard_h))
        wrong = math.degrees(direct.angle(old_h))
        reversal = math.degrees((-direct).angle(guard_h))
        rows[s] = {'original_rest_S_E_W_world_m': [vec(v) for v in (S, E, Wr)],
                   'original_rest_flexion_deg': 180 - math.degrees((S - E).angle(Wr - E)),
                   'independent_original_rest_hinge_world': vec(direct),
                   'independent_cross_magnitude_m2': magnitude,
                   'corrected_guard_rest_hinge_world': vec(guard_h),
                   'corrected_vs_original_angle_deg': alignment,
                   'legacy_vs_original_angle_deg': wrong,
                   'reversed_oriented_hinge_angle_deg': reversal,
                   'unchanged_native_hinge_cap_deg': cap,
                   'source_posed_hinge_error_deg': strict_source['arms'][s]['native_hinge_plane_error_deg']}
        checks[s + '_true_original_axis_matches'] = alignment < .002
        checks[s + '_legacy_axis_exceeds_unchanged_cap'] = wrong > cap + .001
        checks[s + '_oriented_reversal_exceeds_unchanged_cap'] = reversal > cap + .001
    widened = corrected.policy
    widened['native_hinge_plane_error_max_deg'] = 90.0
    try:
        BothBindHingeGuard(rig, key, policy=widened)
        checks['policy_widening_refused'] = False
    except ValueError:
        checks['policy_widening_refused'] = True
    checks['source_rest_matches_original_pin'] = c.rest_fingerprint(rig) == g.SOURCE_REST
    checks['original_assets_and_deformation_bindings_untouched'] = source_assets == c.capture_assets() and source_bindings == inspection.deformation_bindings()
    checks['original_source_G_untouched'] = all(c.matrix_error(source_contacts[s],
        bpy.data.objects[TOOL].matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones['hand_' + s].matrix))[2] <= 2e-5 for s in 'lr')
    checks['source_only_exact_historical_exception_labeled'] = exact_source['passed'] and exact_source['historical_exact_source_exception']
    calibration_sha = new_receipt['source_calibration_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(SEED))
    legacy_seed = corrected.audit(bpy.data.objects[g.RIG_NAME])
    try:
        BothBindHingeGuard(bpy.data.objects[g.RIG_NAME], key)
        checks['fitted_candidate_reinitialization_refused'] = False
    except ValueError:
        checks['fitted_candidate_reinitialization_refused'] = True
    checks['source_calibration_survives_candidate_reopen'] = corrected.policy_receipt()['source_calibration_sha256'] == calibration_sha
    if any(sha(p) != digest for p, digest in before.items()):
        raise ValueError('Source or scripts changed during read-only source proof')
    result = {'schema': 'hoplite_independent_original_both_bind_proof/1',
              'scope': 'Read-only immutable original p14 initialization and independent ORIGINAL rest heads. No fitted calibration, rest edits, pose edits, solver use, keys or scene saves. Mathematical oriented-vector reversal is not a generated scene.',
              'checks_passed': all(checks.values()), 'checks': checks,
              'inputs': [receipt(p) for p in paths], 'policy_receipt': new_receipt,
              'independent_bind_rows': rows, 'strict_original_posed_p14': strict_source,
              'exact_original_historical_exception': exact_source,
              'legacy_R36_seed_with_corrected_guard': legacy_seed,
              'scene_saved': False, 'author_approved': False, 'installed': False}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('INDEPENDENT_SOURCE_BIND_PROOF', json.dumps({'checks_passed': result['checks_passed'],
          'checks': checks, 'rows': rows, 'legacy_seed_failures': legacy_seed['failures'],
          'receipt': receipt(output)}), flush=True)
    if not result['checks_passed']:
        raise ValueError('Independent original BOTH-bind proof failed')


def material_metadata(name):
    obj = bpy.data.objects[name]
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        points = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        face_rows, adjacent, image_pixels = {}, defaultdict(set), {}
        for i, tri in enumerate(mesh.loop_triangles):
            polygon = mesh.polygons[tri.polygon_index]
            material = mesh.materials[polygon.material_index] if polygon.material_index < len(mesh.materials) else None
            row = {'object': name, 'evaluated_loop_triangle_index': i,
                   'evaluated_polygon_index': tri.polygon_index,
                   'material_slot': polygon.material_index,
                   'material': material.name if material else None,
                   'evaluated_vertex_ids': list(tri.vertices)}
            if mesh.uv_layers.active is not None:
                uv = sum((mesh.uv_layers.active.data[j].uv for j in tri.loops), Vector((0, 0))) / 3
                row['triangle_uv_centroid'] = vec(uv)
                row['texture_samples'] = []
                if material and material.use_nodes:
                    for node in material.node_tree.nodes:
                        if node.type != 'TEX_IMAGE' or node.image is None:
                            continue
                        image = node.image
                        if min(image.size) <= 0:
                            continue
                        if image.name not in image_pixels:
                            image_pixels[image.name] = list(image.pixels[:])
                        width, height = image.size
                        x, y = int(math.floor(uv.x * width)) % width, int(math.floor(uv.y * height)) % height
                        offset = (y * width + x) * image.channels
                        row['texture_samples'].append({'image': image.name, 'image_path': image.filepath,
                            'colorspace': image.colorspace_settings.name, 'image_pixel_xy': [x, y],
                            'stored_rgb_sample': image_pixels[image.name][offset:offset + 3],
                            'limitation': 'Stored texture-node sample; no lighting, shader evaluation or render material changes.'})
            face_rows[tuple(sorted(tri.vertices))] = row
            for identity in tri.vertices:
                adjacent[identity].add(row['material'])
        return {'points': points, 'faces': face_rows,
                'vertex_materials': {i: sorted(v, key=str) for i, v in adjacent.items()}}
    finally:
        evaluated.to_mesh_clear()


def crossing_material_witnesses(name, target_name, rig, side):
    arm = c.evaluated_triangles([name], rig, side, distal=True)
    target = c.evaluated_triangles([target_name], rig)
    arm_meta, target_meta = material_metadata(name), material_metadata(target_name)
    rows, material_pairs, full_ids = [], defaultdict(int), []
    for ia, ib in sorted(arm['tree'].overlap(target['tree'])):
        aa, bb = [arm['verts'][i] for i in arm['faces'][ia]], [target['verts'][i] for i in target['faces'][ib]]
        if c.triangle_pair_kind(aa, bb) != 'crossing':
            continue
        ma = arm_meta['faces'][tuple(sorted(arm['faces'][ia]))]
        mb = target_meta['faces'][tuple(sorted(target['faces'][ib]))]
        material_pairs[str(ma['material']) + ' / ' + str(mb['material'])] += 1
        full_ids.append({'arm_loop_triangle': ma['evaluated_loop_triangle_index'],
                         'arm_polygon': ma['evaluated_polygon_index'],
                         'target_loop_triangle': mb['evaluated_loop_triangle_index'],
                         'target_polygon': mb['evaluated_polygon_index']})
        normal = (bb[1] - bb[0]).cross(bb[2] - bb[0]).normalized()
        signed = [(p - bb[0]).dot(normal) for p in aa]
        intersection = []
        for source, dest in ((aa, bb), (bb, aa)):
            for i in range(3):
                start, direction = source[i], source[(i + 1) % 3] - source[i]
                if direction.length_squared < 1e-16:
                    continue
                p = intersect_ray_tri(*dest, direction, start, True)
                if p is not None and 1e-6 < (p - start).dot(direction) / direction.length_squared < 1 - 1e-6:
                    if not any((p - old).length < 1e-7 for old in intersection):
                        intersection.append(p)
        rows.append({'arm': ma, 'target': mb, 'arm_triangle_world_m': [vec(v) for v in aa],
                     'target_triangle_world_m': [vec(v) for v in bb],
                     'actual_edge_triangle_intersection_world_m': [vec(v) for v in intersection],
                     'arm_vertex_target_plane_signed_distances_m': signed,
                     'two_sided_local_plane_cut_extent_m': min(max(signed), -min(signed)) if min(signed) < 0 < max(signed) else 0.0})
    # A triangle crossing is robust; its open plane is not an anatomical solid.
    representatives = {}
    for row in rows:
        key = str(row['arm']['material']) + ' / ' + str(row['target']['material'])
        if key not in representatives or row['two_sided_local_plane_cut_extent_m'] > representatives[key]['two_sided_local_plane_cut_extent_m']:
            representatives[key] = row
    return {'arm_object': name, 'target_object': target_name, 'crossing_pairs': len(rows),
            'material_pair_counts': dict(material_pairs), 'all_actual_triangle_ids': full_ids,
            'largest_local_plane_cut_extent_m': max((r['two_sided_local_plane_cut_extent_m'] for r in rows), default=0.0),
            'world_witnesses': sorted(rows, key=lambda r: r['two_sided_local_plane_cut_extent_m'], reverse=True)[:8],
            'world_witness_by_material_pair': representatives,
            'target_actual_surface_topology': inspection.boundary(target),
            'depth_limitation': 'Local triangle-plane crossing extent is reported as a geometric witness, not solid penetration or anatomical depth. The target surface may be open or concave.'}


def collision_classification(candidate, output, expected_sha, prior_receipt):
    """Three saved Z worst knots only; no fitting, drivers, keying or save."""
    if expected_sha is None or sha(candidate) != expected_sha:
        raise ValueError('Classification requires exact candidate SHA')
    prior = json.loads(prior_receipt.read_bytes())
    if prior['candidate']['sha256'] != expected_sha:
        raise ValueError('Classification candidate differs from complete saved audit')
    inputs = tuple(dict.fromkeys((candidate, prior_receipt, g.SOURCE, g.KEY,
                       _both_guard_path, R34 / 'case.json', R34 / 'reference/guard_upper_body.py',
                       R34 / 'reference/inspect_initial.py', A / 'dig_arm_push_r26/validate_cycle.py', Path(__file__))))
    before = {p: sha(p) for p in inputs}
    bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
    key = json.loads(g.KEY.read_bytes())
    guard = BothBindHingeGuard(bpy.data.objects[g.RIG_NAME], key)
    case = json.loads((R34 / 'case.json').read_bytes())
    source_enclosure = inspection.source_forearm_clearance(case)
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    rig, scene = bpy.data.objects[g.RIG_NAME], bpy.context.scene
    rows = []
    for frame in (57, 64, 276):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        row = {'frame': frame, 'time_s': (frame - 1) / (scene.render.fps / scene.render.fps_base),
               'strict_source_native_guard': guard.audit(rig)}
        if frame == 57:
            enclosure = inspection.candidate_forearm_clearance(case, source_enclosure)
            new_ids = enclosure['source_identity_comparisons']['l']['new_inside_forearm_skin_vertex_ids']
            meta = material_metadata('Male_Peasant_Arms')
            coat = c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
            planes, hull, closure = inspection.closed_convex_surface(coat)
            vertex_rows = []
            for identity in new_ids:
                p = meta['points'][identity]
                nearest, normal, triangle, distance = coat['tree'].find_nearest(p)
                vertex_rows.append({'original_vertex_id': identity,
                    'adjacent_materials': meta['vertex_materials'][identity], 'world_m': vec(p),
                    'conservative_hull_max_plane_signed_distance_m': max((p - center).dot(n) for center, n in planes),
                    'actual_nearest_coat_surface_distance_m': distance,
                    'actual_nearest_coat_surface_world_m': vec(nearest),
                    'actual_nearest_coat_selected_triangle_index': triangle,
                    'actual_nearest_coat_evaluated_vertex_ids': coat['faces'][triangle]})
            row['left_source_new_forearm_vertices'] = vertex_rows
            row['left_new_centerline_ids'] = enclosure['source_identity_comparisons']['l']['new_inside_centerline_sample_ids']
            row['actual_coat_surface_topology'] = inspection.boundary(coat)
            row['conservative_hull_closed_receipt'] = closure
            row['depth_limitation'] = 'Negative hull plane distance is conservative envelope enclosure. Nearest actual surface distance is unsigned. Neither is claimed anatomical or solid penetration depth for open coat geometry.'
        elif frame == 64:
            row['actual_left_coat_contacts'] = [crossing_material_witnesses(n, 'Byzantine_Quilted_Cuirass', rig, 'l')
                for n in ('Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_L')]
        else:
            row['actual_right_shield_contacts'] = [crossing_material_witnesses(n, SHIELD, rig, 'r')
                for n in ('Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_R')]
        rows.append(row)
    if any(sha(p) != digest for p, digest in before.items()):
        raise ValueError('Input changed during three-knot read-only classification')
    result = {'schema': 'hoplite_independent_saved_collision_material_witnesses/1',
              'scope': 'Read-only actual saved Z frame57 LEFT original vertex enclosure, frame64 LEFT coat crossings and frame276 RIGHT shield crossings. Materials and world witnesses only; no asset repairs, fitting, scene changes, new acceptance or blanket anatomical claim.',
              'inputs': [receipt(p) for p in inputs], 'rows': rows, 'scene_saved': False,
              'geometry_refusal_waived': False, 'author_approved': False, 'installed': False}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('INDEPENDENT_COLLISION_CLASSIFICATION', json.dumps({'out': receipt(output), 'frames': [r['frame'] for r in rows]}), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--recipe', type=Path, default=H / 'cycle.json')
    ap.add_argument('--geometry-stride', type=int, default=1,
                    help='Actual equipment+containment on every N full frames; default every full frame.')
    ap.add_argument('--max-frame', type=int,
                    help='Explicit incomplete diagnostic sample bound; never certifies complete motion.')
    ap.add_argument('--mechanical-only', action='store_true',
                    help='Fast native/contact full+half gate; defer dynamic equipment and blade/leg checks.')
    ap.add_argument('--source-bind-proof', action='store_true',
                    help='Source-only independent BOTH bind proof; no fitted pose modifications or motion approval.')
    ap.add_argument('--seed', type=Path, default=SEED,
                    help='Explicit corrected native seed; its full grips must still equal historical R36.')
    ap.add_argument('--seed-sha256', default=SEED_SHA,
                    help='Required exact hash for an explicitly changed seed.')
    ap.add_argument('--collision-classification', action='store_true',
                    help='Read-only three Z worst knots: LEFT forearm57/coat64 and RIGHT shield276.')
    ap.add_argument('--candidate-sha256')
    ap.add_argument('--prior-inspection', type=Path,
                    help='Completed saved-motion JSON receipt for three-knot classification.')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.out.resolve()
    if output.exists() or not output.is_relative_to(H / 'out'):
        raise ValueError('Fresh owned out/independent*.json output required')
    if args.geometry_stride < 1:
        raise ValueError('Positive integer geometry stride required')
    if args.source_bind_proof:
        if args.candidate is not None:
            raise ValueError('Source-only bind proof does not accept candidate')
        output.parent.mkdir(parents=True, exist_ok=True)
        return source_bind_proof(output)
    if args.candidate is None:
        raise ValueError('Motion audit requires candidate')
    candidate, seed = args.candidate.resolve(), args.seed.resolve()
    if args.collision_classification:
        if args.prior_inspection is None:
            raise ValueError('Collision classification requires completed prior saved audit')
        output.parent.mkdir(parents=True, exist_ok=True)
        return collision_classification(candidate, output, args.candidate_sha256, args.prior_inspection.resolve())
    if sha(ROLE_PROOF) != ROLE_PROOF_SHA or not json.loads(ROLE_PROOF.read_bytes())['role_reference_proof_passed']:
        raise ValueError('Exact read-only source-frame role contradiction proof required')
    if sha(_both_guard_path) != BOTH_GUARD_SHA:
        raise ValueError('Frozen original BOTH-bind physical guard changed')
    if sha(g.SOURCE) != ORIGINAL_SOURCE_SHA or sha(g.KEY) != ORIGINAL_KEY_SHA:
        raise ValueError('Exact original p14/key source changed')
    if sha(CONTACT_PROVENANCE) != CONTACT_PROVENANCE_SHA:
        raise ValueError('Exact contact-reference provenance receipt changed')
    if sha(SEED) != SEED_SHA:
        raise ValueError('Exact protected R36 seed changed')
    if sha(seed) != args.seed_sha256:
        raise ValueError('Exact supplied native seed hash mismatch')
    recipe = json.loads(args.recipe.read_bytes())
    stow_path, stow_doc, stow_pins = read_stow_reference(recipe)
    prefix_scope = recipe.get('motion_scope') == 'prefix'
    authoring_recipe = None
    if prefix_scope:
        authoring = recipe['full_authoring_recipe']
        authoring_recipe = (REPO / authoring['path']).resolve()
        if not authoring_recipe.is_relative_to(REPO) or sha(authoring_recipe) != authoring['sha256']:
            raise ValueError('Prefix full authoring recipe pin mismatch')
    candidate_before = sha(candidate)
    if args.candidate_sha256 is not None and candidate_before != args.candidate_sha256:
        raise ValueError('Exact supplied candidate hash mismatch')
    recipe_before = sha(args.recipe)
    frozen_paths = tuple(dict.fromkeys((g.SOURCE, g.KEY, SEED, seed, args.recipe,
                         _both_guard_path, R34 / 'case.json', R34 / 'reference/guard_upper_body.py',
                         R34 / 'reference/inspect_initial.py', A / 'dig_arm_push_r26/arm_solver.py',
                         A / 'dig_arm_push_r26/validate_cycle.py', Path(__file__),
                         A / 'dig_complete_r36_motion/inspect_saved_motion.py',
                         R34 / 'out/source_comparison.json',
                         A / 'dig_pose_r31/reference/inspect_static_pair.py',
                         A / 'dig_initial_pose_r33/reference/inspect_initial_pose.py',
                         A / 'dig_initial_pose_r33/reference/initial_workspace_audit.py',
                         A / 'dig_thrust_r30/reference/inspect_motion.py',
                         A / 'dig_arm_push_r26/contact_path.py',
                         ROLE_PROOF, H / 'inspect_motion.py', H / 'inspect_role_reference.py',
                         H / 'out/independent_r_mechanical.json',
                         CONTACT_PROVENANCE, H / 'out/independent_prefix_e.json',
                         H / 'out/independent_prefix_e_grip_reference.json') +
                         ((authoring_recipe,) if authoring_recipe is not None else ()) +
                         ((stow_path,) + tuple(stow_pins) if stow_path is not None else ()) +
                         (H / 'inspect_motion_tool_roles.py',)))
    frozen_inputs = {p: sha(p) for p in frozen_paths}
    case = json.loads((R34 / 'case.json').read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
    rig = bpy.data.objects[g.RIG_NAME]
    key = json.loads(g.KEY.read_bytes())
    guard = BothBindHingeGuard(rig, key)
    if guard.policy_receipt()['policy_sha256'] != ORIGINAL_POLICY_SHA:
        raise ValueError('Original physical policy/caps changed')
    anatomical_palm_axes = {s: g.hand_axes(rig, s)[2].copy() for s in 'lr'}
    original_soil_relative = Matrix(key['shovel']).inverted() @ Matrix(key['soil'])
    source_assets = c.capture_assets()
    containment_source = inspection.source_forearm_clearance(case)
    source_skin = {s: crossed(c.evaluated_triangles(['Male_Peasant_Arms'], rig, s, distal=True),
                               c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)) for s in 'lr'}
    W, pb = rig.matrix_world.copy(), rig.pose.bones
    source_feet = {s: (W @ pb['foot_' + s].matrix).copy() for s in 'lr'}
    original_source_spine02 = (W @ pb['spine_02'].matrix).copy()
    original_source_mount = original_source_spine02.inverted() @ bpy.data.objects[SHIELD].matrix_world
    declared_mount, stow_validation = (original_source_mount.copy(), None)
    if stow_doc is not None:
        declared_mount, stow_validation = validate_stow_mount(stow_doc, original_source_mount, original_source_spine02)
    literal_p14_G = {s: bpy.data.objects[TOOL].matrix_world.inverted() @
                     (W @ pb['hand_' + s].matrix) for s in 'lr'}
    source_knees = {}
    source_leg_lengths = {}
    for s in 'lr':
        hip, knee, ankle = [(W @ pb[n + '_' + s].matrix).translation for n in ('thigh', 'calf', 'foot')]
        source_knees[s] = (knee - hip).cross(ankle - knee).normalized()
        source_leg_lengths[s] = [(knee - hip).length, (ankle - knee).length]
    bpy.ops.wm.open_mainfile(filepath=str(SEED))
    canonical_rig = bpy.data.objects[g.RIG_NAME]
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    canonical_tool = bpy.data.objects[TOOL].matrix_world.copy()
    canonical_G = {s: canonical_tool.inverted() @ (canonical_rig.matrix_world @ canonical_rig.pose.bones['hand_' + s].matrix) for s in 'lr'}
    canonical_assets = c.capture_assets()
    canonical_bindings = inspection.deformation_bindings()
    if seed != SEED.resolve():
        bpy.ops.wm.open_mainfile(filepath=str(seed))
    rig, scene = bpy.data.objects[g.RIG_NAME], bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    W, pb = rig.matrix_world.copy(), rig.pose.bones
    seed_assets = c.capture_assets()
    seed_bindings = inspection.deformation_bindings()
    if seed_assets != canonical_assets or seed_bindings != canonical_bindings:
        raise ValueError('Corrected seed changed protected historical R36 assets/rest/deformation bindings')
    seed_basis = {p.name: p.matrix_basis.copy() for p in pb}
    seed_tool = bpy.data.objects[TOOL].matrix_world.copy()
    seed_tool_gram = seed_tool.to_3x3().transposed() @ seed_tool.to_3x3()
    seed_tool_det = seed_tool.to_3x3().determinant()
    G = {s: seed_tool.inverted() @ (W @ pb['hand_' + s].matrix) for s in 'lr'}
    if any(c.matrix_error(G[s], canonical_G[s])[2] > 2e-5 for s in 'lr'):
        raise ValueError('Corrected seed altered immutable full historical R36 hand/tool G')
    locked_tool_palm_normals = {s: (G[s].to_3x3() @ anatomical_palm_axes[s]).normalized() for s in 'lr'}
    seed_guard_audit = guard.audit(rig)
    seed_skin = {s: crossed(c.evaluated_triangles(['Male_Peasant_Arms'], rig, s, distal=True),
                             c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)) for s in 'lr'}
    seed_geometry = geometry(rig, source_skin)
    mount = declared_mount.copy()
    seed_head = {n: pb[n].matrix_basis.to_quaternion().copy() for n in ('neck_01', 'Head')}
    base_head_world = W @ pb['Head'].matrix
    base_eye = base_head_world @ Vector((0, .09, 0))
    initial_target = seed_tool @ Vector((0, 0, 1.18))
    gaze_local = base_head_world.to_3x3().inverted() @ (initial_target - base_eye).normalized()
    seed_axis = seed_tool.to_3x3().col[2].normalized()
    literal_p14_contact_diagnostic = {s: {'matrix_error': c.matrix_error(G[s], literal_p14_G[s]),
                                         'relative_transform': [vec(r) for r in G[s] @ literal_p14_G[s].inverted()]}
                                     for s in 'lr'}
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    rig, scene = bpy.data.objects[g.RIG_NAME], bpy.context.scene
    candidate_assets = c.capture_assets()
    failure_frames = defaultdict(set)
    first_failures = {}
    maxima, minima = {}, {}

    def fail(name, frame, detail=None):
        if name not in first_failures:
            evidence = detail
            if isinstance(detail, list) and (len(detail) > 3 or any(isinstance(v, (dict, list)) for v in detail)):
                evidence = {'count': len(detail)}
            elif isinstance(detail, dict) and 'new_inside_centerline_sample_ids' in detail:
                evidence = {k: len(v) if isinstance(v, list) else v for k, v in detail.items()}
            print('INDEPENDENT_FIRST_REFUSAL', json.dumps({'check': name, 'frame': frame,
                  'evidence': evidence}), flush=True)
        failure_frames[name].add(frame)
        first_failures.setdefault(name, {'frame': frame, 'detail': detail})

    def maximum(name, value, frame):
        value = float(value)
        if not math.isfinite(value):
            fail('Nonfinite ' + name, frame, value)
        if name not in maxima or value > maxima[name]['value']:
            maxima[name] = {'value': value, 'frame': frame}

    def minimum(name, value, frame):
        value = float(value)
        if not math.isfinite(value):
            fail('Nonfinite ' + name, frame, value)
        if name not in minima or value < minima[name]['value']:
            minima[name] = {'value': value, 'frame': frame}

    for refusal in seed_guard_audit['failures']:
        fail('Native protected seed/' + refusal.get('side', '') + '/' + refusal['check'], None, refusal)

    preserved_assets = {'original_p14': [], 'protected_r36': []}
    for name, source in (('original_p14', source_assets), ('protected_r36', seed_assets)):
        for obj, expected in source['meshes'].items():
            actual = candidate_assets['meshes'].get(obj)
            equal = actual == expected
            preserved_assets[name].append({'object': obj, 'equal': equal,
                                          'expected_sha256': expected['sha256'],
                                          'actual_sha256': actual['sha256'] if actual else None})
            if not equal:
                fail('Protected mesh/weights/UVs changed ' + name + '/' + obj, None)
        if candidate_assets['rest'] != source['rest']:
            fail('Protected rest skeleton changed ' + name, None)
    additions = sorted(set(candidate_assets['meshes']) - set(seed_assets['meshes']))
    binding_checks = inspection.compare_bindings(seed_bindings)
    if not binding_checks['passed']:
        fail('Original deformation parent/modifier/local bindings changed', None, binding_checks)
    recipe_binding_properties = {'hoplite_motion_recipe_sha256': scene.get('hoplite_motion_recipe_sha256'),
                                 'hoplite_cycle_sha256': scene.get('hoplite_cycle_sha256')}
    bound_recipe = recipe_binding_properties['hoplite_motion_recipe_sha256']
    if bound_recipe is None:
        bound_recipe = recipe_binding_properties['hoplite_cycle_sha256']
    if scene.get('hoplite_motion_scope') not in (None, recipe.get('motion_scope', 'complete_loop')):
        fail('Saved scene motion scope differs from supplied recipe', None,
             {'saved': scene.get('hoplite_motion_scope'), 'recipe': recipe.get('motion_scope', 'complete_loop')})
    expected_bound_recipe = sha(authoring_recipe) if prefix_scope else sha(args.recipe)
    if bound_recipe != expected_bound_recipe:
        fail('Saved scene bound recipe mismatch', None, {'actual': bound_recipe, 'expected': expected_bound_recipe, 'prefix_review_recipe_is_timing_only': prefix_scope})
    fps = scene.render.fps / scene.render.fps_base
    start, end = scene.frame_start, scene.frame_end
    expected_end = int(round(recipe['duration'] * recipe['fps'])) + 1
    if start != 1 or end != expected_end or abs(fps - recipe['fps']) > 1e-6:
        fail('Saved action duration/fps differs from recipe', None,
             {'saved': [start, end, fps], 'expected': [1, expected_end, recipe['fps']]})
    sample_end = min(end, args.max_frame) if args.max_frame is not None else end
    if sample_end < start:
        raise ValueError('Requested sample cutoff precedes saved frame_start; no empty checks permitted')
    complete_scope_coverage = args.max_frame is None and start == 1 and end == expected_end
    complete_coverage = complete_scope_coverage and not prefix_scope
    key_coverage = []
    expected_native_frames = [start + .5 * j for j in range(2 * (end - start) + 1)]
    expected_native_set = set(expected_native_frames)
    for owner in (rig, bpy.data.objects[TOOL], bpy.data.objects[SHIELD], bpy.data.objects[SOIL]):
        action = owner.animation_data.action if owner.animation_data else None
        row = {'object': owner.name, 'action': action.name if action else None,
               'expected_native_keys_per_curve': len(expected_native_frames), 'curves': []}
        if action is None:
            fail('No saved native action/' + owner.name, None)
        else:
            for curve in action.fcurves:
                frames = [float(k.co.x) for k in curve.keyframe_points]
                actual_set = set(round(f * 2) / 2 for f in frames)
                complete = (len(frames) == len(expected_native_frames) and actual_set == expected_native_set
                            and all(abs(f * 2 - round(f * 2)) <= 2e-4 for f in frames))
                linear = all(k.interpolation == 'LINEAR' for k in curve.keyframe_points)
                row['curves'].append({'data_path': curve.data_path, 'array_index': curve.array_index,
                                      'key_count': len(frames), 'full_half_coverage': complete, 'linear': linear})
                if not complete:
                    fail('Saved native curve lacks full/half keys/' + owner.name + '/' + curve.data_path,
                         None, {'array_index': curve.array_index, 'count': len(frames)})
                if not linear:
                    fail('Saved native curve is not explicitly linear/' + owner.name + '/' + curve.data_path,
                         None, {'array_index': curve.array_index})
        key_coverage.append(row)
    samples, mesh_rows, previous = [], [], None
    legacy_world_up_role_frames = []
    start_basis, end_basis = None, None
    loop_tools = {}
    blade_phase_frames = {start, end} | {int(round(t * fps)) + start for t in declared_phase_times(recipe).values()}
    blade_leg_rows = []
    tracked_names = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head',
                     'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r',
                     'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r',
                     'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r')
    for index in range(int(round((sample_end - start) * 2)) + 1):
        frame = start + index * .5
        scene.frame_set(int(frame), subframe=frame % 1)
        bpy.context.view_layer.update()
        W, pb = rig.matrix_world.copy(), rig.pose.bones
        tool = bpy.data.objects[TOOL].matrix_world.copy()
        if index == 0:
            # Only the motion/gaze baseline follows the expressly authorized new start.
            # Original physical guard, p14 assets and pinned grips remain unchanged.
            seed_head = {n: pb[n].matrix_basis.to_quaternion().copy() for n in ('neck_01', 'Head')}
            base_head_world = W @ pb['Head'].matrix
            base_eye = base_head_world @ Vector((0, .09, 0))
            gaze_local = base_head_world.to_3x3().inverted() @ (tool @ Vector((0, 0, 1.18)) - base_eye).normalized()
            seed_axis = tool.to_3x3().col[2].normalized()
        tool_gram = tool.to_3x3().transposed() @ tool.to_3x3()
        tool_gram_error = max(abs(tool_gram[r][j] - seed_tool_gram[r][j]) for r in range(3) for j in range(3))
        maximum('rigid_tool_gram_element_error', tool_gram_error, frame)
        if tool_gram_error > 2e-5 or tool.to_3x3().determinant() * seed_tool_det <= 0:
            fail('Shovel stretch/shear/reflection instead of rigid movement', frame, tool_gram_error)
        t = (frame - 1) / fps
        audit = guard.audit(rig)
        for failure in audit['failures']:
            fail('Native guard/' + failure.get('side', '') + '/' + failure['check'], frame, failure)
        hands, actual_G = {}, {}
        for s in 'lr':
            actual_G[s] = tool.inverted() @ (W @ pb['hand_' + s].matrix)
            hands[s] = c.matrix_error(actual_G[s], G[s])
            maximum('complete_' + s + '_grasp_matrix_error', hands[s][2], frame)
            if hands[s][2] > 2e-5:
                fail('Complete immutable tool-relative grasp changed ' + s, frame, hands[s])
        # Preserve the rejected global-up convention as a diagnostic. Under/over
        # preservation is established by the entire immutable hand/tool G above,
        # plus original anatomical palm normals in the actual shovel frame.
        if audit['arms']['l']['wrist']['palm_up'] <= 0 or audit['arms']['r']['wrist']['palm_up'] >= 0:
            legacy_world_up_role_frames.append(frame)
        tool_frame_role_normals = {}
        for s in 'lr':
            normal = (actual_G[s].to_3x3() @ anatomical_palm_axes[s]).normalized()
            reference = locked_tool_palm_normals[s]
            angle = math.degrees(math.atan2(normal.cross(reference).length, normal.dot(reference)))
            maximum('tool_frame_palm_normal_error_deg/' + s, angle, frame)
            tool_frame_role_normals[s] = {'actual': vec(normal), 'locked': vec(reference), 'error_deg': angle}
        feet, knees = {}, {}
        for s in 'lr':
            feet[s] = c.matrix_error(W @ pb['foot_' + s].matrix, source_feet[s])
            maximum('source_' + s + '_foot_matrix_error', feet[s][2], frame)
            if feet[s][2] > 2e-5:
                fail('Original planted foot changed ' + s, frame, feet[s])
            hip, knee, ankle = [(W @ pb[n + '_' + s].matrix).translation for n in ('thigh', 'calf', 'foot')]
            cross = (knee - hip).cross(ankle - knee)
            flex = math.degrees((knee - hip).angle(ankle - knee))
            alignment = source_knees[s].dot(cross.normalized()) if cross.length > 1e-8 else -1
            lengths = [(knee - hip).length, (ankle - knee).length]
            length_error = max(abs(v - e) for v, e in zip(lengths, source_leg_lengths[s]))
            knees[s] = {'flexion_deg': flex, 'source_forward_plane_alignment': alignment,
                        'length_error_m': length_error}
            minimum(s + '_knee_flexion_deg', flex, frame)
            maximum(s + '_knee_flexion_deg', flex, frame)
            minimum(s + '_source_knee_plane_alignment', alignment, frame)
            if not 4 <= flex <= 135 or alignment <= 0 or length_error > 2e-5:
                fail('Source signed knee or leg length ' + s, frame, knees[s])
        actual_shield_world = bpy.data.objects[SHIELD].matrix_world.copy()
        actual_shield_mount = (W @ pb['spine_02'].matrix).inverted() @ actual_shield_world
        shield_error = c.matrix_error(actual_shield_mount, mount)
        shield_original_error = c.matrix_error(actual_shield_mount, original_source_mount)
        maximum('declared_shield_mount_matrix_error', shield_error[2], frame)
        # Original source deviation stays original-source evidence. It never
        # acquires a pass label simply because a new prop reference is declared.
        maximum('shield_mount_matrix_error', shield_original_error[2], frame)
        if shield_error[2] > 2e-5:
            fail('Rigid shield mount differs from exact declared reference', frame, shield_error)
        head_angles = {n: qangle(seed_head[n], pb[n].matrix_basis.to_quaternion()) for n in seed_head}
        for n, angle in head_angles.items():
            maximum(n + '_rotation_from_initial_deg', angle, frame)
        if sum(head_angles.values()) > recipe.get('head_tracking_max_deg', 14) + .002:
            fail('Head tracking exceeds declared total local turn', frame, head_angles)
        head = W @ pb['Head'].matrix
        target = tool @ Vector((0, 0, 1.18))
        gaze_error = math.degrees((head.to_3x3() @ gaze_local).angle(target - head @ Vector((0, .09, 0))))
        maximum('baseline_relative_shovel_gaze_error_deg', gaze_error, frame)
        blade = inspection.blade_surface()
        blade_min = min(v.z for v in blade['verts'])
        blade_center = Vector(blade['cutting_edge']['midpoint_world_m'])
        soil = bpy.data.objects[SOIL]
        soil_points = world_mesh_points(SOIL)
        soil_bottom = min(v.z for v in soil_points)
        soil_rel = tool.inverted() @ soil.matrix_world
        soil_attachment_error = c.matrix_error(soil_rel, original_soil_relative)
        axis = tool.to_3x3().col[2].normalized()
        minimum('actual_blade_minimum_z_m', blade_min, frame)
        maximum('shaft_pitch_from_ground_deg', math.degrees(math.asin(-axis.z)), frame)
        minimum('shaft_pitch_from_ground_deg', math.degrees(math.asin(-axis.z)), frame)
        if axis.z >= 0:
            fail('Bladeward shaft no longer down', frame, vec(axis))
        quats = {p.name: p.matrix_basis.to_quaternion().copy() for p in pb}
        positions = {n: (W @ pb[n].matrix).translation.copy() for n in tracked_names}
        if previous is not None:
            dt = (frame - previous['frame']) / fps
            for n in quats:
                velocity = qangle(previous['quats'][n], quats[n]) / dt
                maximum('native_rotation_speed_deg_s/' + n, velocity, frame)
                # Existing solver's 4-degree/60Hz review target, scaled to dt.
                if velocity > 240.001:
                    fail('Native rotation continuity exceeds 4deg per60Hz/' + n, frame, velocity)
            for s in 'lr':
                for field in ('extension', 'deviation_radial', 'supination'):
                    delta = audit['arms'][s]['wrist'][field] - previous['arms'][s]['wrist'][field]
                    maximum('wrist_change_deg_s/' + s + '/' + field, abs(delta) / dt, frame)
                    if abs(delta) / dt > 360.001:
                        fail('Wrist discontinuity/' + s + '/' + field, frame, delta / dt)
                for field in ('native_lowerarm_axial_deg', 'native_hand_axial_deg'):
                    delta = (audit['arms'][s][field] - previous['arms'][s][field] + 180) % 360 - 180
                    maximum('native_twist_change_deg_s/' + s + '/' + field, abs(delta) / dt, frame)
                    if abs(delta) / dt > 360.001:
                        fail('Native twist discontinuity/' + s + '/' + field, frame, delta / dt)
                speed = (positions['lowerarm_' + s] - previous['positions']['lowerarm_' + s]).length / dt
                maximum('elbow_world_speed_m_s/' + s, speed, frame)
                if speed > 2.40001:
                    fail('Elbow discontinuity/' + s, frame, speed)
        previous = {'frame': frame, 'quats': quats, 'positions': positions, 'arms': audit['arms']}
        arms = {s: compact_arm(audit['arms'][s]) for s in 'lr'}
        torso = Matrix(audit['moving_torso_frame_columns_left_back_up'])
        for s in 'lr':
            S, E, Wr = [Vector(arms[s][field]) for field in ('S_world_m', 'E_world_m', 'W_world_m')]
            arms[s]['elbow_relative_shoulder_world_m'] = vec(E - S)
            arms[s]['wrist_relative_shoulder_world_m'] = vec(Wr - S)
            arms[s]['elbow_relative_shoulder_moving_torso_m'] = vec(torso.inverted() @ (E - S))
            arms[s]['wrist_relative_shoulder_moving_torso_m'] = vec(torso.inverted() @ (Wr - S))
        row = {'frame': frame, 't': t, 'phase': recipe_phase(t, recipe),
               'native_guard_passed': audit['passed'], 'grasp_errors': hands,
               'actual_tool_relative_grasp_matrices': {s: [vec(r) for r in actual_G[s]] for s in 'lr'},
               'original_anatomical_tool_frame_palm_normals': tool_frame_role_normals,
               'feet_errors': feet, 'knees': knees, 'shield_error': shield_error,
               'shield_original_p14_mount_error': shield_original_error,
               'actual_shield_spine02_mount_matrix': [vec(r) for r in actual_shield_mount],
               'arms': arms,
               'pelvis_world_m': vec(positions['pelvis']),
               'chest_world_m': vec(positions['spine_03']),
               'actual_blade_minimum_z_m': blade_min, 'actual_blade_edge_world_m': vec(blade_center),
               'shaft_bladeward_axis_world': vec(axis),
               'nominal_tip_world_m': vec(tool @ Vector((0, 0, 1.3))),
               'handle_top_world_m': vec(tool @ Vector((0, 0, 0))),
               'lower_hand_fulcrum_world_m': vec(tool @ G['l'].translation),
               'soil_visible': not soil.hide_render, 'soil_scale': vec(soil.scale),
               'soil_world_m': vec(soil.matrix_world.translation), 'soil_bottom_world_z_m': soil_bottom,
               'soil_tool_relative_position_m': vec(soil_rel.translation),
               'soil_attachment_position_error_m': soil_attachment_error[0],
               'soil_attachment_orientation_error_deg': soil_attachment_error[1],
               'soil_attachment_full_matrix_error': soil_attachment_error[2],
               'soil_world_matrix': [vec(r) for r in soil.matrix_world],
               'head_neck_from_initial_deg': head_angles, 'baseline_relative_gaze_error_deg': gaze_error}
        samples.append(row)
        if frame == start:
            start_basis = {p.name: p.matrix_basis.copy() for p in pb}
            loop_tools['start'] = tool.copy()
        if frame == end:
            end_basis = {p.name: p.matrix_basis.copy() for p in pb}
            loop_tools['end'] = tool.copy()
        if not args.mechanical_only and frame % 1 == 0 and (int(frame - start) % args.geometry_stride == 0 or frame == end):
            geo = geometry(rig, source_skin, seed_skin)
            enclosure = inspection.candidate_forearm_clearance(case, containment_source)
            containment = {s: enclosure['source_identity_comparisons'][s] for s in 'lr'}
            mesh_rows.append({'frame': frame, 'geometry': geo, 'forearm_containment': containment})
            for kind in ('crossing', 'coplanar_overlap', 'touching', 'degenerate'):
                if geo['shield_cuirass']['narrow_phase'][kind]:
                    fail('Actual shield/cuirass contact/' + kind, frame, geo['shield_cuirass']['narrow_phase'][kind])
            maximum('actual_shield_cuirass_crossing_pairs', geo['shield_cuirass']['narrow_phase']['crossing'], frame)
            for s in 'lr':
                if geo[s]['new_skin_faces_vs_original']:
                    fail('Actual arm-mesh/cuirass source-new contacts ' + s, frame,
                         geo[s]['new_skin_faces_vs_original'])
                if geo[s]['new_skin_faces_vs_refused_seed']:
                    fail('Additional arm-mesh/cuirass contacts beyond refused seed ' + s, frame,
                         geo[s]['new_skin_faces_vs_refused_seed'])
                maximum('actual_' + s + '_armcoat_crossing_pairs', geo[s]['coat']['crossing'], frame)
                for kind in ('crossing', 'coplanar_overlap', 'touching', 'degenerate'):
                    if geo[s]['shield'][kind]:
                        fail('Actual distal arm/shield contact ' + s + '/' + kind, frame, geo[s]['shield'][kind])
                    if geo[s]['full_arm_shield'][kind]:
                        fail('Actual full side-dominant arm/shield contact ' + s + '/' + kind,
                             frame, geo[s]['full_arm_shield'][kind])
                maximum('actual_full_' + s + '_arm_shield_crossing_pairs', geo[s]['full_arm_shield']['crossing'], frame)
                if not containment[s]['passed']:
                    fail('Source-new forearm enclosure ' + s, frame, containment[s])
        if not args.mechanical_only and frame in blade_phase_frames:
            blade_leg = inspection.blade_leg_geometry(blade)
            pairs = {}
            for name, pair in blade_leg['pairs'].items():
                pairs[name] = {'actual_triangle_test': pair['actual_triangle_test']['narrow_phase'],
                               'conservative_hull_triangle_test': pair['conservative_blade_left_hull_triangle_test']['narrow_phase'],
                               'blade_samples_inside_left_hull': pair['blade_samples_inside_left_hull']['inside_sample_count'],
                               'left_samples_inside_blade_hull': pair['left_samples_inside_blade_hull']['inside_sample_count'],
                               'minimum_sampled_actual_surface_distance_m': pair['minimum_sampled_actual_surface_distance_m'],
                               'selection': pair['selection']}
                for field in ('actual_triangle_test', 'conservative_hull_triangle_test'):
                    if any(pairs[name][field][kind] for kind in ('crossing', 'coplanar_overlap', 'touching', 'degenerate')):
                        fail('Blade/' + name + '/' + field, frame, pairs[name][field])
                for field in ('blade_samples_inside_left_hull', 'left_samples_inside_blade_hull'):
                    if pairs[name][field]:
                        fail('Blade/' + name + '/' + field, frame, pairs[name][field])
            blade_leg_rows.append({'frame': frame, 'pairs': pairs})
        if index % 60 == 0:
            print('INDEPENDENT_PROGRESS', frame, '/', sample_end, 'native_rows', len(samples),
                  'mesh_rows', len(mesh_rows), 'failure_classes', len(failure_frames), flush=True)
    seam = None
    if not prefix_scope and start_basis is not None and end_basis is not None:
        seam_speeds = {n: qangle(end_basis[n].to_quaternion(), start_basis[n].to_quaternion()) / (.5 / fps)
                       for n in start_basis}
        seam = {'native_maximum_matrix_error': max(c.matrix_error(end_basis[n], start_basis[n])[2] for n in start_basis),
                'tool_error': c.matrix_error(loop_tools['end'], loop_tools['start']),
                'native_seam_rotation_speed_deg_s': seam_speeds,
                'old_start_pose_identity_applied': False}
        if max(seam['native_maximum_matrix_error'], seam['tool_error'][2]) > 2e-5:
            fail('Saved first/last loop pose or tool differs', end, seam)
        for n, speed in seam_speeds.items():
            maximum('native_seam_rotation_speed_deg_s/' + n, speed, end)
            if speed > 240.001:
                fail('Native loop seam rotation continuity exceeds original target/' + n, end, speed)
        if samples[0]['soil_visible'] or samples[-1]['soil_visible']:
            fail('Soil remains visible at loop endpoint', end)
    phase_metrics = {}
    for name in declared_phase_times(recipe):
        selected = [r for r in samples if r['phase'] == name]
        if not selected:
            continue
        first, last = selected[0], selected[-1]
        phase_start = max((v for k, v in declared_phase_times(recipe).items() if v < declared_phase_times(recipe)[name]), default=0.0)
        first = max((r for r in samples if r['t'] <= phase_start + 1e-8), key=lambda row: row['t'], default=selected[0])
        metric = {'sample_count': len(selected), 'sampled_time_range_s': [first['t'], last['t']],
                  'blade_low_z_m': min(r['actual_blade_minimum_z_m'] for r in selected),
                  'blade_edge_delta_m': vec(Vector(last['actual_blade_edge_world_m']) - Vector(first['actual_blade_edge_world_m'])),
                  'handle_top_delta_m': vec(Vector(last['handle_top_world_m']) - Vector(first['handle_top_world_m'])),
                  'lower_hand_pivot_delta_m': vec(Vector(last['lower_hand_fulcrum_world_m']) - Vector(first['lower_hand_fulcrum_world_m'])),
                  'pelvis_delta_m': vec(Vector(last['pelvis_world_m']) - Vector(first['pelvis_world_m'])),
                  'right_elbow_delta_m': vec(Vector(last['arms']['r']['E_world_m']) - Vector(first['arms']['r']['E_world_m'])),
                  'right_hand_delta_m': vec(Vector(last['arms']['r']['W_world_m']) - Vector(first['arms']['r']['W_world_m'])),
                  'right_shoulder_delta_m': vec(Vector(last['arms']['r']['S_world_m']) - Vector(first['arms']['r']['S_world_m'])),
                  'right_hand_relative_shoulder_delta_m': vec((Vector(last['arms']['r']['W_world_m']) - Vector(last['arms']['r']['S_world_m'])) - (Vector(first['arms']['r']['W_world_m']) - Vector(first['arms']['r']['S_world_m']))),
                  'right_flexion_change_deg': last['arms']['r']['elbow_flexion_deg'] - first['arms']['r']['elbow_flexion_deg'],
                  'soil_visible_samples': sum(r['soil_visible'] for r in selected)}
        metric['arms'] = {}
        for s in 'lr':
            a, b = first['arms'][s], last['arms'][s]
            fields = ('S_world_m', 'E_world_m', 'W_world_m', 'elbow_relative_shoulder_world_m',
                      'wrist_relative_shoulder_world_m', 'elbow_relative_shoulder_moving_torso_m',
                      'wrist_relative_shoulder_moving_torso_m')
            metric['arms'][s] = {field + '_delta_m': vec(Vector(b[field]) - Vector(a[field])) for field in fields}
            metric['arms'][s]['elbow_flexion_start_end_deg'] = [a['elbow_flexion_deg'], b['elbow_flexion_deg']]
        phase_metrics[name] = metric
        if name == 'shove':
            phase_start_axis = Vector(first['shaft_bladeward_axis_world'])
            world_drive = Vector(metric['right_hand_delta_m']).dot(phase_start_axis)
            arm_drive = Vector(metric['right_hand_relative_shoulder_delta_m']).dot(phase_start_axis)
            metric['axial_drive_reference_world'] = vec(phase_start_axis)
            metric['right_hand_axial_world_drive_m'] = world_drive
            metric['right_hand_shoulder_relative_axial_drive_m'] = arm_drive
            metric['arm_share_of_measured_axial_hand_drive'] = arm_drive / world_drive if abs(world_drive) > 1e-8 else None
    preparation_end = max((r for r in samples if r['t'] <= recipe['phase_times']['ready'] + 1e-8), key=lambda row: row['t'], default=None)
    preparation_metrics = {'baseline_frame': samples[0]['frame'], 'end_frame': preparation_end['frame'],
                           'end_time_s': preparation_end['t'],
                           'pelvis_delta_m': vec(Vector(preparation_end['pelvis_world_m']) - Vector(samples[0]['pelvis_world_m'])),
                           'right_shoulder_delta_m': vec(Vector(preparation_end['arms']['r']['S_world_m']) - Vector(samples[0]['arms']['r']['S_world_m'])),
                           'right_hand_delta_m': vec(Vector(preparation_end['arms']['r']['W_world_m']) - Vector(samples[0]['arms']['r']['W_world_m'])),
                           'blade_edge_delta_m': vec(Vector(preparation_end['actual_blade_edge_world_m']) - Vector(samples[0]['actual_blade_edge_world_m']))} if preparation_end else None
    contact_samples = [r for r in samples if r['actual_blade_minimum_z_m'] <= 2e-5
                       and r['t'] <= recipe['phase_times']['shove'] + 1e-8]
    ground_press = None
    if contact_samples:
        contact = contact_samples[0]
        finish = min(samples, key=lambda r: abs(r['t'] - recipe['phase_times']['shove']))
        zdelta = lambda field: finish[field][2] - contact[field][2]
        hand_deltas = {s: finish['arms'][s]['W_world_m'][2] - contact['arms'][s]['W_world_m'][2] for s in 'lr'}
        shoulder_deltas = {s: finish['arms'][s]['S_world_m'][2] - contact['arms'][s]['S_world_m'][2] for s in 'lr'}
        elbow_deltas = {s: finish['arms'][s]['E_world_m'][2] - contact['arms'][s]['E_world_m'][2] for s in 'lr'}
        ground_press = {'contact_frame': contact['frame'], 'contact_time_s': contact['t'],
                        'contact_actual_blade_low_z_m': contact['actual_blade_minimum_z_m'],
                        'finish_frame': finish['frame'], 'finish_time_s': finish['t'],
                        'finish_actual_blade_low_z_m': finish['actual_blade_minimum_z_m'],
                        'actual_contact_shaft_axis_world': contact['shaft_bladeward_axis_world'],
                        'body_pelvis_z_delta_m': zdelta('pelvis_world_m'),
                        'body_chest_z_delta_m': zdelta('chest_world_m'),
                        'both_hand_z_delta_m': hand_deltas,
                        'both_shoulder_z_delta_m': shoulder_deltas,
                        'both_elbow_z_delta_m': elbow_deltas,
                        'elbow_relative_chest_z_delta_m': {s: elbow_deltas[s] - zdelta('chest_world_m') for s in 'lr'},
                        'hand_relative_shoulder_z_delta_m': {s: hand_deltas[s] - shoulder_deltas[s] for s in 'lr'},
                        'arm_share_of_vertical_hand_drive': {s: (hand_deltas[s] - shoulder_deltas[s]) / hand_deltas[s]
                                                           if abs(hand_deltas[s]) > 1e-8 else None for s in 'lr'},
                        'right_elbow_flexion_start_end_deg': [contact['arms']['r']['elbow_flexion_deg'], finish['arms']['r']['elbow_flexion_deg']],
                        'forearm_vertical_projection_start_end_m': {s: [contact['arms'][s]['W_world_m'][2] - contact['arms'][s]['E_world_m'][2],
                                                                       finish['arms'][s]['W_world_m'][2] - finish['arms'][s]['E_world_m'][2]] for s in 'lr'}}
    if ground_press is not None:
        pressure_axis = Vector(contact['shaft_bladeward_axis_world'])
        ground_press['arms'] = {}
        for s in 'lr':
            a, b = contact['arms'][s], finish['arms'][s]
            fields = ('S_world_m', 'E_world_m', 'W_world_m', 'elbow_relative_shoulder_world_m',
                      'wrist_relative_shoulder_world_m', 'elbow_relative_shoulder_moving_torso_m',
                      'wrist_relative_shoulder_moving_torso_m')
            current = {field + '_delta_m': vec(Vector(b[field]) - Vector(a[field])) for field in fields}
            world_drive = Vector(current['W_world_m_delta_m']).dot(pressure_axis)
            arm_drive = Vector(current['wrist_relative_shoulder_world_m_delta_m']).dot(pressure_axis)
            current['actual_axial_world_hand_drive_m'] = world_drive
            current['shoulder_relative_axial_hand_drive_m'] = arm_drive
            current['arm_share_of_axial_drive'] = arm_drive / world_drive if abs(world_drive) > 1e-8 else None
            ground_press['arms'][s] = current
    if complete_coverage:
        actual_shove_end = min(samples, key=lambda r: abs(r['t'] - recipe['phase_times']['shove']))
        if actual_shove_end['actual_blade_minimum_z_m'] > -.06:
            fail('Actual shove endpoint blade has not entered ground by at least6cm',
                 actual_shove_end['frame'], actual_shove_end['actual_blade_minimum_z_m'])
    if complete_coverage and minima['actual_blade_minimum_z_m']['value'] > -.06:
        fail('Actual blade never enters ground by at least6cm', minima['actual_blade_minimum_z_m']['frame'], minima['actual_blade_minimum_z_m']['value'])
    if complete_coverage and 'lever' in phase_metrics:
        lever = phase_metrics['lever']
        if lever['blade_edge_delta_m'][2] <= 0 or lever['handle_top_delta_m'][2] >= 0:
            fail('Lever sign does not lift blade while lowering handle', None, lever)
        if 'lever_pivot_fraction_l_to_r' not in recipe and 'upper_pivot_lever_deg' not in recipe:
            fail('Full R38 recipe does not explicitly declare the selected lever pivot', None)
        else:
            # R38 upper-pivot is the RIGHT/top grasp station. An optional numeric
            # field merely spells out the same convention; no source grip changes.
            pivot_fraction = float(recipe.get('lever_pivot_fraction_l_to_r', 1.0))
            pivot_translation = recipe.get('lever_pivot_translation_m', [0, 0, 0])
            if not 0 <= pivot_fraction <= 1 or any(abs(float(x)) > 1e-8 for x in pivot_translation):
                fail('Selected lever pivot is not the declared fixed grip-station point', None,
                     {'fraction_l_to_r': pivot_fraction, 'translation_m': pivot_translation})
            lever_start_t = max((v for v in declared_phase_times(recipe).values()
                                 if v < recipe['phase_times']['lever']), default=0)
            first_lever = max((r for r in samples if r['t'] <= lever_start_t + 1e-8), key=lambda r: r['t'])
            lever_rows = [r for r in samples if lever_start_t - 1e-8 <= r['t'] <= recipe['phase_times']['lever'] + 1e-8]
            pivot_at = lambda r: Vector(r['arms']['l']['W_world_m']).lerp(Vector(r['arms']['r']['W_world_m']), pivot_fraction)
            initial_pivot = pivot_at(first_lever)
            largest = max(lever_rows, key=lambda r: (pivot_at(r) - initial_pivot).length)
            displacement = (pivot_at(largest) - initial_pivot).length
            lever['declared_grip_station_pivot'] = {'fraction_l_to_r': pivot_fraction,
                'recipe_declaration': 'lever_pivot_fraction_l_to_r' if 'lever_pivot_fraction_l_to_r' in recipe else 'upper_pivot_lever_deg',
                'first_frame': first_lever['frame'], 'sample_count': len(lever_rows),
                'maximum_actual_pivot_displacement_m': displacement, 'worst_frame': largest['frame'],
                'unchanged_review_tolerance_m': .003}
            if displacement > .003:
                fail('Declared fixed grip-station lever pivot moves', largest['frame'], displacement)
    # Attached load is a rigid source-relative prop with allowed size growth.
    # Check actual saved geometry; a helper's predicted projectile is not evidence.
    release = recipe['soil_release_time']
    full_load_rows = [r for r in samples
                      if recipe['phase_times']['shove'] - 1e-8 <= r['t'] <= release + 1e-8]
    full_load_metric = {'required_sample_count': len(full_load_rows),
        'sampled_time_range_s': [full_load_rows[0]['t'], full_load_rows[-1]['t']] if full_load_rows else None,
        'hidden_frames': [r['frame'] for r in full_load_rows if not r['soil_visible']],
        'maximum_source_relative_full_matrix_error': max((r['soil_attachment_full_matrix_error'] for r in full_load_rows), default=None),
        'scale_or_socket_error_frames': [r['frame'] for r in full_load_rows if r['soil_attachment_full_matrix_error'] > 2e-5]}
    for row in full_load_rows:
        if not row['soil_visible']:
            fail('Full attached soil load hidden between burial and release', row['frame'])
        if row['soil_attachment_full_matrix_error'] > 2e-5:
            fail('Full attached soil load shrinks or leaves original blade socket after burial',
                 row['frame'], row['soil_attachment_full_matrix_error'])
    if complete_coverage and not full_load_rows:
        fail('No complete burial-to-release soil load coverage', None)
    if 'soil_hide_before_reset_s' in recipe:
        hide_t = recipe['duration'] - recipe['soil_hide_before_reset_s']
        for row in samples:
            if row['t'] >= hide_t - 1e-8 and row['soil_visible']:
                fail('Soil still visible during declared reset-hide interval', row['frame'], hide_t)
    attached = [r for r in samples if r['soil_visible'] and r['t'] < release - 1 / fps
                and min(r['soil_scale']) > .03]
    soil_metrics = {'full_load_coverage_burial_through_release': full_load_metric,
                    'declared_release_time_s': release,
                    'declared_hide_start_time_s': (recipe['duration'] - recipe['soil_hide_before_reset_s']) if 'soil_hide_before_reset_s' in recipe else None,
                    'attached_visible_samples': len(attached),
                    'maximum_attached_position_error_m': max((r['soil_attachment_position_error_m'] for r in attached), default=None),
                    'maximum_attached_orientation_error_deg': max((r['soil_attachment_orientation_error_deg'] for r in attached), default=None)}
    for row in attached:
        if row['soil_attachment_position_error_m'] > 2e-5 or row['soil_attachment_orientation_error_deg'] > .005:
            fail('Visible soil load is not rigidly attached to blade', row['frame'],
                 [row['soil_attachment_position_error_m'], row['soil_attachment_orientation_error_deg']])
    flying = [r for r in samples if r['soil_visible'] and r['t'] >= release]
    landed = next((r for r in flying if r['soil_bottom_world_z_m'] <= 2e-5), None)
    soil_metrics['first_actual_ground_impact'] = {k: landed[k] for k in ('frame', 't', 'soil_world_m', 'soil_bottom_world_z_m')} if landed else None
    soil_metrics['minimum_visible_flight_bottom_z_m'] = min((r['soil_bottom_world_z_m'] for r in flying), default=None)
    if complete_coverage and not attached:
        fail('No actual visible attached soil load', None)
    if complete_coverage and not landed:
        fail('Visible soil never reaches actual ground impact', None)
    if landed:
        position = Vector(landed['soil_world_m'])
        after = [r for r in flying if r['t'] >= landed['t']]
        soil_metrics['postimpact_maximum_translation_m'] = max((Vector(r['soil_world_m']) - position).length for r in after)
        if soil_metrics['postimpact_maximum_translation_m'] > .001:
            fail('Soil keeps translating after actual ground impact', landed['frame'], soil_metrics['postimpact_maximum_translation_m'])
        below = [r for r in after if r['soil_bottom_world_z_m'] < -.001]
        for row in below:
            fail('Visible released soil penetrates ground', row['frame'], row['soil_bottom_world_z_m'])
    if args.mechanical_only:
        for s in 'lr':
            if seed_geometry[s]['new_skin_faces_vs_original']:
                fail('Actual arm-mesh donor-cloth/cuirass source-new contacts at protected seed ' + s,
                     start, seed_geometry[s]['new_skin_faces_vs_original'])
    failures = [{'check': n, 'frames': sorted(f for f in frames if f is not None),
                 'frame_count': len(frames), 'first': first_failures[n]}
                for n, frames in failure_frames.items()]
    numeric_failures = [r for r in failures if not r['check'].startswith(('Actual arm-mesh donor-cloth/cuirass', 'Actual arm-mesh/cuirass', 'Additional arm-mesh/cuirass'))]
    geometric_failure_prefixes = ('Actual arm-mesh donor-cloth/cuirass', 'Actual arm-mesh/cuirass',
        'Additional arm-mesh/cuirass', 'Source-new forearm enclosure',
        'Actual distal arm/shield contact', 'Actual full side-dominant arm/shield contact',
        'Actual shield/cuirass contact', 'Blade/')
    core_saved_failures = [f for f in failures if not f['check'].startswith(geometric_failure_prefixes)]
    result = {'schema': 'hoplite_r38_independent_saved_declared_stow_motion/1',
              'status': ('PREFIX_MECHANICS_CHECKED_AUTHOR_PENDING' if prefix_scope and not numeric_failures and complete_scope_coverage else ('DIAGNOSTIC_REFUSED' if failures or not complete_coverage else 'PROPOSED_AUTHOR_PENDING')),
              'passed': not failures and complete_coverage and not args.mechanical_only,
              'mechanical_passed': not numeric_failures and complete_coverage,
              'source_joint_grip_continuity_and_soil_mechanics_passed': not core_saved_failures and complete_coverage,
              'core_saved_mechanical_failures': core_saved_failures,
              'prefix_mechanical_passed': prefix_scope and not numeric_failures and complete_scope_coverage,
              'complete_prefix_coverage': prefix_scope and complete_scope_coverage,
              'motion_scope': 'prefix' if prefix_scope else 'complete_loop',
              'recipe_binding': {'scene_properties': recipe_binding_properties, 'scene_bound_sha256': bound_recipe, 'expected_full_authoring_sha256': expected_bound_recipe, 'review_recipe_is_timing_only': prefix_scope},
              'declared_phase_boundaries_s': declared_phase_times(recipe),
              'explicit_unchecked_prefix_phases': ['lever', 'lift', 'toss', 'released_soil_impact', 'recovery', 'loop_seam'] if prefix_scope else [],
              'complete_motion_coverage': complete_coverage,
              'scope': 'Read-only saved native full+half frames. Frozen original p14 BOTH-bind physical guard; exact full historical R36 hand/tool contacts; original fingers/rest/meshes/UV/weights; original feet, signed knees/limb lengths; shield mount; bounded head change; native/wrist/twist/pole continuity. Actual evaluated distal arm/shield/coat, complete side-dominant arms/sleeves against shield (no proximal crop), shield/cuirass surfaces and source-new forearm hull enclosure on every declared full frame. Blade geometry uses original indices32..43. Pixel quality, proximal upperarm/clothing joins, dynamics/forces and game behavior remain separate.',
              'candidate': receipt(candidate), 'script': receipt(Path(__file__)),
              'inputs': [receipt(p) for p in frozen_paths],
              'source_guard': guard.policy_receipt(),
              'reference_roles': {'original_p14': 'Anatomy/rest/fingers/assets/weights/deformation bindings/planted feet/signed knees; original shield spine02 mount retained diagnostically',
                                  'pinned_corrected_both_seed': 'Full historical R36 tool-relative hand transforms G, unchanged through R37/R38',
                                  'motion_start': 'Author-requested high hips and new waist hinge; old first-bone identity gate omitted; exact first/last seam retained',
                                  'shield_prop_mount': 'Explicit pinned unapproved stow reference, or original p14 when absent. Only rigid prop placement may change; original mount deviation remains a diagnostic.'},
              'role_frame_reference': {'proof': receipt(ROLE_PROOF), 'unchanged_full_G_matrix_tolerance': 2e-5,
                                       'primary': 'Original anatomical palm normals, contact station and entire hand orientation in locked corrected-seed shovel-local G',
                                       'legacy_world_up_role_test': 'Retained as rejected-reference diagnostic; world Z sign changes during rigid tool/hand tilt without any regrip',
                                       'legacy_world_up_role_refusal_frames': legacy_world_up_role_frames,
                                       'legacy_world_up_role_refusal_count': len(legacy_world_up_role_frames)},
              'literal_p14_contact_equivalence_passed': all(v['matrix_error'][2] <= 2e-5 for v in literal_p14_contact_diagnostic.values()),
              'literal_p14_contact_discrepancy_diagnostic': literal_p14_contact_diagnostic,
              'original_p14_shield_spine02_mount': [vec(r) for r in original_source_mount],
              'declared_shield_spine02_mount': [vec(r) for r in mount],
              'shield_stow_reference': receipt(stow_path) if stow_path is not None else None,
              'shield_stow_source_validation': stow_validation,
              'original_shield_mount_preserved': maxima['shield_mount_matrix_error']['value'] <= 2e-5,
              'declared_shield_mount_preserved': maxima['declared_shield_mount_matrix_error']['value'] <= 2e-5,
              'primary_locked_tool_relative_grasps': {s: [vec(r) for r in G[s]] for s in 'lr'},
              'old_first_basis_identity_applied': False,
              'seed_guard_audit': seed_guard_audit,
              'preserved_assets': preserved_assets, 'additional_mesh_objects': additions,
              'deformation_bindings': binding_checks,
              'saved_dense_native_key_coverage': key_coverage,
              'saved_frame_range': [start, end], 'fps': fps, 'duration_s': (end - start) / fps,
              'sampled_frame_range': [start, sample_end], 'native_half_frame_sample_count': len(samples),
              'actual_geometry_frame_stride': args.geometry_stride, 'actual_geometry_sample_count': len(mesh_rows),
              'dynamic_equipment_checks_deferred': args.mechanical_only,
              'protected_seed_geometry_refusal': seed_geometry,
              'arm_mesh_contact_classification': 'Legacy new_skin_faces fields select Male_Peasant_Arms. Its nine protected-seed added triangles are MI_Peasant donor clothing. Full-motion Z three-knot classification additionally identifies MI_Regular_Male skin-textured triangles and padded sleeves crossing equipment; future motion contacts are labeled neutral arm-mesh until individually classified. None of these surface/hull findings alone proves broken joints or open shoulder holes. Refusal remains unchanged.',
              'failures': failures, 'maxima': maxima, 'minima': minima,
              'loop_seam': seam, 'loop_check': {'checked': not prefix_scope and seam is not None, 'reason': 'Connected prefix ends at burial; no recovery or loop authored' if prefix_scope else 'Full source and loop gate'}, 'phase_metrics': phase_metrics, 'preparation_metrics': preparation_metrics, 'soil_metrics': soil_metrics,
              'ground_press_metrics': ground_press,
              'soil_attachment_reference': 'Immutable original p14 key soil relative to shovel; the corrected static R36 seed retains an invisible old world soil position which is not a valid new blade-relative load socket.',
              'native_samples': samples, 'actual_equipped_geometry_samples': mesh_rows,
              'blade_left_leg_phase_samples': blade_leg_rows,
              'author_approved': False, 'installed': False,
              'limitations': ['R36 seed remains geometry-refused: its source-new contact identities are RED, never rebased as clear.',
                              'The source-native physical guard is a conservative static task policy sampled across motion, not a clinical guarantee.',
                              'Full-frame geometry stride does not certify unsampled half-frame surfaces. Complete side-dominant upperarm/forearm/hand+sleeve surfaces are checked against shield with no proximal crop; torso/mixed-weight attachment boundaries remain excluded. Proximal arm/coat intentional joins are not certified.',
                              'Gaze is measured relative to the starting look direction; it is not an anatomical eye tracker.',
                              'Animation speed continuity limits are review targets, separate from unchanged physical caps.',
                              'Soil trajectories and blade/lever metrics are measurements; no contact-force physics is asserted.',
                              'R38 prefix mode checks only the saved source-to-burial sequence. Lever/lift/toss/recovery/impact/seam remain explicitly unchecked, and complete_motion_coverage and mechanical_passed remain false.']}
    if sha(candidate) != candidate_before or sha(args.recipe) != recipe_before or sha(seed) != args.seed_sha256:
        raise ValueError('Input changed during read-only inspection')
    if any(sha(p) != digest for p, digest in frozen_inputs.items()):
        raise ValueError('Source/script changed during read-only inspection')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('INDEPENDENT_SAVED_MOTION', json.dumps({'passed': result['passed'],
                                               'mechanical_passed': result['mechanical_passed'],
                                               'complete_motion_coverage': complete_coverage,
                                               'native_samples': len(samples), 'geometry_samples': len(mesh_rows),
                                               'failure_classes': [r['check'] for r in failures],
                                               'receipt': receipt(output)}), flush=True)


if __name__ == '__main__':
    main()
