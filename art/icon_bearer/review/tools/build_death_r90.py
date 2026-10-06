"""Icon Bearer R90 deaths, body stage: the Hoplite's approved deaths with the Icon Bearer's own kit.

Author, 2026-10-06: "Good, let's get the death's done" on the proposed scope: two unit-specific deaths, melee and
arrow, as the Sentinel (whose R57 deaths, approved 2026-10-06, apply the same two Hoplite sources); the melee death
also fills the healer carrier's doubled-over slot (113); the fire death is shared.

  arrow: Hoplite R2 back/arrow death, art/hoplite/actions/death_physics_r2/death_back_arrow_phases.json
         (author "it works for the ranged death")
  melee: Hoplite R4 knees-first forward death, art/hoplite/actions/death_physics_r4/death_forward_phases.json
         (author "That will do, let's use that, we'll need blood pooling for both")

Both sources were built on Byzantine_Spearman_UniformScale_CANDIDATE.blend, the Icon Bearer's base; the rest is
checked here before the 25 body bones are applied 1:1. Until he lets go, each arm keeps the approved R48 alert idle
arm (standard planted in the left hand, sword low in the right), then hands back to the source arm over two phases
(Sentinel R57 rule) and the hand relaxes from the fist. Released items fall in Blender's rigid-body (Bullet)
simulation against the ground and the falling body. Sentinel rule: the weapon leaves the hand before he hits the
ground. An arrow in the chest from phase 1 (arrow death) and the blood pool in phase 24 follow the Hoplite source
(make_arrow / make_blood, art/hoplite/actions/b2_death.py).

Timeline (30 fps, the source physics rate): 1-25 lead-in from the R82 frame-1 pose (every cloth Basis pose) to
death phase 1; 25-85 hold (cloth settles); death phases at 85 + their physical source frames (82 frames); corpse
hold after. Output feeds bake_walk_cloth_r86.py (one-shot mode).

Run headless on a COPY of the protected R85W scene in D:/CodexArtReviews/icon_bearer_death_<kind>_r90/.
"""
import bpy, sys, json, math, hashlib
from pathlib import Path
import numpy as np, bmesh
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/icon_bearer'))
import ib_common as ib
from ib_common import b1

SOURCE = Path('D:/CodexArtReviews/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend')
SOURCE_SHA = '8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53'
OUT = Path(bpy.data.filepath).parent
KIND = {'icon_bearer_death_arrow_r90': 'arrow', 'icon_bearer_death_melee_r90': 'melee', 'icon_bearer_death_melee_r91': 'melee'}[OUT.name]   # R91: melee head fix
SRC = {'arrow': ROOT / 'art/hoplite/actions/death_physics_r2/death_back_arrow_phases.json',
       'melee': ROOT / 'art/hoplite/actions/death_physics_r4/death_forward_phases.json'}[KIND]
UNIFORM = ROOT / 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
BODY = OUT / (OUT.name + '_BODY.blend'); PFX = f'IB_R90_Death_{KIND.capitalize()}_'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath) == SOURCE_SHA and not BODY.exists()
LEAD, SETTLE, HOLD = 24, 60, 90
D0 = 1 + LEAD + SETTLE                     # frame of death phase 1
ARM_BLEND = (0.67, 0.33)                   # share of the idle arm kept in the two phases after the release phase
LET_GO = (1.0, 0.35)                       # fist share kept at the release phase, then a loose dead-hand curl
STANDARD_RELEASE = 1                       # phase: he lets the standard go as he is struck (later, it tips with him)
TIP_DEG = 6.0                              # the standard leans this far, away from him, over the release phases
TIP_DIR = {'arrow': Vector((0.5, -0.85, 0.0)), 'melee': Vector((1.0, 0.25, 0.0))}[KIND].normalized()  # he falls back / forward

sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == 'CLOTH': m.show_viewport = False; m.show_render = False
std = bpy.data.objects['IB_Icon_Standard']; sword = bpy.data.objects['IB_Spathion']
FAST = ['IB_Mantle_Clasp', 'IB_Mantle_Fastening_-1', 'IB_Mantle_Fastening_1']
play = lambda name: ib.b1.ac.play(rig, bpy.data.actions[name])

# ---- references
play('IB_R82_Restrained_Forearm_Roll'); sc.frame_set(1); bpy.context.view_layer.update()
chest0 = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix).copy(); M0 = std.matrix_world.copy()   # cloth Basis pose
fast0 = {n: bpy.data.objects[n].matrix_world.copy() for n in FAST}
start = {n: pb.matrix_basis.copy() for n, pb in rig.pose.bones.items()}
play('IB_Alert_Vertical_R48'); sc.frame_set(1); bpy.context.view_layer.update()
ctx = b1.Ctx(); mw = rig.matrix_world
idle = {n: pb.matrix_basis.copy() for n, pb in rig.pose.bones.items()}
G = (mw @ rig.pose.bones['hand_l'].matrix).inverted() @ std.matrix_world
SWORD_MOUNT = (mw @ rig.pose.bones['hand_r'].matrix).inverted() @ sword.matrix_world

# ---- source and rest check
d = json.loads(SRC.read_text()); act = next(iter(d['actions'].values())); meta = d['meta']
n_ph = len(act['frames']); times = meta['phase_source_frames']; assert n_ph == 24 and d['fps'] == 30
src_rows = []
for i in range(n_ph):
    row = {}
    for bone, qs in act['rotation_quaternion'].items():
        loc = act['location'].get(bone, [[0, 0, 0]] * n_ph)[i]
        row[bone] = Matrix.LocRotScale(Vector(loc), Quaternion(qs[i]).normalized(), Vector((1, 1, 1)))
    src_rows.append(row)
before = set(bpy.data.armatures)
with bpy.data.libraries.load(str(UNIFORM), link=False) as (lsrc, ldst):
    ldst.armatures = list(lsrc.armatures)
rest_err = None
for arm in set(bpy.data.armatures) - before:
    common = [b.name for b in arm.bones if b.name in rig.data.bones]
    if len(common) >= 25:
        rest_err = max(float(np.abs(np.array(arm.bones[n].matrix_local) - np.array(rig.data.bones[n].matrix_local)).max()) for n in common)
    bpy.data.armatures.remove(arm)
assert rest_err is not None and rest_err < 1e-3, ('rest differs from the source base', rest_err)
release_src = next(i for i, f in enumerate(times) if f >= meta['release_frame'])          # 0-based phase index
# arrow: he drops the sword as the arrow strikes (at the source release, phase 6, it fell through his swinging legs, .bak.v9)
SWORD_RELEASE = {'arrow': 2, 'melee': 7}[KIND]                                             # phase (1-based)
REL = {'l': STANDARD_RELEASE - 1, 'r': SWORD_RELEASE - 1}                                 # 0-based

# ---- per-phase bases: source body, idle arms until release, fists relaxing after
ARM = {s: [n for n in b1.BODY if b1.REGION[n] == 'arm_' + s] for s in 'lr'}
phases = []
for j in range(n_ph):
    full = {n: m.copy() for n, m in idle.items()}
    full.update({n: m.copy() for n, m in src_rows[j].items()})
    for s in 'lr':
        # the idle arm holds through the release phase (no hand jump to fling the item), then blends over two phases
        k = j - REL[s]; w = 1.0 if k < 1 else (ARM_BLEND[k - 1] if k - 1 < len(ARM_BLEND) else 0.0)
        if w > 0:
            for n in ARM[s]:
                a_, b_ = src_rows[j][n], idle[n]
                full[n] = Matrix.LocRotScale(a_.to_translation().lerp(b_.to_translation(), w), a_.to_quaternion().slerp(b_.to_quaternion(), w), None)
        if k >= 0:
            share = LET_GO[0] if k == 0 else LET_GO[1]
            for n in b1.FINGERS:
                if n.endswith('_' + s):
                    full[n] = Quaternion().slerp(idle[n].to_quaternion(), share).to_matrix().to_4x4()
    phases.append(full)

