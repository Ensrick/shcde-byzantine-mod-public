"""Icon Bearer R86 walk, cloth stage: the accepted cloth recipes re-simulated on the walk.

Cape: the author-accepted R85W solver (2026-10-05) copied unchanged (Blender 4.4 Cotton, quality 12,
collision quality 8, 195 sewn neckline vertices, zero goals on the free fabric, five actual animated
body colliders, cape-only Wind 5 / Flow 0). Only its inputs change: sewn targets follow the walking
chest (spine_03), with R85W's one-substep pin-lead compensation; the R85W recovery-drag key is not
used (air stays 1, Cotton). Banners: the R84D proxies copied unchanged (soft .20 goals, sewn crossbar
edge, Wind 65 / Flow 1, dense standard collider); targets follow the walking standard. Pendants are
rigid followers of their simulated cages and the eagle print conforms to the main banner, as R84D.
No output filtering, projection or loop blending.

Run on a COPY of the body stage named icon_bearer_walk_r86_INPUT.blend (headless runner).
"""
import bpy, sys, json, math, hashlib, shutil, struct
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/icon_bearer'))
import ib_common as ib
EXECUTED = Path(__file__).read_text(encoding='utf-8')
OUT = Path(bpy.data.filepath).parent
INPUT = OUT / (OUT.name + '_INPUT.blend'); FINAL = OUT / (OUT.name + '_LOCAL.blend')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
# --reuse-cape-cache=DIR: the complete cape cache of an earlier identical run (same INPUT and solver setup)
REUSE = next((Path(a.split('=', 1)[1]) for a in sys.argv if a.startswith('--reuse-cape-cache=')), None)
# --cape-headwind: the cape feels the banners' steady headwind (65 / Flow 1) instead of R85W's gentle 5 / Flow 0,
# standing in for the air a runner meets (the treadmill body does not travel).
CAPE_HEADWIND = '--cape-headwind' in sys.argv
# --cape-air=X: native air drag on the cape (Cotton 1). Velocity damping only, no positional goals.
CAPE_AIR = next((float(a.split('=', 1)[1]) for a in sys.argv if a.startswith('--cape-air=')), 1.0)
# --cape-scabbard-collider: the actual scabbard surface joins the cape's colliders (the run swings it into the cape)
CAPE_SCABBARD = '--cape-scabbard-collider' in sys.argv
# --ground-collider: the ground joins the cape's and the banners' colliders (deaths lay them on the floor);
# the banners also get the five body colliders, as a falling standard can land on him.
GROUND = '--ground-collider' in sys.argv
# --cape-sleeve-colliders: the padded sleeves (over the arm collider, thicker) also hold the cape off (the thrust's
# draw pushed the sword-arm sleeve through it). Copies keep the sleeves' armature/thickness modifiers.
SLEEVES = '--cape-sleeve-colliders' in sys.argv
# --settle-drag: the accepted R85W recovery drag (air 1 -> 12, eased) for one-shot deaths, from phase 18 (he lands)
# to phase 24, held after: velocity damping only, so the cape comes to rest on the corpse instead of rippling on.
SETTLE = '--settle-drag' in sys.argv
SETTLE_BANNERS = SETTLE and '--settle-cape-only' not in sys.argv   # a standing action keeps the banners' wind
body = json.loads((OUT / 'body_receipt.json').read_text())
assert Path(bpy.data.filepath).resolve() == INPUT.resolve() and sha(INPUT) == body['body_sha256'] and not FINAL.exists()
sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
WALK0, END = body['frames']['walk']; CYC = body['frames']['cycle_frames']; PFX = body.get('prefix', 'IB_R86_Walk_')
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == 'CLOTH': m.show_viewport = False; m.show_render = False

def copy_settings(a, b):
    for p in a.bl_rna.properties:
        if p.is_readonly or p.identifier == 'rna_type': continue
        try: setattr(b, p.identifier, getattr(a, p.identifier))
        except (TypeError, ValueError, AttributeError): pass
