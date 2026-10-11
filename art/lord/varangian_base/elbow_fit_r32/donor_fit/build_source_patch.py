"""Create source-topology elbow underlays with prescribed new-mesh co fit."""
import bpy
import hashlib
import json
import sys
from pathlib import Path

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
PLAN = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v3/patch_plan.json')
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=False)
source_file = Path(bpy.data.filepath)
assert hashlib.sha256(source_file.read_bytes()).hexdigest() == SHA
plan = json.loads(PLAN.read_text()); assert plan['source_sha256'] == SHA
sys.path[:0] = [str(REPO/'art/lord/varangian_base/skirt_restore_r29'), str(REPO/'art/lord/varangian_base/donor_arms_r30')]
import model_signature
from stable_signature import signature
before = signature()
source = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
original_hidden = (source.hide_render, source.hide_viewport, source.hide_get())
material = bpy.data.materials['Lord_R30_Proximal_Shoulder_Leather']
shader = material.node_tree.nodes['Principled BSDF']
assert shader.inputs['Alpha'].default_value == 1.
assert not shader.inputs['Alpha'].is_linked
created = []
for name, prescribed in plan['patches'].items():
    assert name not in bpy.data.objects
    new = source.copy(); new.name = name
    mesh = bpy.data.meshes.new(prescribed['mesh_name'])
    mesh.from_pydata(prescribed['expected_co'], prescribed['expected_edges'], prescribed['expected_faces'])
    mesh.update(); new.data = mesh
    bpy.context.scene.collection.objects.link(new)
    assert [tuple(e.vertices) for e in mesh.edges] == [tuple(e) for e in prescribed['expected_edges']]
    mesh.materials.append(material)
    for poly, original_face in zip(mesh.polygons, prescribed['source_face_ids']):
        poly.material_index = 0
        poly.use_smooth = source.data.polygons[original_face].use_smooth
    for original_layer, expected_uv in zip(source.data.uv_layers, prescribed['expected_uv']):
        uv = mesh.uv_layers.new(name=original_layer.name)
        for loop, co in zip(uv.data, expected_uv): loop.uv = co
        uv.active_render = original_layer.active_render
    mesh.uv_layers.active_index = source.data.uv_layers.active_index
    assert mesh.uv_layers.active_index == 0
    assert [u.active_render for u in mesh.uv_layers] == [u.active_render for u in source.data.uv_layers]
    # The first construction's copy-derived group table failed the frozen
    # source-order check. Rebuild the table explicitly on this new mesh; this
    # records a deterministic copy recipe without asserting an unproven cause.
    inherited_groups = [g.name for g in new.vertex_groups]
    new.vertex_groups.clear()
    for group in prescribed['expected_groups']:
        new.vertex_groups.new(name=group).lock_weight = source.vertex_groups[group].lock_weight
    assert [g.name for g in new.vertex_groups] == prescribed['expected_groups'], (name, inherited_groups)
    for index, weights in enumerate(prescribed['expected_weights']):
        for group, weight in weights.items(): new.vertex_groups[group].add([index], weight, 'REPLACE')
    attr = mesh.attributes.new('R32_original_arm_source_vertex', 'INT', 'POINT')
    for row, original in zip(attr.data, prescribed['source_vertex_ids']): row.value = original+1
    attr = mesh.attributes.new('R32_original_arm_source_face', 'INT', 'FACE')
    for row, original in zip(attr.data, prescribed['source_face_ids']): row.value = original+1
    new.hide_render = False; new.hide_viewport = False; new.hide_set(False)
    mesh.update(); created.append(name)

bpy.context.view_layer.update()
after = signature()
for category, rows in before.items():
    assert {n: after[category][n] for n in rows} == rows, (category, 'Existing R31 state changed')
    added = set(after[category]) - set(rows)
    assert added == (set(created) if category in ['meshes', 'bindings'] else set()), (category, added)
for name, prescribed in plan['patches'].items():
    assert after['bindings'][name] == prescribed['expected_binding'], (name, 'Source binding not inherited exactly')
    obj = bpy.data.objects[name]
    assert [v.co[:] for v in obj.data.vertices] == [tuple(q) for q in prescribed['expected_co']]
assert (source.hide_render, source.hide_viewport, source.hide_get()) == original_hidden
(OUT/'presave_new_state.json').write_text(json.dumps({n: {'mesh': after['meshes'][n], 'binding': after['bindings'][n]} for n in created}, indent=2), encoding='utf-8')
candidate = OUT/'Lord_R32_Exact_Source_Elbow_Patches.blend'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True, check_existing=False)
report = {'status': 'PROPOSED FITTED SOURCE-TOPOLOGY ELBOW UNDERLAYS; NATIVE REVIEW REQUIRED',
          'source': str(source_file), 'source_sha256': SHA,
          'plan': str(PLAN), 'plan_sha256': hashlib.sha256(PLAN.read_bytes()).hexdigest(),
          'candidate': str(candidate), 'candidate_sha256': hashlib.sha256(candidate.read_bytes()).hexdigest(),
          'all_existing_signature_rows_exact': True, 'source_hidden_flags_exact': True,
          'new_objects': created, 'material': material.name,
          'material_base_color': list(shader.inputs['Base Color'].default_value),
          'material_roughness': shader.inputs['Roughness'].default_value,
          'material_alpha': shader.inputs['Alpha'].default_value,
          'fitting_rules': {name: row['fitting_rule'] for name,row in plan['patches'].items()},
          'review': 'Exact source topology/UV/skin/binding with explicitly fitted new-patch co; original R31 source body/rig/garments remain exact. Actual fitted241-phase native motion, strict fresh-file addition guard and matched native material/contact review required. No equality claim between fitted new-patch points and unfitted original body.'}
(OUT/'patch.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
assert hashlib.sha256(source_file.read_bytes()).hexdigest() == SHA
print('## exact-source elbow patches saved', report['candidate_sha256'], flush=True)