# ---- melee head: author 2026-10-06, "the head seems to bend down and hit the ground first". In the source's forward
# topple the neck folds 45-50 deg (phases 15-18) and the head lands ahead of the chest (phase 17: head 0.10 m, chest
# 0.25 m off the ground). Cap the head's bend from the chest line during the topple, then ease to the source's resting
# angle (27 deg) once the chest is down. Spread over neck_01 and Head; the ranged death is accepted as it is.
HEAD_CAP = {13: 15.0, 14: 15.0, 15: 15.0, 16: 15.0, 17: 15.0, 18: 15.0, 19: 20.0, 20: 24.0} if KIND == 'melee' else {}
head_fix = []
for j, cap in HEAD_CAP.items():
    full = phases[j - 1]
    for n, pb in rig.pose.bones.items(): pb.matrix_basis = full[n]
    bpy.context.view_layer.update()
    P = rig.pose.bones; cy = P['spine_03'].matrix.col[1].xyz.normalized(); hy = P['Head'].matrix.col[1].xyz.normalized()
    bend = math.degrees(cy.angle(hy))
    if bend > cap:
        axis = hy.cross(cy).normalized(); excess = math.radians(bend - cap)
        for n, share in (('neck_01', 0.5), ('Head', 0.5)):
            b1.rotate_local(rig, n, axis, excess * share)
        for n in ('neck_01', 'Head'): full[n] = rig.pose.bones[n].matrix_basis.copy()
        hy2 = rig.pose.bones['Head'].matrix.col[1].xyz.normalized()
        head_fix.append({'phase': j, 'bend_before_deg': round(bend, 1), 'bend_after_deg': round(math.degrees(cy.angle(hy2)), 1)})

# ---- keys
rig.animation_data.action = None
for o in [bpy.data.objects[n] for n in FAST]:
    o.rotation_mode = 'QUATERNION'
    if o.animation_data and o.animation_data.action: o.animation_data.action.use_fake_user = True
rkeys, fkeys, last_q = {}, {n: {} for n in FAST}, {}
def set_pose(basis):
    for n, pb in rig.pose.bones.items(): pb.matrix_basis = basis[n]
    bpy.context.view_layer.update()
def key(f):
    for n, pb in rig.pose.bones.items():
        q = pb.rotation_quaternion.copy(); q.normalize()
        if n in last_q: q.make_compatible(last_q[n])
        last_q[n] = q.copy()
        for field, vv in (('rotation_quaternion', q), ('location', pb.location), ('scale', pb.scale)):
            for i, v in enumerate(vv): rkeys.setdefault((f'pose.bones["{n}"].{field}', i), []).extend((f, float(v)))
    D = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ chest0.inverted()
    for n in FAST:
        o = bpy.data.objects[n]; o.matrix_world = D @ fast0[n]
        for field in ('location', 'rotation_quaternion', 'scale'):
            for i, v in enumerate(getattr(o, field)): fkeys[n].setdefault((field, i), []).extend((f, float(v)))
for i in range(LEAD + 1):
    t = i / LEAD; t = t * t * (3 - 2 * t)
    set_pose({n: Matrix.LocRotScale(start[n].to_translation().lerp(phases[0][n].to_translation(), t),
                                    start[n].to_quaternion().slerp(phases[0][n].to_quaternion(), t), None) for n in start})
    key(1 + i)
set_pose(phases[0]); key(D0)
PF = [D0 + t for t in times]               # phase frames (fractional, physical timing)
for j in range(1, n_ph):
    set_pose(phases[j]); key(PF[j])
