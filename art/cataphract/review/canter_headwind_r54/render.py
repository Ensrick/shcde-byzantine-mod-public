"""Put the R54 cape/plume loop on the protected R53 canter assembly and render the review.

Same source scene, cameras and method as R53 secondary/render.py; adds a rear
three-quarter camera for the cape over the rear lamellar.
"""
import bpy, json, numpy as np, sys, hashlib
from pathlib import Path
from mathutils import Vector

H = Path(__file__).resolve().parent; R = H.parents[3]
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
SOURCE = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53/Cataphract_Canter_Armor_R53_Preview.blend')
SOURCE_SHA = '8fa2d897c7860222caec68c4a846374af11ed2c28e27ae9433420288e4687427'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA, 'R53 armor assembly changed'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
sys.path[:0] = [str(R / 'art/tools'), str(R / 'art/cataphract/candidates/right_arm_guard_r1')]
import gear_kit as gk, safe_pose

cache = np.load(W / 'cloth_loop.npz'); settings = json.loads((H / 'physics_settings.json').read_text(encoding='utf-8'))
scene = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; horse = bpy.data.objects['AnimalArmature']
setup = json.loads(rig['cataphract_arm_guard_setup']); cam = scene.camera
objects = {n: bpy.data.objects[settings['garments'][n]['output_object']] for n in cache.files}

def protected_mesh_state():
    state = {}
    for ob in scene.objects:
        if ob.type != 'MESH' or ob in objects.values(): continue
        coords = np.array([tuple(v.co) for v in ob.data.vertices], dtype=np.float32)
        uv = np.array([tuple(v.uv) for layer in ob.data.uv_layers for v in layer.data], dtype=np.float32)
        state[ob.name] = {'vertices': len(coords), 'faces': len(ob.data.polygons),
                          'geometry_sha256': hashlib.sha256(coords.tobytes()).hexdigest(),
                          'uv_sha256': hashlib.sha256(uv.tobytes()).hexdigest(),
                          'materials': [s.material.name if s.material else None for s in ob.material_slots]}
    return state

protected_before = protected_mesh_state()
originals = {n: {'materials': [s.material.name if s.material else None for s in ob.material_slots],
                 'uv_names': [uv.name for uv in ob.data.uv_layers], 'polygons': len(ob.data.polygons),
                 'modifiers': [(m.name, m.type) for m in ob.modifiers]} for n, ob in objects.items()}
for name, ob in objects.items():
    ob.shape_key_clear(); ob.data.vertices.foreach_set('co', cache[name][0].ravel()); ob.data.update()
    assert ob.parent is None and np.max(np.abs(np.array(ob.matrix_world) - np.eye(4))) < 1e-9
    ob.shape_key_add(name='Basis')
    for phase in range(129):
        key = ob.shape_key_add(name=f'R54_Headwind_{phase:03d}'); key.data.foreach_set('co', cache[name][phase].ravel())
        for f, value in sorted({0: 0., 128: 0., max(0, phase - 1): 0., min(128, phase + 1): 0., phase: 1.}.items()):
            key.value = value; key.keyframe_insert('value', frame=f)
        key.value = 0
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        fc.modifiers.new('CYCLES')
scene.render.fps = 40; scene.frame_start = 0; scene.frame_end = 127

VIEWS = {  # direction = camera look direction (gear_kit.aim_camera)
    'quarter': (Vector((0, -.02, 1.28)), (-.72, .7, -.24), 3.45),
    'side': (Vector((0, -.02, 1.28)), (1, 0, -.16), 3.45),
    'rear': (Vector((0, -.02, 1.28)), (-.5, -.8, -.33), 3.45),
}
checks = []; guards = []
only = [a.split('=', 1)[1] for a in sys.argv if a.startswith('views=')]
views = only[0].split(',') if only else list(VIEWS)
probe = '--probe' in sys.argv          # two phases into W/probe, no saved scene or receipt
for phase in range(129):
    scene.frame_set(phase); bpy.context.view_layer.update(); guards.append(safe_pose.require_safe(rig, setup))
    if phase == 128 or phase % 2 or (probe and phase not in (0, 64)): continue
    for view in views:
        before = {o.name: {b.name: b.matrix.copy() for b in o.pose.bones} for o in [rig, horse]}
        target, direction, ortho = VIEWS[view]
        gk.aim_camera(cam, target, direction, ortho)
        out = W / ('probe' if probe else 'frames') / view; out.mkdir(parents=True, exist_ok=True)
        gk.render_png(cam, out / f'p{phase:03d}.png', (640, 640)); bpy.context.view_layer.update()
        drift = max(max(abs(o.pose.bones[n].matrix[i][j] - m[i][j]) for i in range(4) for j in range(4))
                    for o in [rig, horse] for n, m in before[o.name].items())
        assert drift < 2e-6; checks.append({'phase': phase, 'view': view, 'pose_drift': drift})
    print('## R54 headwind review', phase + 2, 'of 128', flush=True)
for name, ob in objects.items():
    assert [s.material.name if s.material else None for s in ob.material_slots] == originals[name]['materials']
    assert [uv.name for uv in ob.data.uv_layers] == originals[name]['uv_names']
    assert len(ob.data.polygons) == originals[name]['polygons']
assert protected_mesh_state() == protected_before, 'Unrelated mesh/material geometry changed'
if probe or '--nosave' in sys.argv:
    print('## R54 frames rendered (no scene saved)', flush=True); sys.exit(0)
scene.frame_set(0); bpy.context.preferences.filepaths.save_version = 0
path = W / 'Cataphract_Canter_R54_Preview.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
receipt = {'status': 'PROPOSED; R54 headwind cape/plume preview, no game install', 'scene': str(path),
           'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'fps': 40, 'period_frames': 128, 'preview_fps': 20,
           'production_render_checks': checks, 'native_guard_checks': guards, 'cloth_material_uv_topology_preserved': originals,
           'source': {'scene': str(SOURCE), 'sha256': SOURCE_SHA},
           'cache_sha256': hashlib.sha256((W / 'cloth_loop.npz').read_bytes()).hexdigest(),
           'protected_meshes_unchanged': protected_before}
(H / 'preview_scene.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print('## R54 saved preview', str(path), flush=True)
