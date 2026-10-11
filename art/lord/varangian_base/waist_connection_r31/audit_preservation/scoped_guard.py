"""Read-only R31 checks. A declared vertex is bound to a recipe, not exempted.

Call check_signature AND check_states against the exact-SHA frozen R30 source.
These helpers do not establish natural garment motion or author acceptance.
"""
import hashlib
import json
import math
import struct
from array import array

SOURCE_SHA = '160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
SIGNATURE_SHA = '77522f60a0e16bd13177940577f478554e48b28e5cd6da025b32a4566b0dfa53'
SOURCE_SIGNATURE_DIGEST = '0a437ba69bcced503438b951411c2bb8c87ec919b44c0bfe1ab5f2cc886633eb'
SOURCE_STATES_DIGEST = 'd7e8fedb0730ebc777ec2df80443da7ba81f0e0ddb9b95c12fe8b13f37e3146b'
SKIRT = 'Lord_R12_Articulated_Lamellar_Skirt'
TORSO = 'Lord_R14_Lamellar_Torso'
EDITABLE = frozenset([SKIRT, TORSO, 'Lord_R14_Belt', 'Lord_R14_Waist_Cushion'])


class PreservationViolation(ValueError):
    pass


def require(value, message):
    if not value:
        raise PreservationViolation(message)


def canonical(value):
    return json.loads(json.dumps(value, allow_nan=False))