END = int(math.ceil(PF[-1])) + HOLD
set_pose(phases[-1]); key(END)
death = ib.b1.ac.write_keys(PFX + 'Body', rig, rkeys); death.use_fake_user = True
for n in FAST: ib.b1.ac.write_keys(PFX + 'Fastener_' + n, bpy.data.objects[n], fkeys[n]).use_fake_user = True
ib.b1.ac.play(rig, death)

# ---- held item tracks (in the hand) and the corpse's lowest points
held = {'standard': {}, 'sword': {}}
for f in range(1, END + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    held['standard'][f] = (mw @ rig.pose.bones['hand_l'].matrix) @ G
    held['sword'][f] = (mw @ rig.pose.bones['hand_r'].matrix) @ SWORD_MOUNT
REL_F = {'standard': int(round(PF[STANDARD_RELEASE - 1])), 'sword': int(round(PF[SWORD_RELEASE - 1]))}
# A planted standard does not sink: the held pole rides on the ground (the hand slides on it).
std_low = min(v.co.z for v in std.data.vertices)
planted_lift = {}
for f, M in held['standard'].items():
    low = (M @ Vector((0, 0, std_low))).z
    if low < b1.GROUND_Z + 0.003:
        planted_lift[f] = b1.GROUND_Z + 0.003 - low; held['standard'][f] = Matrix.Translation((0, 0, planted_lift[f])) @ M
# Let go from rest: Blender moves an animated (kinematic) body once per frame while Bullet steps 20 times, so any
# motion in the hand reaches Bullet about 20x too fast (a 0.3 m/s hand flung the sword 2.6 m, .bak.v4). The item
# holds still for its last two frames in the hand and falls from rest under gravity (Sentinel R57: no throw).
handoff = {}
for k in ('standard', 'sword'):
    r0 = REL_F[k]; v = (held[k][r0].translation - held[k][r0 - 2].translation) * 15.0
    for f in (r0 - 1, r0): held[k][f] = held[k][r0 - 2].copy()
    handoff[k] = {'hand_mps_at_release': [round(x, 3) for x in v], 'item_mps': [0.0, 0.0, 0.0]}
planted_lift = {f: v for f, v in planted_lift.items() if f <= REL_F['standard']}
# Lean as he lets go, applied to the visible track and the physics proxy alike: the standard tips TIP_DEG away from
# him about its butt; the sword's blade swings SWORD_LEAN outward (his right, -X) about the grip, so it falls away
# from his legs (dropped straight it stood on its point and toppled onto his foot, .bak.v10). Reached three frames
# before release and held, so Bullet takes it from rest.
SUBSTEPS, SWORD_LEAN = 20, 25.0
std_butt_local = Vector((0, 0, min(v.co.z for v in std.data.vertices)))
for k in ('standard', 'sword'):
    r0 = REL_F[k]
    for f in range(r0 - 4, r0 + 1):
        u = min(1.0, (f - (r0 - 5)) / 3.0); M = held[k][f]
        if k == 'standard':
            pivot = M @ std_butt_local; axis = Vector((0, 0, 1)).cross(TIP_DIR).normalized(); ang = TIP_DEG * u
        else:
            pivot = M.translation.copy(); axis = Vector((0, 1, 0)); ang = SWORD_LEAN * u
        held[k][f] = Matrix.Translation(pivot) @ Quaternion(axis, math.radians(ang)).to_matrix().to_4x4() @ Matrix.Translation(-pivot) @ M

# ---- rigid-body drop (Bullet): items kinematic in the hand, dynamic from release; ground and corpse passive
rbcol = bpy.data.collections.new(PFX + 'Rigid_Body'); sc.collection.children.link(rbcol)
bpy.ops.rigidbody.world_add(); rbw = sc.rigidbody_world; rbw.collection = rbcol
rbw.substeps_per_frame = SUBSTEPS; rbw.solver_iterations = 30
ew = rbw.effector_weights; ew.all = 1.0; ew.gravity = 1.0   # 'all' scales gravity too; only gravity acts on the items:
for fld in ('force', 'vortex', 'magnetic', 'harmonic', 'charge', 'lennardjones', 'wind', 'curve_guide', 'texture', 'smokeflow', 'turbulence', 'drag', 'boid'):
    setattr(ew, fld, 0.0)                 # the banners' headwind field must not blow the dropped items away
rbw.point_cache.frame_start = 1; rbw.point_cache.frame_end = END
def link(o): rbcol.objects.link(o); return o
def add_rb(o, kind, shape, mass=1.0, friction=0.8, bounce=0.05):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.rigidbody.object_add(type=kind); o.select_set(False)
    rb = o.rigid_body; rb.collision_shape = shape; rb.mass = mass; rb.friction = friction; rb.restitution = bounce
    rb.collision_margin = 0.002; rb.linear_damping = 0.1; rb.angular_damping = 0.3
    return rb
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new(PFX + 'RB_Ground'); bm.to_mesh(me); bm.free()
ground = bpy.data.objects.new(PFX + 'RB_Ground', me); sc.collection.objects.link(ground); link(ground)
ground.scale = (20, 20, 0.2); ground.location = (0, 0, b1.GROUND_Z - 0.1); ground.hide_render = True
add_rb(ground, 'PASSIVE', 'BOX', friction=0.9)
corpse = []
# Corpse colliders: body, legs, feet, lamellar; not the arms (the gripping hands sit inside the held items). The
# items start at rest and clear of them, so the falling body nudges a dropped item aside instead of passing through it
# (ground-only drops let his legs sweep through the sword, .bak.v8-.bak.v11; the earlier flights were the wind).
for name in ('Male_Peasant_Body', 'Male_Peasant_Legs', 'Male_Peasant_Feet', 'IB_Varangian_Lamellar_Torso'):
    s_ = bpy.data.objects[name]; c_ = s_.copy(); c_.data = s_.data.copy(); c_.name = PFX + 'RB_' + name
    sc.collection.objects.link(c_); link(c_); c_.hide_render = True
    for m in list(c_.modifiers):
        if m.type not in ('ARMATURE',): c_.modifiers.remove(m)
    rb = add_rb(c_, 'PASSIVE', 'MESH'); rb.kinematic = True; rb.use_deform = True; rb.mesh_source = 'DEFORM'
    corpse.append(c_)
def proxy(name, parts, track):
    """A convex proxy built in the item's own space from its visible parts; keyed to the hand until release."""
    sc.frame_set(1); bpy.context.view_layer.update()
    inv = track[1].inverted(); verts = []
    for p in parts:
        ev = p.evaluated_get(bpy.context.evaluated_depsgraph_get()); me_ = ev.to_mesh()
        verts += [tuple(inv @ (ev.matrix_world @ v.co)) for v in me_.vertices]; ev.to_mesh_clear()
    bmh = bmesh.new()
    for v in verts: bmh.verts.new(v)
    bmesh.ops.convex_hull(bmh, input=list(bmh.verts))
    me_ = bpy.data.meshes.new(name); bmh.to_mesh(me_); bmh.free(); me_.update()
    o = bpy.data.objects.new(name, me_); sc.collection.objects.link(o); link(o); o.hide_render = True
    o.rotation_mode = 'QUATERNION'
    return o, verts
items = {}
std_proxy, std_pts = proxy(PFX + 'RB_Standard', [std, bpy.data.objects['IB_Standard_Ornaments']], held['standard'])
sword_proxy, sword_pts = proxy(PFX + 'RB_Sword', [sword], held['sword'])
for k, o, mass in (('standard', std_proxy, 3.0), ('sword', sword_proxy, 1.2)):
    rb = add_rb(o, 'ACTIVE', 'CONVEX_HULL', mass=mass)
    keys = {}
    for f in range(1, REL_F[k] + 1):
        M = held[k][f]
        o.matrix_world = M
        for field in ('location', 'rotation_quaternion'):
            for i, v in enumerate(getattr(o, field)): keys.setdefault((field, i), []).extend((f, float(v)))
        keys.setdefault(('rigid_body.kinematic', 0), []).extend((f, 1.0))
    keys[('rigid_body.kinematic', 0)].extend((REL_F[k] + 1, 0.0))
    ib.b1.ac.write_keys(o.name + '_Hand', o, keys, interpolation='CONSTANT')
    items[k] = o
with bpy.context.temp_override(point_cache=rbw.point_cache):
    bpy.ops.ptcache.bake(bake=True)
sim = {k: {} for k in items}
for f in range(1, END + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    for k, o in items.items(): sim[k][f] = o.matrix_world.copy()
lowest = {k: min((sim[k][END] @ Vector(v)).z for v in (std_pts if k == 'standard' else sword_pts)) for k in items}
# The banners' sewn crossbar edges must stay above the floor: the hull (pole + ornaments) let the standard land with
# them 1-3 cm under, and the pinned cloth was dragged into the ground (r90c). Lift the landed standard so every sewn
# edge point clears the floor by 12 mm (a 1-3 cm correction: it rests on its crossbar edge). Hull-in-cloth sank (v13).
edge_local = []
for nm in ('IB_R84_Native_IB_Banner', 'IB_R84_Native_IB_Standard_Side_Cloth_Left', 'IB_R84_Native_IB_Standard_Side_Cloth_Right'):
    po = bpy.data.objects[nm]; pm = next(x for x in po.modifiers if x.type == 'CLOTH'); gp = po.vertex_groups[pm.settings.vertex_group_mass]
    basis = po.data.shape_keys.key_blocks['Basis'].data
    edge_local += [M0.inverted() @ basis[v.index].co for v in po.data.vertices if any(x.group == gp.index and x.weight > .99999 for x in v.groups)]
edge_lift = {}
for f in range(REL_F['standard'] + 1, END + 1):
    low = min((sim['standard'][f] @ p).z for p in edge_local)
    if low < b1.GROUND_Z + 0.012:
        edge_lift[f] = b1.GROUND_Z + 0.012 - low; sim['standard'][f] = Matrix.Translation((0, 0, edge_lift[f])) @ sim['standard'][f]
rbw.enabled = False
for o in [ground] + corpse + list(items.values()): o.hide_viewport = True

# ---- key the visible items: in the hand to release, the simulation after
for con in std.constraints: con.mute = True       # the standard no longer copies the palm socket: keyed below
sw_world = sword.matrix_world.copy(); sword.parent = None; sword.matrix_world = sw_world
for k, obj in (('standard', std), ('sword', sword)):
    obj.rotation_mode = 'QUATERNION'; keys = {}; prev = None
    for f in range(1, END + 1):
        obj.matrix_world = held[k][f] if f <= REL_F[k] else sim[k][f]
        q = obj.rotation_quaternion.copy()
        if prev is not None: q.make_compatible(prev)
        obj.rotation_quaternion = q; prev = q.copy()
        for field in ('location', 'rotation_quaternion', 'scale'):
            for i, v in enumerate(getattr(obj, field)): keys.setdefault((field, i), []).extend((f, float(v)))
    ib.b1.ac.write_keys(PFX + k.capitalize(), obj, keys).use_fake_user = True

# ---- arrow (arrow death) and blood pool (phase 24), as the Hoplite source
def flat_material(name, colour):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF'); bsdf.inputs['Base Color'].default_value = colour
    bsdf.inputs['Roughness'].default_value = 0.35 if 'Blood' in name else 0.6
    m.diffuse_color = colour; return m
arrow_info = None
if meta['arrow']:
    A = meta['arrow']; sc.frame_set(D0); bpy.context.view_layer.update()
    chest = mw @ rig.pose.bones['spine_03'].head; right, up = A['ray_from_chest']; inside = chest + Vector((-right, 0.0, up))
    lam = bpy.data.objects['IB_Varangian_Lamellar_Torso']; co, tris = b1.ac.world_mesh(lam)
    hit = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True).ray_cast(inside, Vector((0.0, -1.0, 0.0)))[0]
    assert hit is not None, 'no lamellar in front of the chest'
    out = Vector((-A['out_dir'][1], -A['out_dir'][0], A['out_dir'][2])).normalized(); tip = hit - out * A['embed']
    bm = bmesh.new(); r, L = A['radius'], A['length']; ring = 6
    bot = [bm.verts.new((r * math.cos(2 * math.pi * j / ring), r * math.sin(2 * math.pi * j / ring), 0.0)) for j in range(ring)]
    top = [bm.verts.new((v.co.x, v.co.y, L)) for v in bot]
    for j in range(ring): bm.faces.new((bot[j], bot[(j + 1) % ring], top[(j + 1) % ring], top[j]))
    bm.faces.new(list(reversed(bot))); bm.faces.new(top); nshaft = len(bm.faces)
    vl, vh = A['vane']
    for j in range(3):
        a_ = 2 * math.pi * j / 3; dv = Vector((math.cos(a_), math.sin(a_), 0.0)); z0, z1 = L - 0.02 - vl, L - 0.02
        bm.faces.new([bm.verts.new(dv * r + Vector((0, 0, z0))), bm.verts.new(dv * r + Vector((0, 0, z1))),
                      bm.verts.new(dv * (r + vh) + Vector((0, 0, z1 - 0.02))), bm.verts.new(dv * (r + vh) + Vector((0, 0, z0 + 0.03)))])
    me = bpy.data.meshes.new(PFX + 'Arrow'); bm.to_mesh(me); bm.free()
    me.materials.append(flat_material('IB_R90_Arrow_Shaft', (0.52, 0.38, 0.22, 1.0))); me.materials.append(flat_material('IB_R90_Arrow_Fletching', (0.86, 0.85, 0.80, 1.0)))
    for p in me.polygons: p.material_index = 0 if p.index < nshaft else 1
    arrow = bpy.data.objects.new(PFX + 'Arrow', me); sc.collection.objects.link(arrow)
    arrow.parent = rig; arrow.parent_type = 'BONE'; arrow.parent_bone = 'spine_03'; bpy.context.view_layer.update()
    arrow.matrix_world = Matrix.Translation(tip) @ Vector((0, 0, 1)).rotation_difference(out).to_matrix().to_4x4()
    arrow_info = {'entry_m': [round(x, 3) for x in hit], 'out_dir': [round(x, 3) for x in out], 'visible_m': round(L - A['embed'], 3)}
B = meta['blood']; sc.frame_set(END); bpy.context.view_layer.update()
c = rig.matrix_world.inverted() @ (mw @ rig.pose.bones['spine_02'].head)
rng = np.random.default_rng(B['seed']); n = 28; lo, hi = B['radius']
radii = lo + (hi - lo) * (0.5 + 0.5 * np.sin(np.linspace(0, 2 * np.pi, n, endpoint=False) * 3 + 0.7)); radii = radii * (0.85 + 0.3 * rng.random(n))
radii = np.convolve(np.concatenate([radii[-2:], radii, radii[:2]]), np.ones(5) / 5, mode='valid')
bm = bmesh.new(); ringv = [bm.verts.new((c.x + radii[j] * math.cos(2 * math.pi * j / n), c.y + radii[j] * math.sin(2 * math.pi * j / n), b1.GROUND_Z + 0.0015)) for j in range(n)]
bm.faces.new(ringv); me = bpy.data.meshes.new(PFX + 'Blood'); bm.to_mesh(me); bm.free(); me.materials.append(flat_material('IB_R90_Blood', tuple(B['colour'])))
blood = bpy.data.objects.new(PFX + 'Blood', me); sc.collection.objects.link(blood); blood.parent = rig; blood.matrix_parent_inverse = Matrix.Identity(4)
B24 = int(math.floor(PF[-1]))
ib.b1.ac.write_keys(PFX + 'Blood_Phase24', blood, {('hide_render', 0): [1, 1.0, B24 - 1, 1.0, B24, 0.0], ('hide_viewport', 0): [1, 1.0, B24 - 1, 1.0, B24, 0.0]}, interpolation='CONSTANT')   # visible AT phase 24

# ---- checks on the saved tracks
def world_pts(o):
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me_ = ev.to_mesh()
    p = np.array([tuple(ev.matrix_world @ v.co) for v in me_.vertices]); ev.to_mesh_clear(); return p
rows = []
for j, f in enumerate(PF):
    sc.frame_set(math.floor(f), subframe=f % 1); bpy.context.view_layer.update()
    body_low = min(float(world_pts(bpy.data.objects[nm])[:, 2].min()) for nm in ('Male_Peasant_Body', 'Male_Peasant_Legs', 'Male_Peasant_Feet', 'Male_Peasant_Arms'))
    rows.append({'phase': j + 1, 'frame': round(f, 3), 'body_low_mm': round((body_low - b1.GROUND_Z) * 1000, 1),
                 'standard_low_mm': round((float(world_pts(std)[:, 2].min()) - b1.GROUND_Z) * 1000, 1),
                 'sword_low_mm': round((float(world_pts(sword)[:, 2].min()) - b1.GROUND_Z) * 1000, 1)})
sc.frame_start, sc.frame_end = 1, END; sc.render.fps = 30; sc.frame_set(D0)
sc['review_stage'] = OUT.name + ', body stage (no cloth yet)'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(BODY), compress=True)
rep = {'stage': 'body', 'stem': OUT.name, 'prefix': PFX, 'kind': KIND, 'oneshot': True, 'source_scene': str(SOURCE), 'source_sha256': SOURCE_SHA,
       'body_file': BODY.name, 'body_sha256': sha(BODY), 'action': death.name,
       'motion_source': {'file': SRC.relative_to(ROOT).as_posix(), 'sha256': sha(SRC), 'base': d['base'], 'rest_max_abs_diff': rest_err},
       'frames': {'lead_in': [1, 1 + LEAD], 'walk': [D0, END], 'review': [D0, END], 'cycle_frames': 0, 'phase_frames': PF, 'fps': 30},
       'release_phase': {'standard': STANDARD_RELEASE, 'sword': SWORD_RELEASE}, 'release_frame': REL_F,
       'standard_lean_at_release_deg': TIP_DEG, 'standard_lean_dir': list(TIP_DIR), 'sword_lean_out_deg': SWORD_LEAN, 'handoff_velocity': handoff,
       'standard_planted_lift_max_mm': round(max(planted_lift.values(), default=0.0) * 1000, 1), 'standard_edge_lift_max_mm': round(max(edge_lift.values(), default=0.0) * 1000, 1),
       'items_final_lowest_mm': {k: round((v - b1.GROUND_Z) * 1000, 1) for k, v in lowest.items()},
       'arrow': arrow_info, 'blood_visible_from_frame': B24, 'head_fix': head_fix, 'phases': rows,
       'carrier': {'arrow': 'state 111, slots 896-1087, 24 phases at 3 updates (75 ms), 24 held', 'melee': 'states 114-116 (slots 1088-1279) and 113 (1280-1471), 24 phases at about 4 updates (100 ms)'}[KIND],
       'limits': ['Rigid-body item drops are a Bullet simulation against a 20 m ground box and deforming copies of the body, legs, feet and lamellar (not the arms); convex hulls; gravity only.',
                  'Lead-in and settle frames are a cloth warm-up, not reviewed motion.', 'No cloth in this stage.']}
(OUT / 'body_receipt.json').write_text(json.dumps(rep, indent=1))
assert sha(SOURCE) == SOURCE_SHA
print('## R90 body saved', KIND, rep['body_sha256'], 'rest diff', rest_err, 'release', REL_F, 'items low', rep['items_final_lowest_mm'], flush=True)
