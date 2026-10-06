"""R51 step 1: inspect the Mameluke R6/R7 barding against the Cataphract R53 physics inputs.

Read-only. Run headless with the Mameluke R42 scene as the open file:
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend <R42 .blend> -Script <this> -Tag claude_mameluke_r51_inspect
(from the shcde-byzantine-mod root). Appends the Cataphract R43 actor's R6/R7 (the scene the approved R53 capture
evaluated) for a vertex-by-vertex comparison. Nothing is saved; writes barding_inspection.json next to this file.
"""
import sys, json, hashlib
from pathlib import Path
sys.dont_write_bytecode = True
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod')
CAT = REPO / 'art/horse/kenchoo_coats/darker_black_r43/_work/Cataphract_Darker_Black_R43.blend'
CAT_SHA = '3e7e9516573a9a2dc0a9c1569a51b884023a48c9d92492bc54d37cfd7593e0db'
MAM_SHA = '3b1bed2fff23489a4a84f8f170de594da59de4ed63fa76466a1e2cf4160a5dcc'
ARMOR = ['Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor']
# R53 native_physics.py pin sources and the trunk-only skin bones of walk_current_r49/barding.py
PIN_GROUP = {'Cataphract_R6_Front_Quarter_Armor': 'R15_Upper_Armor_Attachment',
             'Cataphract_R7_Hind_Quarter_Armor': 'Full_upper_barding'}
TRUNK = ['Body', 'Torso', 'Torso2', 'Torso3', 'Back']
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
MAM = Path(bpy.data.filepath)
assert sha(MAM) == MAM_SHA and sha(CAT) == CAT_SHA


def mod_info(m):
    row = {'name': m.name, 'type': m.type, 'show_render': m.show_render, 'show_viewport': m.show_viewport}
    for k in ('object', 'target'):
        v = getattr(m, k, None)
        if v is not None: row[k] = v.name
    for k in ('levels', 'render_levels', 'subdivision_type', 'thickness', 'offset', 'use_even_offset',
              'use_rim', 'vertex_group', 'use_deform_preserve_volume', 'falloff', 'strength', 'iterations',
              'wrap_method', 'offset', 'factor'):
        if hasattr(m, k):
            v = getattr(m, k)
            row[k] = v if isinstance(v, (int, float, str, bool)) else str(v)
    return row


def info(ob):
    me = ob.data
    faces = [tuple(p.vertices) for p in me.polygons]
    sizes = {}
    for f in faces: sizes[len(f)] = sizes.get(len(f), 0) + 1
    edge_faces = {}
    for p in me.polygons:
        for k in p.edge_keys: edge_faces[k] = edge_faces.get(k, 0) + 1
    groups = {}
    for g in ob.vertex_groups:
        w = [e.weight for v in me.vertices for e in v.groups if e.group == g.index]
        groups[g.name] = {'vertices': len(w), 'over_half': sum(x > .5 for x in w)}
    dg = bpy.context.evaluated_depsgraph_get()
    hidden = []
    for m in ob.modifiers:
        if m.type in ('SUBSURF', 'SOLIDIFY') and m.show_viewport: m.show_viewport = False; hidden.append(m)
    dg.update(); e = ob.evaluated_get(dg); em = e.to_mesh()
    eval_counts = {'vertices': len(em.vertices), 'faces': len(em.polygons)}
    world = np.array([list(e.matrix_world @ v.co) for v in em.vertices]); e.to_mesh_clear()
    for m in hidden: m.show_viewport = True
    co = np.array([list(v.co) for v in me.vertices])
    return {
        'vertices': len(me.vertices), 'edges': len(me.edges), 'faces': len(faces), 'face_sizes': sizes,
        'boundary_edges': sum(1 for v in edge_faces.values() if v == 1),
        'nonmanifold_edges_over_2_faces': sum(1 for v in edge_faces.values() if v > 2),
        'evaluated_without_subsurf_solidify': eval_counts,
        'evaluated_world_bbox_m': [world.min(0).round(4).tolist(), world.max(0).round(4).tolist()],
        'parent': ob.parent.name if ob.parent else None, 'parent_type': ob.parent_type,
        'matrix_world_is_identity': bool(np.allclose(np.array(ob.matrix_world), np.eye(4), atol=1e-6)),
        'modifiers': [mod_info(m) for m in ob.modifiers],
        'vertex_groups': groups,
        'pin_source_group': PIN_GROUP.get(ob.name.split('.')[0]),
        'pin_source_group_present': PIN_GROUP.get(ob.name.split('.')[0]) in groups,
        'trunk_groups_present': [n for n in TRUNK if n in groups],
        'uv_layers': [uv.name for uv in me.uv_layers], 'shape_keys': bool(me.shape_keys),
        'materials_effective': [{'link': s.link, 'material': s.material.name if s.material else None} for s in ob.material_slots],
        'row129_rule_applicable': len(me.vertices) in (4257, 4274),
    }, faces, co


