"""Pure, typed single-cape addition guard; all pre-existing fields stay exact.

The whitelist removes specific newly named rows, never an existing cloak/body
object or an entire category. This module has no Blender import or scene writes.
"""
import copy
import hashlib
import json


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
                                     allow_nan=False).encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def normalize_state(source, candidate, names):
    require(set(names) == {'object', 'mesh', 'key', 'action'}, 'Exact four addition names required')
    require(all(isinstance(v, str) and v for v in names.values()), 'Nonempty addition names required')
    require(len(set(names.values())) == 4, 'New object/mesh/Key/action names must be distinct')
    result = copy.deepcopy(candidate)
    # Object-keyed vs native mesh-datablock-keyed categories are intentionally
    # explicit. Key datablock and binding get their own supplemental audit.
    removals = [
        (('signature', 'meshes'), names['object']),
        (('signature', 'bindings'), names['object']),
        (('signature', 'actions'), names['action']),
        (('modifiers',), names['object']),
        (('slots',), names['object']),
        (('attributes',), names['mesh']),
        (('supplement', 'surface_layout'), names['mesh']),
        (('supplement', 'shape_key_state'), names['mesh']),
    ]
    added = {}
    for path, name in removals:
        old, new = source, result
        for field in path:
            require(field in old and field in new, ('Missing state category', path))
            old, new = old[field], new[field]
        require(name not in old, ('Addition collides with protected source', path, name))
        require(name in new, ('Missing prescribed new row', path, name))
        added['/'.join(path)] = copy.deepcopy(new.pop(name))
    require(digest(source) == digest(result), 'Existing R34 native state changed or undeclared data added')
    return added


def protect_state(source, candidate, names, expected_addition=None):
    added = normalize_state(source, candidate, names)
    if expected_addition is not None:
        require(digest(added) == digest(expected_addition), 'New replay fields differ from frozen build recipe')
    return {'existing_R34_state': 'EXACT',
            'added_rows_sha256': digest(added), 'added_rows': added}


def protect_motion(source, candidate):
    require(set(source) == set(candidate), 'Motion schema changed')
    require(source['frames'] == [240 + i * .5 for i in range(241)], 'Incomplete source carry authority')
    require(len(source['phase_sha256']) == 241, 'Incomplete source motion hashes')
    require(source == candidate, 'Actual original world vertices/normals/topology/rig/mace/assignment motion changed')
    return {'phases': 241, 'visible_meshes': len(source['evaluated_counts']),
            'rigs': len(source['all_rigs']), 'complete_original_motion': 'BIT EXACT'}


def protect_extra(source, candidate, names):
    """Pair-captured inventories/bindings protect objects omitted by old helper."""
    result = copy.deepcopy(candidate)
    obj = result['objects'].get(names['object'], {})
    require(obj.get('type') == 'MESH' and obj.get('data') == names['mesh']
            and obj.get('shape_keys') == names['key'], 'New object/mesh/Key linkage differs')
    require(result['animation'].get('Object:' + names['object']) is None
            and result['animation'].get('Mesh:' + names['mesh']) is None, 'New object/mesh actor clocks')
    ad = result['animation'].get('Key:' + names['key'])
    require(isinstance(ad, dict) and ad.get('action') == names['action']
            and not ad.get('nla') and not ad.get('drivers'), 'New Key action binding absent/modified')
    allowed = {'objects': names['object'], 'meshes': names['mesh'],
               'shape_keys': names['key'], 'actions': names['action']}
    require(set(source) == set(result), 'Extended state schema changed')
    for category, name in allowed.items():
        require(category in result['inventory'] and category in source['inventory'], category)
        require(name not in source['inventory'][category], ('New data name existed', name))
        require(result['inventory'][category].count(name) == 1, ('Missing/duplicate new data', name))
        result['inventory'][category].remove(name)
    for field, name in [('objects', names['object']), ('animation', 'Object:' + names['object']),
                        ('animation', 'Mesh:' + names['mesh']), ('animation', 'Key:' + names['key']),
                        ('actions', names['action'])]:
        require(name not in source[field] and name in result[field], ('Missing new metadata', field, name))
        result[field].pop(name)
    scene_links = collection_links = 0
    for category in ['scenes', 'collections']:
        for name, row in result[category].items():
            if names['object'] in row['objects']:
                require(row['objects'].count(names['object']) == 1, ('Duplicate membership', category, name))
                row['objects'].remove(names['object'])
                if category == 'scenes':
                    scene_links += 1
                else:
                    collection_links += 1
    require(scene_links == 1 and collection_links == 1, 'New cape must be linked once in original scene/collection')
    require(digest(source) == digest(result), 'Existing object clocks/visibility/empty transforms/scene/inventory changed')
    return {'complete_ID_inventory_existing_object_clocks_scene': 'EXACT',
            'addition': allowed}
