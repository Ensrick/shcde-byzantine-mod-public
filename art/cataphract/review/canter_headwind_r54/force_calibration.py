"""Hanging 1 m2 / 1 kg sheet under a uniform FORCE field (plane shape) pointing +Y: hem angle vs strength.
A uniform rearward push plus air damping is linear drag toward the wind (direction-preserving),
unlike Blender's WIND, which pushes along face normals only."""
import bpy, math, numpy as np
scene = bpy.context.scene; scene.render.fps = 40; scene.use_gravity = True; scene.gravity = (0, 0, -9.81)
for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.object.effector_add(type='FORCE', location=(0, -3, 0)); f = bpy.context.object
f.field.shape = 'PLANE'; f.rotation_euler = (math.radians(-90), 0, 0)   # local +Z -> world +Y
f.field.flow = 0; f.field.noise = 0; f.field.use_max_distance = False; f.field.falloff_power = 0
def sheet(edge_on):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20, size=1.0)
    ob = bpy.context.object; ob.rotation_euler = (math.radians(90), 0, math.radians(90) if edge_on else 0); bpy.ops.object.transform_apply(rotation=True)
    g = ob.vertex_groups.new(name='pin'); g.add([v.index for v in ob.data.vertices if v.co.z > .499], 1.0, 'REPLACE')
    m = ob.modifiers.new('Cloth', 'CLOTH'); s = m.settings
    s.mass = 1.0 / len(ob.data.vertices); s.vertex_group_mass = 'pin'; s.quality = 8; s.air_damping = 1.0; s.bending_stiffness = .05
    s.effector_weights.force = 1.0; m.collision_settings.use_collision = False; m.point_cache.frame_end = 400
    return ob, m
for edge_on in (False, True):
    for strength in (1, 3, 5, 10, 20):
        f.field.strength = strength; ob, m = sheet(edge_on)
        for fr in range(1, 241): scene.frame_set(fr)
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear()
        orig = np.array([list(v.co) for v in ob.data.vertices]); d = q[orig[:, 2] < -.499].mean(0) - np.array([0, 0, .5])
        print(f'## force edge_on={edge_on} strength={strength:>3}: hem angle {math.degrees(math.atan2(d[1], -d[2])):5.1f}, sideways {d[0]:+.3f}')
        bpy.data.objects.remove(ob, do_unlink=True)
