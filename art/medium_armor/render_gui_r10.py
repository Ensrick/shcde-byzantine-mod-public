"""Restore symmetric shoulders; compare original projection and perspective lenses."""
from pathlib import Path
import hashlib
import json
import math
import struct
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'local_blends/medium_gui_r8.blend'
OUT = HERE / 'review/gui_r10'
OUT.mkdir(parents=True, exist_ok=True)
source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene
cam = scene.camera
root = bpy.data.objects['Medium_Armour_Carry_Root']
parts = [bpy.data.objects[n] for n in ['Medium_Armour_Nordwar_Chest_Only',
         'Medium_Armour_Shoulder_Left', 'Medium_Armour_Shoulder_Right']]


def digest(obj):
    h = hashlib.sha256()
    for v in obj.data.vertices:
        h.update(struct.pack('<3f', *v.co))
    for face in obj.data.polygons:
        h.update(struct.pack('<'+'I'*len(face.vertices), *face.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:
            h.update(struct.pack('<2f', *uv.uv))
    return h.hexdigest()


protected = {o.name: digest(o) for o in parts}
for obj in parts:
    obj.hide_render = False
    obj.hide_viewport = False
assert set(o.name for o in scene.objects if o.type == 'MESH' and not o.hide_render) == set(protected)
root.rotation_euler.z = math.radians(30)
scene.render.resolution_x = scene.render.resolution_y = 400
scene.render.resolution_percentage = 100
scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
scene.cycles.samples = 64
bpy.context.view_layer.update()
vertices = [o.matrix_world@v.co for o in parts for v in o.data.vertices]
center = sum(vertices, Vector()) / len(vertices)
forward = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
elevation = math.degrees(math.asin(-forward.z))
assert abs(elevation-6) < .001
extent = .79*.95  # Preserve the requested 5% reduction with shoulders restored.
views = []


def bounds():
    uv = [world_to_camera_view(scene, cam, v) for v in vertices]
    return [min(v.x for v in uv), min(v.y for v in uv), max(v.x for v in uv), max(v.y for v in uv)]


for name, projection, lens in [('orthographic', 'ORTHO', None), ('normal_50mm', 'PERSP', 50), ('vertical_90', 'PERSP', 18)]:
    cam.data.type = projection
    cam.data.shift_x = cam.data.shift_y = 0
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.sensor_width = 36
    if projection == 'ORTHO':
        cam.location = center-forward*4
        right = cam.rotation_euler.to_matrix() @ Vector((1, 0, 0))
        up = cam.rotation_euler.to_matrix() @ Vector((0, 1, 0))
        xs = [v.dot(right) for v in vertices]
        ys = [v.dot(up) for v in vertices]
        cam.data.ortho_scale = max(max(xs)-min(xs), max(ys)-min(ys))/extent
    else:
        cam.data.lens = lens
        cam.data.clip_start = .001
        low, high = .005, 8.
        for _ in range(55):
            distance = (low+high)/2
            cam.location = center-forward*distance
            bpy.context.view_layer.update()
            b = bounds()
            uv = [world_to_camera_view(scene, cam, v) for v in vertices]
            fits = min(v.z for v in uv)>0 and max(b[2]-b[0], b[3]-b[1]) <= extent
            if fits:
                high = distance
            else:
                low = distance
        cam.location = center-forward*high
    bpy.context.view_layer.update()
    b = bounds()
    cam.data.shift_x = (b[0]+b[2])/2-.5
    cam.data.shift_y = (b[1]+b[3])/2-.5
    bpy.context.view_layer.update()
    b = bounds()
    assert abs(max(b[2]-b[0], b[3]-b[1])-extent) < 1e-5
    assert abs((b[0]+b[2])/2-.5)<1e-5 and abs((b[1]+b[3])/2-.5)<1e-5
    assert all(.12 < v < .88 for v in b)
    # Derive actual scene FOV from camera frustum, including render aspect.
    corners = cam.data.view_frame(scene=scene)
    vfov = None if projection == 'ORTHO' else math.degrees(2*math.atan((max(v.y for v in corners)-min(v.y for v in corners))/(2*abs(corners[0].z))))
    hfov = None if projection == 'ORTHO' else math.degrees(2*math.atan((max(v.x for v in corners)-min(v.x for v in corners))/(2*abs(corners[0].z))))
    if name == 'vertical_90':
        assert abs(vfov-90)<.001 and abs(hfov-90)<.001
    scene.render.filepath = str(OUT / f'{name}_raw.png')
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / f'local_blends/medium_gui_r10_{name}.blend'))
    views.append({'name': name, 'projection': projection, 'lens_mm': lens,
                  'horizontal_fov_degrees': hfov, 'vertical_fov_degrees': vfov,
                  'bounds': b, 'yaw_degrees': 30, 'elevation_degrees': elevation,
                  'projected_extent': extent})
assert source_hash == hashlib.sha256(SOURCE.read_bytes()).hexdigest()
assert protected == {o.name: digest(o) for o in parts}
(HERE / 'gui_r10_render_receipt.json').write_text(json.dumps({
    'source': str(SOURCE), 'source_sha256': source_hash, 'source_preserved': True,
    'protected_geometry_uv_hashes': protected, 'shoulders': 'Both original symmetric shoulder meshes visible again',
    'scope': 'Projection comparison with restored shoulders; retain low 6-degree camera, 30-degree turn, centered framing and 5% reduced full silhouette',
    'views': views, 'image_crop': False, 'installed': False, 'author_review': 'pending'}, indent=2))
print('R10: three camera previews complete; shoulders restored and geometry/UV hashes unchanged.')
