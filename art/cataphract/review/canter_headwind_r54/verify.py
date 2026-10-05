"""Reopen the saved R54 preview: exact cloth samples, native guard, and cape vs lamellar on RENDERED geometry.

Cape-vs-barding is measured on the evaluated render meshes (cape subdivision and
cloth thickness, barding SIMPLE subdivision and outward metal shell), not on the
simulation surfaces, at all 128 loop phases.
"""
import bpy, json, numpy as np, hashlib, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent; R = H.parents[3]
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
receipt = json.loads((H / 'preview_scene.json').read_text(encoding='utf-8'))
assert hashlib.sha256(Path(receipt['scene']).read_bytes()).hexdigest() == receipt['sha256']
assert hashlib.sha256((W / 'cloth_loop.npz').read_bytes()).hexdigest() == receipt['cache_sha256']
bpy.ops.wm.open_mainfile(filepath=receipt['scene'])
sys.path.insert(0, str(R / 'art/cataphract/candidates/right_arm_guard_r1')); import safe_pose
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; setup = json.loads(rig['cataphract_arm_guard_setup'])
settings = json.loads((H / 'physics_settings.json').read_text(encoding='utf-8')); cache = np.load(W / 'cloth_loop.npz')
objects = {n: bpy.data.objects[settings['garments'][n]['output_object']] for n in cache.files}
cape = objects['Cataphract_Native_Cloth_Cloak_R1']
barding = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and
           ('Quarter_Armor' in o.name or 'Simulated_Leather_Edges' in o.name)]
assert len(barding) >= 2, [o.name for o in barding]
body = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
plume = objects['Cataphract_Plume']; helmet = bpy.data.objects['Cataphract_Helmet']

def evaluated(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
    q = [e.matrix_world @ v.co for v in me.vertices]; f = [tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear(); return q, f

def raw(ob):
    mods = [(m, m.show_viewport) for m in ob.modifiers]
    for m, _ in mods: m.show_viewport = False
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear()
    for m, s in mods: m.show_viewport = s
    return q

checks = []; worst = 0.0
for phase in range(129):
    scene.frame_set(phase); bpy.context.view_layer.update()
    guard = safe_pose.require_safe(rig, setup)
    errors = {n: float(np.abs(raw(ob) - cache[n][phase]).max()) for n, ob in objects.items()}
    assert max(errors.values()) < 1e-6, (phase, errors)
    entry = {'phase': phase, 'native_guard': guard, 'saved_cloth_coordinate_errors': errors}
    if phase < 128:
        cq, cf = evaluated(cape); ctree = BVHTree.FromPolygons(cq, cf, all_triangles=True)
        bq, bf = evaluated(body); btree = BVHTree.FromPolygons(bq, bf, all_triangles=True)
        per = {}
        for ob in barding:
            aq, af = evaluated(ob); atree = BVHTree.FromPolygons(aq, af, all_triangles=True)
            pairs = ctree.overlap(atree)
            # Cape vertices under the topmost unthickened lamellar surface (vertical ray from above;
            # overlapping rows make nearest-point normals unreliable).
            inside = 0; depth = 0.0
            if 'Quarter_Armor' in ob.name:
                mods = [(m, m.show_viewport) for m in ob.modifiers]
                for m, _ in mods: m.show_viewport = False
                rq, rf = evaluated(ob); rtree = BVHTree.FromPolygons(rq, rf, all_triangles=True)
                for m, s in mods: m.show_viewport = s
                for x in cq:
                    hit = rtree.ray_cast(Vector((x.x, x.y, 3.0)), Vector((0, 0, -1)))
                    if hit[0] is not None and x.z < hit[0].z: inside += 1; depth = max(depth, hit[0].z - x.z)
            per[ob.name] = {'cape_vs_lamellar_triangle_pairs': len(pairs), 'cape_vertices_inside': inside, 'max_inside_depth_mm': depth * 1000}
            worst = max(worst, len(pairs))
        entry['rendered_cape_vs_barding'] = per
        # Plume vs helmet on render geometry, ignoring triangles within 4 cm of the root (the approved
        # attachment already sits inside the helmet spike).
        pq, pf = evaluated(plume); hq, hf = evaluated(helmet)
        root = Vector(cache['Cataphract_Plume'][phase][:10].mean(0).tolist())
        pairs = BVHTree.FromPolygons(pq, pf, all_triangles=True).overlap(BVHTree.FromPolygons(hq, hf, all_triangles=True))
        away = [a for a, b in pairs if ((pq[pf[a][0]] + pq[pf[a][1]] + pq[pf[a][2]]) / 3 - root).length > .04]
        entry['rendered_plume_vs_helmet'] = {'triangle_pairs': len(pairs), 'pairs_beyond_4cm_of_root': len(away)}
    checks.append(entry)
    if phase % 16 == 0: print('## R54 verify phase', phase, json.dumps(entry.get('rendered_cape_vs_barding', {})), flush=True)
summary = {}
for c in checks:
    for name, v in c.get('rendered_cape_vs_barding', {}).items():
        s = summary.setdefault(name, {'phases_with_triangle_pairs': 0, 'triangle_pairs_total': 0, 'phases_with_vertices_inside': 0, 'max_inside_depth_mm': 0.0})
        s['phases_with_triangle_pairs'] += v['cape_vs_lamellar_triangle_pairs'] > 0; s['triangle_pairs_total'] += v['cape_vs_lamellar_triangle_pairs']
        s['phases_with_vertices_inside'] += v['cape_vertices_inside'] > 0; s['max_inside_depth_mm'] = max(s['max_inside_depth_mm'], v['max_inside_depth_mm'])
summary['plume_vs_helmet'] = {'phases_with_pairs_beyond_4cm_of_root': sum(1 for c in checks if c.get('rendered_plume_vs_helmet', {}).get('pairs_beyond_4cm_of_root')),
                               'pairs_beyond_4cm_total': sum(c.get('rendered_plume_vs_helmet', {}).get('pairs_beyond_4cm_of_root', 0) for c in checks)}
(H / 'reopen_check.json').write_text(json.dumps({'scene_sha256': receipt['sha256'], 'summary': summary, 'checks': checks,
    'scope': 'All 129 saved cape/plume samples and the native rider guard; cape vs every rendered barding/leather-edge mesh at 128 phases on evaluated render geometry. Other equipment, actions and game export are outside this candidate.'}, indent=2), encoding='utf-8')
print('## R54 cape vs barding summary', json.dumps(summary), flush=True)
