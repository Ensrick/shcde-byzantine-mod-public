"""Two small Blender 4.4 cloth checks behind the R54 wind design.

1. Goal: does the R52/R53 distributed pin weight (0.16 on free vertices, pin
   stiffness 25) hold a hanging sheet against wind?
2. Lift: a sheet lying on a box (like a cape on the rump) under level wind vs
   wind tilted upward.
"""
import bpy, math, numpy as np
from mathutils import Vector

scene = bpy.context.scene; scene.render.fps = 40; scene.use_gravity = True; scene.gravity = (0, 0, -9.81)
for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.object.effector_add(type='WIND', location=(0, -3, 0)); wind = bpy.context.object
wind.field.noise = 0; wind.field.flow = 0

def aim(tilt_deg):
    d = Vector((0, math.cos(math.radians(tilt_deg)), math.sin(math.radians(tilt_deg))))
    wind.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()

def run(ob, m, frames=240):
    m.settings.air_damping += 1e-6
    for f in range(1, frames + 1): scene.frame_set(f)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear(); return q

def sheet(rot, loc, pin_test, free_weight):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20, size=1.0, location=loc)
    ob = bpy.context.object; ob.rotation_euler = rot; bpy.ops.object.transform_apply(location=True, rotation=True)
    g = ob.vertex_groups.new(name='pin')
    for v in ob.data.vertices:
        w = 1.0 if pin_test(v.co) else free_weight
        if w: g.add([v.index], w, 'REPLACE')
    m = ob.modifiers.new('Cloth', 'CLOTH'); s = m.settings
    s.mass = 1.0 / len(ob.data.vertices); s.vertex_group_mass = 'pin'; s.pin_stiffness = 25
    s.quality = 8; s.air_damping = 1.0; s.bending_stiffness = .05; s.effector_weights.wind = 1.0
    m.collision_settings.use_collision = True; m.collision_settings.distance_min = .012
    m.point_cache.frame_start = 1; m.point_cache.frame_end = 400
    return ob, m

# 1. goal weight: hanging sheet, wind 100 level.
aim(0); wind.field.strength = 100
for fw in (0.0, 0.16):
    ob, m = sheet((math.radians(90), 0, 0), (0, 0, 0), lambda co: co.z > .499, fw)
    q = run(ob, m); orig = np.array([list(v.co) for v in ob.data.vertices]); d = q[orig[:, 2] < -.499].mean(0) - np.array([0, 0, .5])
    print(f'## goal free_weight={fw}: hem angle from vertical {math.degrees(math.atan2(d[1], -d[2])):.1f}')
    bpy.data.objects.remove(ob, do_unlink=True)

# 2. lift: sheet lying on a box top, front edge pinned (like a cape over the rump), tail hanging off the back.
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.125, -.5)); box = bpy.context.object
box.scale = (1.2, .75, 1); bpy.ops.object.transform_apply(scale=True)
box.modifiers.new('Collision', 'COLLISION'); box.collision.thickness_outer = .009
for tilt in (0, 10, 20, 30):
    for strength in (100, 200):
        aim(tilt); wind.field.strength = strength
        ob, m = sheet((0, 0, 0), (0, 0, .03), lambda co: co.y < -.499, 0.0)
        q = run(ob, m); orig = np.array([list(v.co) for v in ob.data.vertices]); tail = q[orig[:, 1] > .499].mean(0)
        print(f'## lift tilt={tilt:>2} strength={strength}: tail (far edge) y={tail[1]:+.2f} z={tail[2]:+.2f} (front half on the box, back half overhangs)')
        bpy.data.objects.remove(ob, do_unlink=True)
print('## wind lift test done')