def mesh_world(o):
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    p = np.array([tuple(ev.matrix_world @ v.co) for v in me.vertices]); ev.to_mesh_clear(); return p
def fresh_copy(src, name):
    o = src.copy(); o.data = src.data.copy(); o.name = name; o.data.name = name
    sc.collection.objects.link(o); o.animation_data_clear()
    if o.data.shape_keys: o.data.shape_keys.animation_data_clear()
    o.hide_viewport = False; o.hide_render = False; o.hide_set(False)
    return o
def replace_targets(o, label, targets):
    """Keep Basis; replace every other absolute key with one target per frame (dict f -> (N,3) local)."""
    for k in list(o.data.shape_keys.key_blocks)[1:]: o.shape_key_remove(k)
    o.data.shape_keys.use_relative = False; keys = {('eval_time', 0): []}
    for f in range(1, END + 1):
        k = o.shape_key_add(name=f'{label} {f}'); k.interpolation = 'KEY_LINEAR'
        k.data.foreach_set('co', targets[f].astype(np.float32).ravel()); keys[('eval_time', 0)].extend((f, k.frame))
    ib.b1.ac.write_keys(PFX + label.replace(' ', '_'), o.data.shape_keys, keys).use_fake_user = True

# Reference poses: R82 frame 1 (where every cloth Basis was captured), then the walk.
std = bpy.data.objects['IB_Icon_Standard']
walk = bpy.data.actions[body['action']]
ib.b1.ac.play(rig, bpy.data.actions['IB_R82_Restrained_Forearm_Roll']); sc.frame_set(1); bpy.context.view_layer.update()
chest0 = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix).copy(); M0 = std.matrix_world.copy()
# Pendant rest display matrices exactly as R84D used them (its source physics receipt); the R84D keys
# start at frame 61, so the frame-1 evaluation is not the rest fit.
PHYS = json.loads(Path('D:/CodexArtReviews/icon_bearer_free_cloth_r83f/physics_receipt.json').read_text())
prec = {r['object']: r for r in PHYS['native_cloths'][1:]}
pend0 = {n: Matrix(rr['pendant_initial_display_world'][f'IB_Standard_Pendant_{n}']) for rr in prec.values()
         for n in range(1, 6) if f'IB_Standard_Pendant_{n}' in rr.get('pendant_initial_display_world', {})}
assert sorted(pend0) == [1, 2, 3, 4, 5]
ib.b1.ac.play(rig, walk); sc.frame_set(1); bpy.context.view_layer.update()
start_err = {'standard': float(np.abs(np.array(std.matrix_world) - np.array(M0)).max()),
             'chest': float(np.abs(np.array(rig.matrix_world @ rig.pose.bones['spine_03'].matrix) - np.array(chest0)).max())}
