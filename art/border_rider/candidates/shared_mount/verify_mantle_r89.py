"""Fresh-file audit of the frozen native cloth display and enabled colliders."""
import sys, json, hashlib
from pathlib import Path
import bpy, numpy as np
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'review/mantle_motion_r89'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    mode = sys.argv[sys.argv.index('--')+1]
    receipt_path = OUT / (mode+'_receipt.json')
    r = json.loads(receipt_path.read_text(encoding='utf-8'))
    candidate = Path(bpy.data.filepath)
    assert sha(candidate) == r['candidate_sha256']
    native = Path(r['native_samples'])
    assert sha(native) == r['native_samples_sha256']
    arrays = np.load(native)['world']
    display = bpy.data.objects['BR_R89_Native_Cloth_Display']
    keys = display.data.shape_keys.key_blocks
    assert len(keys) == len(arrays) == r['native_frame_count']
    max_error = 0.
    for i, key in enumerate(keys):
        coords = np.asarray([tuple(v.co) for v in key.data], dtype=np.float32)
        assert coords.shape == (735, 3) and np.isfinite(coords).all()
        max_error = max(max_error, float(np.abs(coords-arrays[i]).max()))
    assert max_error < 1e-7
    cloth = bpy.data.objects['BR_R89_Mantle_Native'].modifiers.get('R89 fresh native gravity cloth')
    assert cloth and cloth.type == 'CLOTH' and cloth.show_viewport
    assert cloth.settings.effector_weights.wind == 0 and cloth.settings.effector_weights.turbulence == 0
    assert not cloth.settings.use_pressure
    collection = cloth.collision_settings.collection
    assert set(o.name for o in collection.objects) == {x['name'] for x in r['colliders']}
    for o in collection.objects:
        modifiers = [m for m in o.modifiers if m.type == 'COLLISION']
        assert any(m.show_viewport and m.show_render for m in modifiers), o.name
    assert bpy.data.objects['BR_R89_Chest_Clasp'] and bpy.data.objects['BR_R89_Neckline_Closure']
    materials = []
    for m in display.data.materials:
        materials.append(dict(name=m.name, team_colour=bool(m.get('team_colour', False)),
            node_names=[n.name for n in m.node_tree.nodes] if m.use_nodes else []))
    assert any('BR_R58_Team_Tint' in x['node_names'] for x in materials)
    # Frozen motion displays share the source material datablocks and preserve
    # UVs/topology; check the saved file rather than trusting a render appearance.
    protected = []
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if not obj.name.startswith('BR_R89_Display_'):
            continue
        original = bpy.data.objects[obj['source_object']]
        evaluated = original.evaluated_get(deps)
        source_mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=deps)
        assert len(obj.data.polygons) == len(source_mesh.polygons), obj.name
        assert [tuple(p.vertices) for p in obj.data.polygons] == [tuple(p.vertices) for p in source_mesh.polygons], obj.name
        # Original models can use object-linked material overrides. Compare
        # effective slots, not only the underlying source Mesh material table.
        effective=[slot.material for slot in evaluated.material_slots]
        assert [slot.material for slot in obj.material_slots] == effective, (obj.name,
            [slot.material.name if slot.material else None for slot in obj.material_slots],
            [m.name if m else None for m in effective])
        assert len(obj.data.uv_layers) == len(source_mesh.uv_layers), obj.name
        for left, right in zip(obj.data.uv_layers, source_mesh.uv_layers):
            a = np.asarray([tuple(v.uv) for v in left.data], dtype=np.float32)
            b = np.asarray([tuple(v.uv) for v in right.data], dtype=np.float32)
            assert a.shape == b.shape and np.array_equal(a, b), obj.name
        protected.append(obj.name)
        evaluated.to_mesh_clear()
    output = dict(candidate=str(candidate), candidate_sha256=sha(candidate),
        source_receipt_sha256=sha(receipt_path), native_samples_sha256=sha(native),
        exact_saved_native_vertices=True, max_saved_vertex_error_m=max_error,
        native_cloth_samples=len(arrays), material_inventory=materials,
        enabled_collision_objects=len(collection.objects), protected_display_meshes=protected,
        source_uvs_and_material_datablocks_preserved=True, wind=0, turbulence=0,
        visual_acceptance=False, author_review='pending', installed=False)
    (OUT/(mode+'_saved_audit.json')).write_text(json.dumps(output, indent=2), encoding='utf-8')
    print('## R89 fresh-file native cloth coordinates and enabled colliders verified', mode, flush=True)

if __name__ == '__main__':
    main()
