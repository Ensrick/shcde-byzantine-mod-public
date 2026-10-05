"""Calibrate Blender 4.4 cloth wind: 1 m^2, 1 kg sheet pinned on its top edge.

Face-on (normal along the wind) and edge-on (normal across the wind) sheets,
several strengths. Prints the settled hem angle from vertical.
"""
import bpy, math, numpy as np

scene = bpy.context.scene
scene.render.fps = 40
scene.use_gravity = True
scene.gravity = (0, 0, -9.81)
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

def sheet(face_on):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20, size=1.0, location=(0, 0, 0))
    ob = bpy.context.object
    # Grid lies in XY; rotate to hang vertically. Face-on: normal along Y.
    ob.rotation_euler = (math.radians(90), 0, 0) if face_on else (math.radians(90), 0, math.radians(90))
    bpy.ops.object.transform_apply(rotation=True)
    top = [v.index for v in ob.data.vertices if v.co.z > .499]
    g = ob.vertex_groups.new(name='pin'); g.add(top, 1.0, 'REPLACE')
    m = ob.modifiers.new('Cloth', 'CLOTH'); s = m.settings
    s.mass = 1.0 / len(ob.data.vertices); s.vertex_group_mass = 'pin'
    s.quality = 8; s.air_damping = 1.0; s.bending_stiffness = .05
    s.effector_weights.wind = 1.0
    m.collision_settings.use_collision = False
    m.point_cache.frame_start = 1; m.point_cache.frame_end = 400
    return ob, m

bpy.ops.object.effector_add(type='WIND', location=(0, -2, 0))
wind = bpy.context.object
wind.rotation_euler = (math.radians(-90), 0, 0)  # local +Z -> world +Y
print('## wind axis', tuple(round(x, 3) for x in (wind.matrix_world.to_3x3() @ __import__('mathutils').Vector((0, 0, 1)))))
wind.field.noise = 0; wind.field.flow = 0

for face_on in (True, False):
    ob, m = sheet(face_on)
    for strength in (0.5, 5, 20, 50, 100, 200, 400):
        wind.field.strength = strength
        m.settings.air_damping = 1.0 + 1e-6 * strength  # touch a setting: invalidates the cache
        for f in range(1, 241):
            scene.frame_set(f)
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear()
        hem = q[q[:, 2].argsort()[:21]] if True else None
        # hem = the 21 vertices that started on the bottom edge (track by original index)
        orig = np.array([list(v.co) for v in ob.data.vertices])
        bottom = orig[:, 2] < -.499
        d = q[bottom].mean(0) - np.array([0, 0, .5])
        angle = math.degrees(math.atan2(math.hypot(d[0], d[1]), -d[2]))
        print(f'## face_on={face_on} strength={strength:>5} hem offset x={d[0]:+.3f} y={d[1]:+.3f} z={d[2]:+.3f} angle_from_vertical={angle:5.1f}')
    bpy.data.objects.remove(ob, do_unlink=True)
print('## calibration done')
