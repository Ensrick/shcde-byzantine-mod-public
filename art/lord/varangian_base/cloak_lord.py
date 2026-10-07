"""A full-length cloak for the Lord, simulated as cloth (Claude, 2026-10-06).

Author 2026-10-06: "make the cloak on the lord longer? A full cloak".

blender -b <dressed/Lord_<action>.blend> --python cloak_lord.py -- <out.blend>

- The Varangian's short back mantle is hidden; his approved shoulder drape and clasp stay on top.
- A new cloak hangs from under the drape across the upper back to mid-calf (HEM_Z). It is built in
  the action's first pose as a section of a cylinder behind him that clears his body by MARGIN at
  every height and hangs straight down from the widest point above (so the cloth starts outside
  every collider), widening round his sides toward the hem.
- Cloth: Blender's native solver from the Icon Bearer's author-accepted R85W settings (mass .3,
  tension/compression/shear 15, quality 12, collision quality 8, 5 mm object distance, self
  collision 1.5 mm, body colliders 3 mm outer / 1 mm inner, friction .05), softened for a free
  cloak in round 8 (bend .05, damping 2, bend damping .2, air .4) with a flat-fabric rest shape. Sewn along the neckline only (the top two rows, riding the chest bone
  spine_03); no shape goals on the hanging cloth.
- Colliders: the actual animated body pieces (cuirass, belt, cushion, skirt, padded sleeves, body,
  arms, legs, greaves, shoulder drape).
- Pre-roll: the simulation starts PREROLL frames before the action; the rig holds the first pose
  there, so the cloak settles before the action begins.
- The cache is baked to disk next to the saved scene (blendcache_<name>).
"""
import bpy, json, math, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'tools')]
import gear_kit as gk

OUT = Path(sys.argv[sys.argv.index('--') + 1])
TOP_Z, HEM_Z, MARGIN = 1.36, .30, .04            # metres
PHI_TOP, PHI_HEM = 62.0, 100.0                    # half-angle round the back, degrees
ROWS, COLS, PREROLL = 44, 49, 40
# Round 9 (author 2026-10-06: "The cloak is still stiff", "blender cloth physics"): a cloak is cut
# fuller than the body it covers; that spare cloth is what folds and swings. Folds deepen from the
# neckline to the hem (FOLD_DEPTH, N_FOLDS across), outward only, so the cloth still starts clear.
FOLD_DEPTH, N_FOLDS = .08, 7
# Vertex mass: Blender's cloth mass is per vertex. R85W's .3 on this grid made a cloak of several
# hundred kilograms, too heavy for its springs to carry motion or for wind to move it.
VERTEX_MASS = .004
# Wind, per action (strength, noise): a headwind for walking (the walk cycles in place), a light
# breeze elsewhere, none in the death. Blender wind pushes along face normals: from the front it
# meets the back panel square on.
WIND = {'Walk': (14.0, .6), 'Alert_Idle': (3.0, .8), 'Overhead': (5.0, .5), 'Horizontal': (5.0, .5), 'Death': (0.0, 0.0)}
sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
# The shoulder piece that is on show: the approved drape, or in the deaths the Varangian's own
# physics shoulder wrap (there the drape is hidden and parked; as a collider it held the cloak up).
SHOULDER = next(n for n in ('Broad shoulder drape and clasp fronts', 'R2 physical cloak | Shoulder wrap')
                if n in bpy.data.objects and not bpy.data.objects[n].hide_render)
COLLIDERS = ['Lord_R14_Lamellar_Torso', 'Lord_R14_Belt', 'Lord_R14_Waist_Cushion', 'Lord_R12_Articulated_Lamellar_Skirt',
             'Varangian_Armour_Torso', 'Male_Peasant_Body', 'Male_Peasant_Arms', 'Male_Peasant_Legs', 'Varangian_Armour_BG', SHOULDER]
for ob in bpy.data.objects:                       # hidden things never touch the cloak
    for m in ob.modifiers:
        if m.type == 'COLLISION' and ob.hide_render: m.show_viewport = m.show_render = False