def digest(value):
    return hashlib.sha256(json.dumps(canonical(value), sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def float32(value):
    require(isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value), 'Non-finite/non-numeric weight')
    return struct.unpack('<f', struct.pack('<f', value))[0]


def planned_weights(row):
    result = {name: float32(value) for name, value in row.items()}
    require(all(isinstance(n, str) and n and 0 <= w <= 1 for n, w in result.items()),
            'Invalid planned bone name/weight')
    require(abs(sum(result.values()) - 1) <= 2e-6,
            'Planned skin not normalized within inherited R30 bound')
    return result


def check_plan(plan, expected_plan_digest):
    plan = canonical(plan)
    require(digest(plan) == expected_plan_digest, 'Scope/recipe changed after its freeze')
    require(plan['source_sha256'] == SOURCE_SHA, 'Wrong frozen R30 authority')
    require(plan['signature_sha256'] == SIGNATURE_SHA, 'Wrong full R30 signature')
    require(set(plan['objects']) <= EDITABLE and plan['objects'], 'Undeclared edited object')
    for name, row in plan['objects'].items():
        ids = row['allowed_weight_ids']
        require(ids and all(type(i) is int and i >= 0 for i in ids)
                and ids == sorted(set(ids)), (name, 'Invalid/empty explicit vertex list'))
        require(set(row['expected_weights']) == {str(i) for i in ids},
                (name, 'Every declared vertex needs exact prescribed weights'))
        lower = row.get('lower_front_exception_ids', [])
        require(lower == sorted(set(lower)) and set(lower) <= set(ids),
                (name, 'Invalid explicit lower front list'))
        require(not lower or name == SKIRT, 'Lower-front exception on another mesh')
        evidence = row.get('lower_front_evidence', {})
        require(set(evidence) == {str(i) for i in lower},
                (name, 'Every lower-front exception needs source evidence'))
        for i in lower:
            e = evidence[str(i)]
            require(bool(e.get('reason')) and bool(e.get('measurement_receipt')),
                    (name, i, 'Missing front-defect justification'))
    return plan


def check_signature(original, candidate, plan):
    original, candidate = canonical(original), canonical(candidate)
    require(digest(original) == SOURCE_SIGNATURE_DIGEST, 'Reference signature is not frozen R30')
    require(set(plan['objects']) <= EDITABLE, 'Undeclared edited object')
    require(set(original) == set(candidate), 'Signature categories added/removed')
    changed = {}
    for category, rows in original.items():
        require(set(rows) == set(candidate[category]),
                (category, 'Original objects/data added or removed'))
        changed[category] = {}
        for name, old in rows.items():
            new = candidate[category][name]
            if old == new:
                continue
            require(category == 'meshes' and name in plan['objects'],
                    (category, name, 'Protected signature changed'))
            require(set(old) == set(new), (name, 'Mesh metadata fields changed'))
            fields = [field for field in old if old[field] != new[field]]
            require(fields == ['weights'], (name, fields, 'Only declared skin may change'))
            changed[category][name] = fields
    return changed


def check_states(original, candidate, plan):
    require(digest(original) == SOURCE_STATES_DIGEST, 'Reference states are not frozen R30')
    require(set(plan['objects']) <= EDITABLE, 'Undeclared edited object')
    require(set(original) == set(candidate), 'State capture coverage changed')
    require(set(plan['objects']) <= set(original), 'Missing declared mesh-state coverage')
    result = {}
    for name, before in original.items():
        after = candidate[name]
        require(set(before) == set(after), (name, 'Snapshot fields changed'))
        for field in before:
            if field != 'weights':
                require(after[field] == before[field], (name, field, 'Protected mesh metadata changed'))
        require(len(before['weights']) == len(after['weights']) == len(before['co']),
                (name, 'Vertex coverage changed'))
        row = plan['objects'].get(name, {})
        allowed = set(row.get('allowed_weight_ids', []))
        lower = set(row.get('lower_front_exception_ids', []))
        require(all(i < len(before['co']) for i in allowed), (name, 'Vertex ID out of range'))
        changed = []
        for i, (old, new) in enumerate(zip(before['weights'], after['weights'])):
            if i not in allowed:
                require(new == old, (name, i, 'Skin changed outside explicit recipe'))
                continue
            require(name != TORSO or before['co'][i][2] < 1.12,
                    (name, i, 'Protected upper torso declared editable'))
            if name == SKIRT and before['co'][i][2] <= .80:
                require(i in lower, (name, i, 'Undeclared lower-panel edit'))
            if i in lower:
                require(before['co'][i][2] <= .80, (name, i, 'False lower exception'))
                evidence = row['lower_front_evidence'][str(i)]
                require(evidence['source_co'] == before['co'][i]
                        and evidence['source_weights'] == old,
                        (name, i, 'Exception evidence is not the frozen source vertex'))
            expected = planned_weights(row['expected_weights'][str(i)])
            require(set(expected) <= set(before['groups']), (name, i, 'New bone group'))
            require(new == expected, (name, i, 'Saved weights differ from frozen recipe'))
            if new != old:
                changed.append(i)
        require(set(changed) <= allowed, (name, 'Undeclared weight edit'))
        result[name] = {'changed_weight_ids': changed,
                        'declared_weight_ids': sorted(allowed),
                        'protected_vertices': len(before['co']) - len(allowed),
                        'protected_lower_vertices': sum(p[2] <= .80 and i not in lower
                                                        for i, p in enumerate(before['co']))}
    return result


def check_motion(reference, candidate, original_states, plan, frames,
                 max_error_m=1e-6):
    """Native arrays must cover the same 241 half phases; modified IDs excluded only here.

    Other motion requirements (source arm guards, palm/mace and proposed-front fit)
    remain separate. No new aesthetic tolerance is imposed by this helper.
    """
    import numpy as np
    require(digest(original_states) == SOURCE_STATES_DIGEST, 'Reference states are not frozen R30')
    require(set(plan['objects']) <= EDITABLE, 'Undeclared edited object')
    require(list(frames) == [240 + i * .5 for i in range(241)],
            'Need all 241 established half-frame phases, not sparse integer-only capture')
    require(0 <= max_error_m <= 1e-6, 'Protected motion tolerance exceeds inherited bound')
    require(set(reference) == set(candidate) == set(original_states), 'Native motion coverage changed')
    result = {}
    for name, before in reference.items():
        after = np.asarray(candidate[name]); before = np.asarray(before)
        count = len(original_states[name]['co'])
        require(before.shape == after.shape == (241, count, 3), (name, 'Native motion shape changed'))
        require(np.isfinite(before).all() and np.isfinite(after).all(), (name, 'Nonfinite native geometry'))
        allowed = set(plan['objects'].get(name, {}).get('allowed_weight_ids', []))
        protected = [i for i in range(count) if i not in allowed]
        require(protected or name not in (SKIRT, TORSO),
                (name, 'Empty protected skirt/torso motion complement'))
        if not protected:
            result[name] = {'status': 'NO PROTECTED VERTICES; RECIPE/FIT CHECK REQUIRED',
                            'protected_vertices': 0, 'native_phases': 241}
            continue
        distance = np.linalg.norm(after[:, protected] - before[:, protected], axis=2)
        f, v = np.unravel_index(np.argmax(distance), distance.shape)
        error = float(distance[f, v])
        require(error <= max_error_m, (name, frames[f], protected[v], error,
                                      'Protected native source trajectory changed'))
        result[name] = {'protected_vertices': len(protected), 'native_phases': 241,
                        'max_error_m': error, 'worst_frame': frames[f],
                        'worst_vertex': protected[v]}
    return result


def supplemental_metadata():
    """Call on paired source/candidate and compare exactly; existing hashes omit these."""
    import bpy
    def indices(sequence, field, count):
        data = array('i', [0]) * count
        sequence.foreach_get(field, data)
        return hashlib.sha256(data.tobytes()).hexdigest()
    surface_layout = {mesh.name: {
        'vertex_count': len(mesh.vertices), 'edge_count': len(mesh.edges),
        'edge_indices': indices(mesh.edges, 'vertices', len(mesh.edges) * 2),
        'polygon_loop_starts': indices(mesh.polygons, 'loop_start', len(mesh.polygons)),
        'uv_names': [uv.name for uv in mesh.uv_layers],
        'uv_active_index': mesh.uv_layers.active_index,
        'uv_render_flags': [uv.active_render for uv in mesh.uv_layers]}
        for mesh in bpy.data.meshes}
    shapes = {}
    for mesh in bpy.data.meshes:
        key = mesh.shape_keys
        if key:
            shapes[mesh.name] = {
                'use_relative': key.use_relative, 'eval_time': key.eval_time,
                'reference_key': key.reference_key.name,
                'keys': [{'name': k.name, 'value': k.value, 'mute': k.mute,
                          'relative_key': k.relative_key.name, 'vertex_group': k.vertex_group,
                          'interpolation': k.interpolation, 'slider_min': k.slider_min,
                          'slider_max': k.slider_max} for k in key.key_blocks]}
    images = {}
    packed = {im.name: hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else None
              for im in bpy.data.images}
    for mat in bpy.data.materials:
        if mat.use_nodes:
            images[mat.name] = [{'node': n.name, 'image': n.image.name if n.image else None,
                                'filepath': n.image.filepath if n.image else None,
                                'colorspace': n.image.colorspace_settings.name if n.image else None,
                                'packed_sha256': packed[n.image.name] if n.image else None,
                                'interpolation': n.interpolation, 'extension': n.extension,
                                'projection': n.projection}
                               for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage']
    return {'shape_key_state': shapes, 'material_image_bindings': images,
            'surface_layout': surface_layout}
