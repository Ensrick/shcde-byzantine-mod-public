"""R89b fresh-file audit of the saved R89 raw and loop cloth scenes.

Supersedes verify_mantle_r89.py, which stopped on the Arms display because it
compared original material datablocks with the depsgraph's evaluated copies
(same names, different pointers). Here each display slot must be the very
datablock the original source object uses (evaluated slot `.original` and the
original object's effective slot), and its node/image signature is recorded.
Every other guard of verify_mantle_r89.py is kept.

    run_blender.ps1 -Blend <riding_full_cycles6.blend> -Script verify_mantle_r89b.py -ScriptArgs riding_shot
    run_blender.ps1 -Blend <riding_loop_fit.blend>     -Script verify_mantle_r89b.py -ScriptArgs riding_loop
"""
import sys, json, hashlib
from pathlib import Path
import bpy, numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from idle_padded_r6 import material_signature
OUT = HERE.parents[1] / 'review/mantle_motion_r89'
RAW = 'BR_R89_Native_Cloth_Display'
# Optional second script argument: another review folder (R92 mantle_round_r92).
if '--' in sys.argv and len(sys.argv) > sys.argv.index('--')+2:
    OUT = HERE.parents[1] / 'review' / sys.argv[sys.argv.index('--')+2]

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def key_error(obj, arrays):
    keys = obj.data.shape_keys.key_blocks
    assert len(keys) == len(arrays), (obj.name, len(keys), len(arrays))
    worst = 0.
    for i, key in enumerate(keys):
        coords = np.empty(len(key.data)*3, dtype=np.float32)
        key.data.foreach_get('co', coords)
        coords = coords.reshape(-1, 3)
        assert coords.shape == (735, 3) and np.isfinite(coords).all(), (obj.name, i)
        worst = max(worst, float(np.abs(coords-arrays[i]).max()))
    assert worst < 1e-7, (obj.name, worst)
    return worst

def image_signature(mat):
    rows = []
    for n in mat.node_tree.nodes:
        image = getattr(n, 'image', None)
        if image is None:
            continue
        packed = image.packed_file
        rows.append(dict(node=n.name, image=image.name, filepath=image.filepath, source=image.source,
            size=list(image.size), colorspace=image.colorspace_settings.name,
            packed_sha256=hashlib.sha256(bytes(packed.data)).hexdigest() if packed else None))
    return rows

def main():
    mode = sys.argv[sys.argv.index('--')+1]
    receipt_path = OUT / (mode+'_receipt.json')
    r = json.loads(receipt_path.read_text(encoding='utf-8'))
    candidate = Path(bpy.data.filepath)
    assert sha(candidate) == r['candidate_sha256'], 'candidate scene changed since its receipt'
    native = Path(r['native_samples'])
    assert sha(native) == r['native_samples_sha256']
    arrays = np.load(native)['world']
    assert len(arrays) == r['native_frame_count']
    display_name = r.get('loop_native_mesh', RAW)
    display = bpy.data.objects[display_name]
    max_error = key_error(display, arrays)
    raw_source = None
    if display_name != RAW:
        # The loop must leave the raw physics display it was fitted from intact.
        source = Path(r['source_native_samples'])
        assert sha(source) == r['source_native_samples_sha256']
        raw_error = key_error(bpy.data.objects[RAW], np.load(source)['world'])
        raw_source = dict(object=RAW, samples=str(source), samples_sha256=r['source_native_samples_sha256'],
            max_saved_vertex_error_m=raw_error)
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
    protected = []
    used = {}
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if not obj.name.startswith('BR_R89_Display_'):
            continue
        original = bpy.data.objects[obj['source_object']]
        evaluated = original.evaluated_get(deps)
        source_mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=deps)
        assert len(obj.data.polygons) == len(source_mesh.polygons), obj.name
        assert [tuple(p.vertices) for p in obj.data.polygons] == [tuple(p.vertices) for p in source_mesh.polygons], obj.name
        # Effective slots, including object-linked overrides. Evaluated slots hold
        # depsgraph copies; `.original` maps each back to its bpy.data datablock.
        mine = [slot.material for slot in obj.material_slots]
        effective = [slot.material.original if slot.material else None for slot in evaluated.material_slots]
        source_slots = [slot.material for slot in original.material_slots]
        names = lambda ms: [m.name if m else None for m in ms]
        assert all(m is None or m.original == m for m in mine), (obj.name, 'display holds an evaluated copy')
        assert mine == effective == source_slots, (obj.name, names(mine), names(effective), names(source_slots))
        assert [p.material_index for p in obj.data.polygons] == [p.material_index for p in source_mesh.polygons], obj.name
        for m in mine:
            if m is not None and m.name not in used:
                used[m.name] = dict(signature=material_signature(m) if m.use_nodes and m.node_tree else None,
                    images=image_signature(m) if m.use_nodes and m.node_tree else [])
        assert len(obj.data.uv_layers) == len(source_mesh.uv_layers), obj.name
        for left, right in zip(obj.data.uv_layers, source_mesh.uv_layers):
            a = np.asarray([tuple(v.uv) for v in left.data], dtype=np.float32)
            b = np.asarray([tuple(v.uv) for v in right.data], dtype=np.float32)
            assert a.shape == b.shape and np.array_equal(a, b), obj.name
        protected.append(dict(name=obj.name, source=original.name, materials=names(mine)))
        evaluated.to_mesh_clear()
    assert protected, 'no BR_R89_Display_ objects found'
    output = dict(round='R89b', mode=mode, candidate=str(candidate), candidate_sha256=sha(candidate),
        source_receipt_sha256=sha(receipt_path), native_samples_sha256=sha(native),
        audit_script_sha256=sha(__file__), cloth_display=display_name,
        exact_saved_native_vertices=True, max_saved_vertex_error_m=max_error, native_cloth_samples=len(arrays),
        raw_physics_source=raw_source, material_inventory=materials,
        enabled_collision_objects=len(collection.objects), protected_display_meshes=protected,
        protected_material_signatures=used,
        material_check='display slot is the identical bpy.data datablock as the source object effective slot '
            '(evaluated .original and original slots); polygon material indices equal',
        source_uvs_and_material_datablocks_preserved=True, wind=0, turbulence=0,
        visual_acceptance=False, author_review='pending', installed=False)
    (OUT/(mode+'_saved_audit.json')).write_text(json.dumps(output, indent=2), encoding='utf-8')
    print('## R89b fresh-file audit passed', mode, display_name, len(protected), 'protected displays', flush=True)

if __name__ == '__main__':
    main()
