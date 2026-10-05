"""Hanging 1 m2 / 1 kg sheet, wind 100 level: hem angle vs distributed pin (goal) weight on free vertices."""
import bpy, math, numpy as np
scene = bpy.context.scene; scene.render.fps = 40; scene.use_gravity = True; scene.gravity = (0, 0, -9.81)
for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.object.effector_add(type='WIND', location=(0, -3, 0)); wind = bpy.context.object
wind.rotation_euler = (math.radians(-90), 0, 0); wind.field.strength = 100; wind.field.noise = 0
for fw in (0.0, 0.01, 0.02, 0.04, 0.08, 0.16):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20, size=1.0)
    ob = bpy.context.object; ob.rotation_euler = (math.radians(90), 0, 0); bpy.ops.object.transform_apply(rotation=True)
    g = ob.vertex_groups.new(name='pin')
    for v in ob.data.vertices:
        w = 1.0 if v.co.z > .499 else fw
        if w: g.add([v.index], w, 'REPLACE')
    m = ob.modifiers.new('Cloth', 'CLOTH'); s = m.settings
    s.mass = 1.0 / len(ob.data.vertices); s.vertex_group_mass = 'pin'; s.pin_stiffness = 25
    s.quality = 8; s.air_damping = 1.0; s.bending_stiffness = .05; s.effector_weights.wind = 1.0
    m.collision_settings.use_collision = False; m.point_cache.frame_end = 400
    for f in range(1, 241): scene.frame_set(f)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear()
    orig = np.array([list(v.co) for v in ob.data.vertices]); d = q[orig[:, 2] < -.499].mean(0) - np.array([0, 0, .5])
    print(f'## free pin weight {fw:.2f}: hem angle from vertical {math.degrees(math.atan2(d[1], -d[2])):5.1f}')
    bpy.data.objects.remove(ob, do_unlink=True)