assert max(start_err.values()) < 1e-4, start_err          # the walk's lead-in starts at the cloth Basis pose
chestD, stdD = {}, {}
for f in range(1, END + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    chestD[f] = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ chest0.inverted()
    stdD[f] = std.matrix_world @ M0.inverted()

# ---- cape: exact R85W solver, new walking sewn targets
W = bpy.data.objects['IB_R85_Cape_Solver']; Wm = next(m for m in W.modifiers if m.type == 'CLOTH')
cape = fresh_copy(W, PFX + 'Cape')
assert cape.matrix_world == Matrix.Identity(4) and cape.parent is None
cm = next(m for m in cape.modifiers if m.type == 'CLOTH'); copy_settings(Wm.settings, cm.settings); copy_settings(Wm.collision_settings, cm.collision_settings)
cm.settings.air_damping = CAPE_AIR                           # Cotton 1 unless --cape-air; R85W's recovery drag key not copied
if CAPE_HEADWIND: cm.settings.effector_weights.collection = bpy.data.collections['IB_R84_Only_Steady_Headwind']
if SETTLE:
    pf = body['frames']['phase_frames']; s0, s1 = pf[17], pf[23]; akeys = []
    for f in range(1, END + 1):
        u = min(1.0, max(0.0, (f - s0) / (s1 - s0))); u = u * u * (3 - 2 * u); akeys.extend((f, CAPE_AIR + (12.0 - CAPE_AIR) * u))
    ib.b1.ac.write_keys(PFX + 'Cape_Settle_Drag', cape, {(cm.settings.path_from_id('air_damping'), 0): akeys}).use_fake_user = True
def ground_collider():
    g = bpy.data.objects.get(PFX + 'Collider_Ground')
    if g: return g
    # A closed 20 x 20 x 0.4 m box, top face at the floor (the render Ground plane is thin and too small: cloth went
    # through it, .bak r90/r90b).
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new(PFX + 'Collider_Ground'); bm.to_mesh(me); bm.free()
    g = bpy.data.objects.new(PFX + 'Collider_Ground', me); sc.collection.objects.link(g)
    g.scale = (20.0, 20.0, 0.4); g.location = (0.0, 0.0, ib.b1.GROUND_Z - 0.2); g.hide_render = True; g['collision_source'] = 'floor box at GROUND_Z'
    g.modifiers.new('Ground collision', 'COLLISION'); g.collision.thickness_outer = .004; g.collision.thickness_inner = .02
    g.collision.cloth_friction = 2.0; g.collision.use_culling = False; g.collision.use_normal = False
    return g
body5 = cm.collision_settings.collection
if CAPE_SCABBARD or GROUND or SLEEVES:
    coll = bpy.data.collections.new(PFX + 'Cape_Colliders'); sc.collection.children.link(coll)
    for o in body5.objects: coll.objects.link(o)
    if GROUND: coll.objects.link(ground_collider())
    if SLEEVES:
        for sn in ('Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R'):
            src_s = bpy.data.objects[sn]; cs = src_s.copy(); cs.data = src_s.data.copy(); cs.name = PFX + 'Collider_' + sn
            coll.objects.link(cs); cs.animation_data_clear(); cs.hide_render = True; cs['collision_source'] = sn
            for mod in list(cs.modifiers):
                if mod.type == 'SUBSURF': cs.modifiers.remove(mod)
            cs.modifiers.new('Actual sleeve collision', 'COLLISION')
            cs.collision.thickness_outer = .003; cs.collision.thickness_inner = .001; cs.collision.cloth_friction = .05
            cs.collision.use_culling = False; cs.collision.use_normal = False
    cm.collision_settings.collection = coll
if CAPE_SCABBARD:
    srcs = bpy.data.objects['IB_Scabbard']; col = srcs.copy(); col.data = srcs.data.copy(); col.name = PFX + 'Collider_IB_Scabbard'
    coll.objects.link(col); col.animation_data_clear(); col.hide_render = True; col['collision_source'] = 'IB_Scabbard'
    col.matrix_world = srcs.matrix_world.copy()
    cmod = col.modifiers.new('Actual scabbard collision', 'COLLISION')
    col.collision.thickness_outer = .003; col.collision.thickness_inner = .001; col.collision.cloth_friction = .05
    col.collision.use_culling = False; col.collision.use_normal = True
    cm.collision_settings.collection = coll
assert cm.settings.vertex_group_mass == 'R85 original sewn neckline only' and cm.settings.quality == 12 and abs(cm.settings.mass - .3) < 1e-6
grp = cape.vertex_groups[cm.settings.vertex_group_mass]
pins = [v.index for v in cape.data.vertices if any(g.group == grp.index and g.weight > .99999 for g in v.groups)]
assert len(pins) == 195, len(pins)
basis = np.array([v.co[:] for v in cape.data.shape_keys.key_blocks['Basis'].data])
Q = cm.settings.quality; desired, targets, prev = {}, {}, None
for f in range(1, END + 1):
    D = np.array(chestD[f]); full = basis @ D[:3, :3].T + D[:3, 3]
    desired[f] = full[pins].copy()
    t = desired[f] if prev is None else (Q * desired[f] + prev) / (Q + 1)   # R85W measured one-substep lead
    full[pins] = t; prev = t; targets[f] = full
replace_targets(cape, 'Walk sewn cape target', targets)
cm.settings.rest_shape_key = cape.data.shape_keys.key_blocks['Basis']
cache = cm.point_cache; cache.frame_start = 1; cache.frame_end = END; cache.use_disk_cache = True; cache.name = cape.name
cape['r86_walk_display'] = True
for n in ('IB_R85_Cape', 'IB_R85_Cape_Solver'): bpy.data.objects[n].hide_render = True; bpy.data.objects[n].hide_viewport = True

# ---- banners: exact R84D proxies, new walking pole targets; pendants and print follow
cloths = [{'obj': cape, 'mod': cm, 'pins': pins, 'kind': 'cape', 'N': len(cape.data.vertices), 'desired': desired, 'followers': []}]
for name, numbers in [('IB_Banner', [2, 3, 4]), ('IB_Standard_Side_Cloth_Left', [1]), ('IB_Standard_Side_Cloth_Right', [5])]:
    src = bpy.data.objects['IB_R84_Native_' + name]; sm = next(m for m in src.modifiers if m.type == 'CLOTH')
    o = fresh_copy(src, PFX + name); m = next(a for a in o.modifiers if a.type == 'CLOTH')
    copy_settings(sm.settings, m.settings); copy_settings(sm.collision_settings, m.collision_settings)
    if GROUND:
        bc = bpy.data.collections.get(PFX + 'Banner_Colliders')
        if bc is None:
            bc = bpy.data.collections.new(PFX + 'Banner_Colliders'); sc.collection.children.link(bc)
            for o2 in list(m.collision_settings.collection.objects) + list(body5.objects) + [ground_collider()]: bc.objects.link(o2)
        m.collision_settings.collection = bc
    assert o.parent is None and o.matrix_world == Matrix.Identity(4) and m.settings.vertex_group_mass == 'Only actual crossbar sewn edge'
    world = np.array([v.co[:] for v in o.data.shape_keys.key_blocks['Basis'].data])
    targets = {}
    for f in range(1, END + 1):
        D = np.array(stdD[f]); targets[f] = world @ D[:3, :3].T + D[:3, 3]
    replace_targets(o, f'Walk pole target {name}', targets)
    m.settings.rest_shape_key = o.data.shape_keys.key_blocks['Basis']
    if SETTLE_BANNERS:   # a fallen banner: its headwind fades out and air drag rises over the landing (phases 18-24)
        pf = body['frames']['phase_frames']; s0, s1 = pf[17], pf[23]; air0 = m.settings.air_damping; wk, ak = [], []
        for f in range(1, END + 1):
            u = min(1.0, max(0.0, (f - s0) / (s1 - s0))); u = u * u * (3 - 2 * u)
            wk.extend((f, 1.0 - u)); ak.extend((f, air0 + (12.0 - air0) * u))
        ib.b1.ac.write_keys(PFX + name + '_Settle', o, {(m.settings.effector_weights.path_from_id('wind'), 0): wk, (m.settings.path_from_id('air_damping'), 0): ak}).use_fake_user = True
    g = o.vertex_groups[m.settings.vertex_group_mass]
    bpins = [v.index for v in o.data.vertices if any(x.group == g.index and x.weight > .99999 for x in v.groups)]
    N = len(o.data.vertices) - 8 * len(numbers); followers = []
    assert N == prec[name]['fabric_vertices'], (name, N)
    for j, n in enumerate(numbers):
        ids = list(range(N + 8 * j, N + 8 * j + 8)); orig = bpy.data.objects[f'IB_R84_Pendant_{n}']
        clone = orig.copy(); clone.data = orig.data.copy(); clone.animation_data_clear(); clone.name = f'{PFX}Pendant_{n}'
        sc.collection.objects.link(clone); clone.hide_render = False; clone.hide_viewport = False; orig.hide_render = True
        followers.append({'display': clone, 'ids': ids, 'source_world': world[ids].copy(), 'matrix': pend0[n], 'keys': {}, 'previous': None})
    c = m.point_cache; c.frame_start = 1; c.frame_end = END; c.use_disk_cache = True; c.name = o.name
    src.hide_render = True; src.hide_viewport = True; o['r86_walk_display'] = True
    cloths.append({'obj': o, 'mod': m, 'pins': bpins, 'kind': name, 'N': N, 'targets_world': targets, 'followers': followers})
oldprint = bpy.data.objects['IB_R84_Conforming_Eagle_Print']; oldprint.hide_render = True; oldprint.hide_viewport = True
origprint = bpy.data.objects['IB_R45_Conforming_Eagle_Print']
pr = origprint.copy(); pr.data = origprint.data.copy(); pr.name = PFX + 'Conforming_Eagle_Print'; sc.collection.objects.link(pr)
pr.animation_data_clear(); pr.data.shape_keys.animation_data_clear(); pr.data.shape_keys.use_relative = False
for k in list(pr.data.shape_keys.key_blocks)[1:]: pr.shape_key_remove(k)
pr.hide_viewport = False; pr.hide_render = False
npz = dict(np.load(ROOT / 'art/icon_bearer/review/middle_drape_r45/print_binding.npz'))

# Colliders on for the bake only (actual animated body copies, dense standard collider).
flags = []
for c in cloths:
    for o in c['mod'].collision_settings.collection.objects:
        for a in o.modifiers:
            if a.type == 'COLLISION':
                flags.append((o, a, a.show_viewport, a.show_render, o.hide_viewport))
                o.hide_viewport = False; o.hide_set(False); a.show_viewport = True; a.show_render = True
sc.frame_start, sc.frame_end = 1, END; sc.render.fps = 30; sc.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(INPUT), compress=True)
cache_dir = OUT / ('blendcache_' + INPUT.stem)