start = sc.frame_start
sc.frame_set(start); bpy.context.view_layer.update()

# 1. Body shape in the first pose: radius from a vertical axis through the spine, by height and angle.
trees = []
for n in COLLIDERS:
    q, t = gk.world_mesh(bpy.data.objects[n]); trees.append(BVHTree.FromPolygons(q.tolist(), t.tolist(), all_triangles=True))
pb = rig.pose.bones; axis = (rig.matrix_world @ ((pb['spine_01'].head + pb['spine_03'].head) / 2))
cx, cy = axis.x, axis.y
def radius(z, phi):                               # outermost body surface at this height and angle (phi 0 = straight back, +y)
    d = Vector((math.sin(phi), math.cos(phi), 0)); o = Vector((cx, cy, z)) + d * 1.2; best = 0.0
    for tr in trees:
        hit = tr.ray_cast(o, -d, 1.2)
        if hit[0] is not None: best = max(best, 1.2 - hit[3])
    return best
zs = np.linspace(TOP_Z, HEM_Z, ROWS)
co = np.zeros((ROWS, COLS, 3)); uv = np.zeros((ROWS, COLS, 2))
hang = np.zeros(COLS)                              # widest radius met so far, per column: the cloth hangs straight down from it
for i, z in enumerate(zs):
    t = i / (ROWS - 1); half = math.radians(PHI_TOP + (PHI_HEM - PHI_TOP) * t)
    for j in range(COLS):
        phi = -half + 2 * half * j / (COLS - 1)
        r = radius(z, phi)
        hang[j] = max(hang[j], r + MARGIN) if i else r + MARGIN * .5
        rr = hang[j] + FOLD_DEPTH * t * .5 * (1 - math.cos(2 * math.pi * N_FOLDS * j / (COLS - 1)))
        co[i, j] = (cx + rr * math.sin(phi), cy + rr * math.cos(phi), z)
        uv[i, j] = (j / (COLS - 1), 1 - t)

# 2. The mesh.
me = bpy.data.meshes.new('Lord_Full_Cloak')
verts = co.reshape(-1, 3).tolist()
faces = [(i * COLS + j, i * COLS + j + 1, (i + 1) * COLS + j + 1, (i + 1) * COLS + j) for i in range(ROWS - 1) for j in range(COLS - 1)]
me.from_pydata(verts, [], faces); me.update()
uvl = me.uv_layers.new(name='UVMap')
for poly in me.polygons:
    for li, vi in zip(poly.loop_indices, poly.vertices): uvl.data[li].uv = uv.reshape(-1, 2)[vi]
for p in me.polygons: p.use_smooth = True
cloak = bpy.data.objects.new('Lord_Full_Cloak', me); sc.collection.objects.link(cloak)
old = bpy.data.objects['Varangian back mantle | Corrective bake']
me.materials.append(old.data.materials[0])
for n in ('Varangian back mantle | Corrective bake', 'R2 physical cloak | Back mantle'):   # the short back panels
    if n in bpy.data.objects: bpy.data.objects[n].hide_render = True; bpy.data.objects[n].hide_set(True)
