"""Cape vs protected barding clearance for any saved cape loop (simulation surfaces, no render modifiers).

Args after '--': label=path.npz[|key] ... ; index 0 of each array must be gait phase 0.
Same test as simulate.py: height above the topmost lamellar surface beneath each vertex (negative = under it).
"""
import bpy, json, math, sys, numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
R53 = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
settings = json.loads((H.parent / 'canter_current_r53/secondary/physics_settings.json').read_text(encoding='utf-8'))
protected = np.load(R53 / 'native_physics_loop.npz')
bpy.ops.wm.open_mainfile(filepath=str(R53 / 'Native_Physics_Setup_R53.blend'))
scene = bpy.context.scene

def cycle(ob, q):
    ob.shape_key_clear(); ob.data.vertices.foreach_set('co', q[0].ravel()); ob.data.update(); ob.shape_key_add(name='Basis')
    for phase in range(32):
        key = ob.shape_key_add(name=f'Protected_R53_Barding_{phase:02d}'); key.data.foreach_set('co', q[phase].ravel())
        knots = {1: 0., 33: 0., max(1, phase): 0., min(33, phase + 2): 0., phase + 1: 1.}
        if phase == 0: knots[33] = 1.
        for f, v in sorted(knots.items()): key.value = v; key.keyframe_insert('value', frame=f)
        key.value = 0
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        fc.modifiers.new('CYCLES')

armor = []
for name, info in settings['garments'].items():
    ob = bpy.data.objects[info['output_object']]
    for m in ob.modifiers:
        if m.type == 'CLOTH': m.show_viewport = m.show_render = False
    if 'Quarter_Armor' in name: cycle(ob, protected[name]); armor.append(ob)
horse = bpy.data.objects['R50_Collider_Horse']

def evaluated(ob):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles()
    q = [e.matrix_world @ v.co for v in me.vertices]; f = [tuple(t.vertices) for t in me.loop_triangles]; e.to_mesh_clear()
    return BVHTree.FromPolygons(q, f, all_triangles=True)

trees = {}
for phase in range(32):
    scene.frame_set(1 + phase); bpy.context.view_layer.update()
    trees[phase] = (evaluated(horse), [evaluated(o) for o in armor])

report = {}
for arg in sys.argv[sys.argv.index('--') + 1:]:
    label, spec = arg.split('=', 1)
    path, _, key = spec.partition('|')
    cape = np.load(path)[key or 'Cataphract_Native_Cloth_Cloak_R1'][:128]
    clear = np.full(cape.shape[:2], np.inf)
    for i, frame in enumerate(cape):
        htree, atrees = trees[i % 32]
        for j, x in enumerate(frame):
            top = None
            for atree in atrees:
                hit = atree.ray_cast(Vector((x[0], x[1], 3.0)), Vector((0, 0, -1)))
                if hit[0] is not None and (top is None or hit[0].z > top): top = hit[0].z
            if top is not None: clear[i, j] = x[2] - top
    inside = clear < 0
    report[label] = {'frames': len(cape), 'frames_with_inside': int(inside.any(1).sum()), 'inside_vertex_frames': int(inside.sum()),
                     'unique_inside_vertices': int(inside.any(0).sum()), 'min_mm': float(clear.min() * 1000),
                     'below_10mm_vertex_frames': int((clear < .010).sum())}
    print('## clearance', label, json.dumps(report[label]), flush=True)
(H / 'clearance_comparison.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
