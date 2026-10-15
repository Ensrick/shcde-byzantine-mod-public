"""Apply only the exact approved R140/R141 material recipes, never source saves."""
import hashlib
import json
from pathlib import Path
import sys


def mesh_digest(obj):
    import numpy as np
    digest = hashlib.sha256()
    for values in [obj.data.vertices] + ([k.data for k in obj.data.shape_keys.key_blocks] if obj.data.shape_keys else []):
        data = np.empty(len(values) * 3, dtype='<f4')
        values.foreach_get('co', data)
        digest.update(data.tobytes())
    for poly in obj.data.polygons:
        digest.update(json.dumps(list(poly.vertices)).encode())
    for row in obj.matrix_world:
        digest.update(json.dumps(list(row)).encode())
    return digest.hexdigest()


def apply(repo, family, key):
    import bpy
    import numpy as np
    repo = Path(repo)
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    protected = {o.name: mesh_digest(o) for o in objects}
    original_slots = {o.name: tuple(o.data.materials) for o in objects}
    allowed = set()
    if family == 'coat':
        sys.path.insert(0, str(repo / 'art/horse/kenchoo_coats/six_coats_r49'))
        import material_coats as coats
        assert key in coats.COATS
        rest = bpy.data.objects[coats.original.BODY]
        body = bpy.data.objects['BR_R89_Display_' + coats.original.BODY]
        assert rest.hide_render and not body.hide_render
        def topology(obj):
            return ([tuple(p.vertices) for p in obj.data.polygons],
                    [tuple(v.uv) for v in obj.data.uv_layers['UVMap'].data],
                    [[(g.group, g.weight) for g in v.groups] for v in obj.data.vertices])
        assert topology(rest) == topology(body), 'Rest/display semantic attributes require matching topology, UVs and weights'
        baseline = rest.data.materials[0]
        seed = baseline.copy()
        seed.name = 'KenchooCoat_R166_Seed_' + key
        report = coats.apply_coat(rest, key, seed)
        if 'source_texture' in report:
            texture = Path(report['source_texture']).resolve()
            assert texture.is_relative_to(repo.resolve())
            report['source_texture'] = texture.relative_to(repo.resolve()).as_posix()
        body.data.materials[0] = rest.data.materials[0]
        if key in coats.PARAMETERS:
            for name in ('R49_Horse_HairZone', 'R49_Horse_MuzzleZone', 'R49_Horse_HoofZone'):
                source = rest.data.attributes[name]
                target = body.data.attributes.get(name) or body.data.attributes.new(name, 'FLOAT', 'POINT')
                values = np.empty(len(source.data), dtype=np.float32)
                source.data.foreach_get('value', values)
                target.data.foreach_set('value', values)
        assert not body.data.materials[0].get('team_colour') and not body.data.materials[0].get('team_color_region')
        allowed.update((rest.name, body.name))
    elif family == 'shield':
        sys.path.insert(0, str(repo / 'art/border_rider/review/sentinel_shields_r141'))
        import material_variants as patterns
        registry = json.loads((repo / patterns.REGISTRY).read_bytes())
        row = next(p for p in registry['patterns'] if p['key'] == key and not p.get('excluded'))
        board = bpy.data.objects[patterns.DISPLAY_BOARD]
        assert not board.hide_render
        original, copied, material, report = patterns.apply(repo, board, row, (1., 1., 1., 1.))
        assert copied.shape_keys is not None or original.shape_keys is None
        allowed.add(board.name)
    else:
        raise ValueError(family)
    assert protected == {o.name: mesh_digest(o) for o in objects}, 'Appearance change altered source geometry, shape-key coordinates or transforms'
    assert all(tuple(o.data.materials) == original_slots[o.name] for o in objects if o.name not in allowed), 'Unrelated material slot changed'
    return dict(family=family, key=key, recipe=report, protected_meshes=len(protected),
                protected_geometry_sha256=hashlib.sha256(json.dumps(protected, sort_keys=True).encode()).hexdigest(),
                original_source_saved=False)