# Rides the chest: bind in the current pose (Armature in the rest pose would misplace it).
cloak.parent = rig; cloak.matrix_parent_inverse = rig.matrix_world.inverted()
chest = cloak.vertex_groups.new(name='spine_03'); chest.add(list(range(len(verts))), 1.0, 'REPLACE')
sewn = cloak.vertex_groups.new(name='Lord_Cloak_Sewn')
sewn.add(list(range(COLS)), 1.0, 'REPLACE'); sewn.add(list(range(COLS, 2 * COLS)), .6, 'REPLACE')
# Bind: express the posed shape in the rest pose of spine_03, so the Armature modifier puts it back here.
spine = pb['spine_03']; D = rig.matrix_world @ spine.matrix @ spine.bone.matrix_local.inverted() @ rig.matrix_world.inverted()
Dinv = D.inverted(); local = cloak.matrix_world.inverted()
for v, c in zip(me.vertices, verts): v.co = local @ (Dinv @ Vector(c))
arm = cloak.modifiers.new('Armature', 'ARMATURE'); arm.object = rig
# Rest shape: flat fabric. Round 7 used the built (curved) shape as the cloth's rest, so it kept a
# stiff tube (author 2026-10-06: "The cloak does need cloth physics though"). The flat sheet keeps
# each row's length along the cloth and the row spacing, so the cloak drapes and swings as fabric.
cloak.shape_key_add(name='Basis')
flat = cloak.shape_key_add(name='Lord_Cloak_Flat_Rest', from_mix=False)
for i in range(ROWS):
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(co[i], axis=0), axis=1))]; seg -= seg[-1] / 2
    drop = 0.0 if i == 0 else float(np.linalg.norm(co[i] - co[i - 1], axis=1).mean())
    flat_z = (flat_z if i else 0.0) - drop
    for j in range(COLS): flat.data[i * COLS + j].co = Vector((seg[j], 0, flat_z))

# 3. Cloth: the Icon Bearer's author-accepted R85W settings, softened for a free cloak (bend .05,
# lighter damping, less air drag) so it swings with his steps and blows.
cl = cloak.modifiers.new('Cloth', 'CLOTH'); s = cl.settings; c = cl.collision_settings
s.quality = 12; s.mass = VERTEX_MASS; s.air_damping = .4
s.tension_stiffness = s.compression_stiffness = s.shear_stiffness = 15; s.bending_stiffness = .05
s.tension_damping = s.compression_damping = s.shear_damping = 2; s.bending_damping = .2
s.vertex_group_mass = 'Lord_Cloak_Sewn'; s.pin_stiffness = 1
s.rest_shape_key = flat
c.collision_quality = 8; c.distance_min = .005; c.use_self_collision = True; c.self_distance_min = .0015; c.friction = 5
pc = cl.point_cache; pc.frame_start = start - PREROLL; pc.frame_end = sc.frame_end
key = next((k for k in WIND if k in OUT.stem), None); strength, noise = WIND.get(key, (3.0, .8))
if strength > 0:
    bpy.ops.object.effector_add(type='WIND', location=(0, -2, 1.0), rotation=(math.radians(-90), 0, 0))   # blows toward +Y: from his front to his back
    wind = bpy.context.object; wind.name = 'Lord cloak wind'
    wind.field.shape = 'PLANE'; wind.field.strength = strength; wind.field.noise = noise; wind.field.flow = 0
s.effector_weights.wind = 1.0
sol = cloak.modifiers.new('Thickness', 'SOLIDIFY'); sol.thickness = .002; sol.offset = 0
for n in COLLIDERS:
    ob = bpy.data.objects[n]
    if not any(m.type == 'COLLISION' for m in ob.modifiers): ob.modifiers.new('Cloak contact', 'COLLISION')
    cs = ob.collision; cs.thickness_outer = .003; cs.thickness_inner = .001; cs.cloth_friction = .05

# 4. Save, bake to disk beside the scene, save again.
bpy.context.preferences.filepaths.save_version = 0
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
pc = cloak.modifiers['Cloth'].point_cache; pc.use_disk_cache = True
sc.frame_start = start - PREROLL
with bpy.context.temp_override(scene=sc, active_object=cloak, object=cloak, point_cache=pc):
    bpy.ops.ptcache.bake(bake=True)
sc.frame_start = start
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
report = dict(cloak_vertices=len(verts), rows=ROWS, columns=COLS, top_z=TOP_Z, hem_z=HEM_Z, margin_m=MARGIN, preroll=PREROLL,
              folds=dict(depth_m=FOLD_DEPTH, count=N_FOLDS), vertex_mass=VERTEX_MASS, total_mass_kg=round(VERTEX_MASS * len(verts), 2),
              wind=dict(strength=strength, noise=noise),
              baked=pc.is_baked, colliders=COLLIDERS)
OUT.with_suffix('.json').write_text(json.dumps(report, indent=1)); print('## cloak', report, flush=True)