printkeys = {('eval_time', 0): []}; reports = []
for c in cloths:
    o, m = c['obj'], c['mod']
    if c['kind'] == 'cape' and REUSE:
        src_files = sorted(REUSE.glob(m.point_cache.name + '_*.bphys')); assert len(src_files) == END, len(src_files)
        cache_dir.mkdir(exist_ok=True)
        for q_ in src_files: shutil.copy2(q_, cache_dir / q_.name)
        print('## R86 reused cape cache', REUSE, flush=True)
    else:
        m.show_viewport = True; m.show_render = True; sc.frame_set(1); bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        print('## R86 bake', o.name, len(o.data.vertices), flush=True)
        with bpy.context.temp_override(point_cache=m.point_cache, object=o, active_object=o): bpy.ops.ptcache.bake(bake=True)
        assert m.point_cache.is_baked
    files = sorted(cache_dir.glob(m.point_cache.name + '_*.bphys')); assert len(files) == END, (o.name, len(files))
    c['manifest'] = {q_.name: sha(q_) for q_ in files}
    states = {}; c['states'] = states
    for f in range(1, END + 1):
        b = (cache_dir / f'{m.point_cache.name}_{f:06}_00.bphys').read_bytes(); assert b[:8] == b'BPHYSICS'
        n = struct.unpack('<3i', b[8:20])[1]; states[f] = np.frombuffer(b[20:], dtype='<f4').reshape(n, -1)[:, :3].copy()
        assert np.isfinite(states[f]).all()
    if c['kind'] == 'cape':
        pinerr = max(float(np.linalg.norm(states[f][pins] - c['desired'][f], axis=1).max()) for f in range(WALK0, END + 1))
        frame_of = lambda f: chestD[f] @ chest0
    else:
        pinerr = max(float(np.linalg.norm(states[f][c['pins']] - c['targets_world'][f][c['pins']], axis=1).max()) for f in range(WALK0, END + 1))
        frame_of = lambda f: std.matrix_world.copy()
    local = {}
    for f in range(1, END + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        F = np.array(frame_of(f).inverted()); P = states[f][:c['N']]
        local[f] = P @ F[:3, :3].T + F[:3, 3]
        if c['kind'] == 'IB_Banner':
            L = np.array(pr.matrix_world.inverted()); loc = P @ L[:3, :3].T + L[:3, 3]
            normal = np.zeros_like(loc)
            for face in bpy.data.objects['IB_Banner'].data.polygons:
                a, bb, cc = loc[list(face.vertices)]; nn = np.cross(bb - a, cc - a)
                for j in face.vertices: normal[j] += nn
            normal /= np.maximum(np.linalg.norm(normal, axis=1)[:, None], 1e-12); tri = npz['source_triangles']; w = npz['weights']
            nn = (normal[tri] * w[:, :, None]).sum(axis=1); nn /= np.maximum(np.linalg.norm(nn, axis=1)[:, None], 1e-12)
            center = (loc[tri] * w[:, :, None]).sum(axis=1); off = float(npz['offset']); co = np.concatenate((center + nn * off, center - nn * off))
            k = pr.shape_key_add(name=f'R86 walk print {f}'); k.interpolation = 'KEY_LINEAR'; k.data.foreach_set('co', co.astype(np.float32).ravel())
            printkeys[('eval_time', 0)].extend((f, k.frame))
        for fo in c['followers']:
            a = fo['source_world']; b = states[f][fo['ids']]; u, sv, vt = np.linalg.svd((a - a.mean(0)).T @ (b - b.mean(0))); R = vt.T @ u.T
            if np.linalg.det(R) < 0: vt[-1] *= -1; R = vt.T @ u.T
            T = Matrix.Translation(Vector(b.mean(0))) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation(-Vector(a.mean(0)))
            obj = fo['display']; obj.matrix_world = T @ fo['matrix']; obj.rotation_mode = 'QUATERNION'; q = obj.rotation_quaternion.copy()
            if fo['previous'] is not None: q.make_compatible(fo['previous'])
            obj.rotation_quaternion = q; fo['previous'] = q.copy()
            for field in ('location', 'rotation_quaternion', 'scale'):
                for j, v in enumerate(getattr(obj, field)): fo['keys'].setdefault((field, j), []).extend((f, float(v)))
    for fo in c['followers']: ib.b1.ac.write_keys(fo['display'].name + '_Follow', fo['display'], fo['keys']).use_fake_user = True
    rms = lambda A, B: float(np.sqrt(np.mean(np.sum((A - B) ** 2, axis=1))))
    if CYC:
        loop = {str(f): {'rms_mm': round(rms(local[f], local[f - CYC]) * 1000, 2), 'max_mm': round(float(np.linalg.norm(local[f] - local[f - CYC], axis=1).max()) * 1000, 2)}
                for f in range(END - CYC, END + 1, 4)}
        cycles = [round(float(np.mean([rms(local[f], local[f - CYC]) for f in range(s + 1, s + CYC + 1)])) * 1000, 2) for s in range(WALK0 + CYC, END, CYC)]
    else:   # one-shot (death): settling speed over the last half second instead of a loop
        loop = {}; cycles = [round(rms(local[f], local[f - 1]) * 30 * 1000, 1) for f in range(END - 14, END + 1)]
    reports.append({'object': o.name, 'kind': c['kind'], 'vertices': len(o.data.vertices), 'pins': len(c['pins']), 'cache': m.point_cache.name,
                    'max_pin_error_mm_walk_frames': round(pinerr * 1000, 4), 'cycle_to_cycle_mean_rms_mm': cycles, 'last_cycle_vs_previous': loop})
    print('## R86 captured', o.name, 'pin', pinerr, 'cycles', cycles, flush=True)
ib.b1.ac.write_keys(PFX + 'Conforming_Print', pr.data.shape_keys, printkeys).use_fake_user = True
# Cape display: native cache positions frozen verbatim into absolute keys (as R85W); solver kept, cloth off.
cs = cloths[0]; solver = cs['obj']
disp = solver.copy(); disp.data = solver.data.copy(); disp.name = PFX + 'Cape_Display'; disp.data.name = disp.name
sc.collection.objects.link(disp); disp.animation_data_clear(); disp.shape_key_clear()
for a in list(disp.modifiers):
    if a.type == 'CLOTH': disp.modifiers.remove(a)
disp.shape_key_add(name='Basis'); disp.data.shape_keys.use_relative = False; dkeys = {('eval_time', 0): []}
for f in range(1, END + 1):
    k = disp.shape_key_add(name=f'R86 native walk cape {f}'); k.interpolation = 'KEY_LINEAR'
    k.data.foreach_set('co', cs['states'][f].astype(np.float32).ravel()); dkeys[('eval_time', 0)].extend((f, k.frame))
ib.b1.ac.write_keys(PFX + 'Verbatim_Native_Cape', disp.data.shape_keys, dkeys).use_fake_user = True
disp.hide_render = False; disp.hide_viewport = False; disp['r86_walk_display'] = True
solver.hide_render = True; solver.hide_viewport = True; solver['r86_walk_display'] = False
cs['mod'].show_viewport = False; cs['mod'].show_render = False
reports[0].update(object=disp.name, solver=solver.name, display_mode='verbatim native cache keys', cache_reused_from=str(REUSE) if REUSE else None)
for r_, c_ in zip(reports, cloths): r_['cache_manifest_sha256'] = c_['manifest']
# Review loop: the 24-frame window whose two ends match best (treadmill walk, body exactly periodic).
# The cape's free hem is not periodic cycle to cycle (legs strike it), so no window is exact; nothing is blended.
rmsw = lambda A, B: float(np.sqrt(np.mean(np.sum((A - B) ** 2, axis=1))))
if body.get('oneshot'):
    T0, CYC = body['frames']['review'][0], body['frames']['review'][1] - body['frames']['review'][0]; score = {}
else:
  cands = range(WALK0 + CYC, END - CYC + 1)
  score = {t: sum(rmsw(c['states'][t][:c['N']], c['states'][t + CYC][:c['N']]) for c in cloths) for t in cands}
  T0 = min(score, key=score.get)
seams = {c['obj'].name: {'rms_mm': round(rmsw(c['states'][T0][:c['N']], c['states'][T0 + CYC][:c['N']]) * 1000, 2),
                         'max_mm': round(float(np.linalg.norm(c['states'][T0][:c['N']] - c['states'][T0 + CYC][:c['N']], axis=1).max()) * 1000, 2),
                         'typical_frame_step_rms_mm': round(float(np.median([rmsw(c['states'][f][:c['N']], c['states'][f - 1][:c['N']]) for f in range(WALK0 + 1, END + 1)])) * 1000, 2)}
         for c in cloths}
print('## R86 loop window', T0, seams, flush=True)
for o, a, v, r, h in flags: a.show_viewport = v; a.show_render = r; o.hide_viewport = h
sc.frame_start, sc.frame_end = T0, T0 + CYC; sc.frame_set(T0); bpy.context.view_layer.update()
sc['review_stage'] = OUT.name + ' with accepted R85W cape and R84D banner recipes, native cloth'
bpy.ops.wm.save_as_mainfile(filepath=str(INPUT), compress=True)
shutil.copytree(cache_dir, OUT / ('blendcache_' + FINAL.stem))
bpy.ops.wm.save_as_mainfile(filepath=str(FINAL), compress=True)
rep = {'candidate_file': FINAL.name, 'candidate_sha256': sha(FINAL), 'body_receipt': 'body_receipt.json', 'body_sha256': body['body_sha256'],
       'source_scene': body['source_scene'], 'source_sha256': body['source_sha256'], 'action': body['action'],
       'frames': {'simulated': [1, END], 'lead_in': [1, WALK0], 'review_cycle': [T0, T0 + CYC], 'cycle_frames': CYC, 'loop_window_score_mm': {str(t): round(v * 1000, 1) for t, v in score.items()}},
       'loop_seam_at_review_window': seams,
       'start_pose_error': start_err, 'native_cloths': reports,
       'cape_air_damping': CAPE_AIR, 'cape_scabbard_collider': CAPE_SCABBARD, 'ground_collider': GROUND, 'cape_sleeve_colliders': SLEEVES, 'oneshot': bool(body.get('oneshot')), 'cape_settle_drag': [1.0, 12.0, 'phase 18 to 24'] if SETTLE else None,
       'cape_field': 'banner headwind 65 / Flow 1 (IB_R84_Only_Steady_Headwind)' if CAPE_HEADWIND else 'R85W cape-only wind 5 / Flow 0',
       'cape_recipe': 'R85W solver settings copied verbatim (Cotton .3, 15/15/15, bend .5, damping 5/5/5 bend .5, quality 12, collision quality 8, distance 5 mm, self 1.5 mm, collider 3/1 mm, friction .05); air 1 constant (R85W recovery drag not used); sewn targets follow spine_03 with T_f=(q*desired_f+T_prev)/(q+1).',
       'banner_recipe': 'R84D proxies copied verbatim (sewn crossbar edge, soft .20 goals, Wind 65 / Flow 1, dense standard collider); targets follow the standard.',
       'limits': ['Loop join is measured cloth-to-cloth one cycle apart, not forced; no loop blending.', 'Contacts are audited separately (sampled).', 'Author review pending; no sprites or game files.']}
(OUT / 'receipt.json').write_text(json.dumps(rep, indent=1)); (OUT / 'executed_cloth_recipe.py').write_text(EXECUTED, encoding='utf-8')
print('## R86 saved', rep['candidate_sha256'], flush=True)