report = {'mameluke_scene': str(MAM), 'mameluke_sha256': MAM_SHA, 'cataphract_scene': str(CAT), 'cataphract_sha256': CAT_SHA,
          'mameluke': {}, 'cataphract_r43': {}, 'comparison': {}, 'trims': {}}
mam = {}
for n in ARMOR:
    ob = bpy.data.objects[n]; r, f, co = info(ob); report['mameluke'][n] = r; mam[n] = (f, co, ob)
before = set(bpy.data.objects)
with bpy.data.libraries.load(str(CAT), link=False) as (src, dst):
    dst.objects = list(ARMOR)
for n, ob in zip(ARMOR, dst.objects):
    bpy.context.scene.collection.objects.link(ob)
    r, f, co = info(ob); report['cataphract_r43'][n] = r
    mf, mco, mob = mam[n]
    same_topo = f == mf
    cmp = {'same_vertex_count': len(co) == len(mco), 'same_face_list': same_topo}
    if len(co) == len(mco):
        cmp['max_local_coordinate_difference_m'] = float(np.abs(co - mco).max())
        cmp['same_uv'] = all(
            np.allclose(np.array([d.uv[:] for d in ob.data.uv_layers[k].data]), np.array([d.uv[:] for d in mob.data.uv_layers[k].data]))
            for k in range(min(len(ob.data.uv_layers), len(mob.data.uv_layers)))) if same_topo else None
        gdiff = 0.
        for g in ob.vertex_groups:
            mg = mob.vertex_groups.get(g.name)
            if mg is None: gdiff = float('inf'); break
            for v, mv in zip(ob.data.vertices, mob.data.vertices):
                a = next((e.weight for e in v.groups if e.group == g.index), 0.)
                b = next((e.weight for e in mv.groups if e.group == mg.index), 0.)
                gdiff = max(gdiff, abs(a - b))
        cmp['max_vertex_weight_difference'] = gdiff
    cmp['group_names_only_in_mameluke'] = sorted(set(report['mameluke'][n]['vertex_groups']) - set(r['vertex_groups']))
    cmp['group_names_only_in_cataphract'] = sorted(set(r['vertex_groups']) - set(report['mameluke'][n]['vertex_groups']))
    report['comparison'][n] = cmp
# Old independent trims (R53 hides every render mesh Surface-Deformed to a quarter armour or the front driver)
for o in bpy.data.objects:
    if o in before or o.type != 'MESH': pass
    if o.type != 'MESH': continue
    sd = [m for m in o.modifiers if m.type == 'SURFACE_DEFORM' and m.target]
    if any('Quarter_Armor' in m.target.name or 'Front_Driver' in m.target.name for m in sd):
        report['trims'][o.name] = {'from_cataphract_append': o not in before or o.name.endswith('.001'),
                                   'in_scene': o.name in bpy.context.scene.objects, 'hide_render': o.hide_render,
                                   'surface_deform_targets': [m.target.name for m in sd],
                                   'target_modifiers': {m.target.name: [mod_info(x) for x in m.target.modifiers] for m in sd},
                                   'target_in_scene': {m.target.name: m.target.name in bpy.context.scene.objects for m in sd}}
horse = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE' and 'Torso2' in o.data.bones)
report['mameluke_horse_armature'] = {'name': horse.name, 'trunk_bones_present': [n for n in TRUNK if n in horse.data.bones],
                                     'bones': len(horse.data.bones)}
assert sha(MAM) == MAM_SHA
(HERE / 'barding_inspection.json').write_text(json.dumps(report, indent=1))
print('## inspection', json.dumps({k: {n: (v['vertices'], v['faces'], v['pin_source_group_present']) for n, v in report[k].items()}
                                   for k in ('mameluke', 'cataphract_r43')}), flush=True)
print('## comparison', json.dumps(report['comparison']), flush=True)
print('## trims', list(report['trims']), flush=True)
