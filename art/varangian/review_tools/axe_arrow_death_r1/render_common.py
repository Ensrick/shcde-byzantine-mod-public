import bpy, math, importlib.util
from mathutils import Vector
from common import *

def setup(size):
    require_sources()
    p = read('manifest.json')
    c = read('native_checks.json')
    assert sha(O / p['candidate']) == p['candidate_sha256'] == c['candidate_sha256']
    assert c['ready_for_visual'] and not c['hard_failures'] and not c['contacts']
    assert not c['protected_pose_mismatch_frames']
    bpy.ops.wm.open_mainfile(filepath=str(O / p['candidate']), load_ui=False)
    spec = importlib.util.spec_from_file_location('comp', R / 'art/varangian/composite_review/render.py')
    comp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(comp)
    comp.setup_camera(size, 4)
    sc = bpy.context.scene
    sc.cycles.device = 'CPU'
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.use_motion_blur = False
    sc.render.use_persistent_data = True
    return p, c, comp

def camera(view, checks):
    sc = bpy.context.scene
    cam = checks['framing'][view]
    bpy.data.objects[TURN].rotation_euler.z = math.radians(cam['angle'])
    focus = Vector(cam['focus'])
    elev = math.radians(cam['elevation'])
    sc.camera.location = focus + Vector((0, -5 * math.cos(elev), 5 * math.sin(elev)))
    sc.camera.rotation_euler = (focus - sc.camera.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera.data.ortho_scale = cam['ortho_scale']

def shot(comp, path, frame):
    sc = bpy.context.scene
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    assert not any(o.name.startswith('Overnight melee') for o in sc.objects)
    if frame >= 2:
        assert not any(bpy.data.objects[n].hide_render for n in ARROWS)
    comp.shot(path)
