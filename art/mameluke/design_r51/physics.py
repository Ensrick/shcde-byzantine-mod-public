"""R51 step 3: the Cataphract R53 heavy-barding Blender Cloth setup and bake, on the Mameluke gallop capture.

Copies the armour branch of shcde-byzantine-mod art/cataphract/review/canter_current_r53/native_physics.py,
its simulate_armor.py bake (10 settling cycles, last 33 samples) and fit_sewn_envelope.py, with the same mass,
stiffness, damping, pins, goal weights, wind, collision settings and input fits. Differences are only what the scene
needs (no cloak/plume/helmet, so no cloak-collision modifier on the armour and no helmet proxy; inputs come from
capture.py; runs in an empty factory scene instead of the captured Cataphract scene). See README.

Factory startup, no .blend:
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script <this> -Tag claude_mameluke_r51_physics -TimeoutSec 14400
Outputs: D:/CodexArt/shcde-mameluke-design/design_r51/{physics_input.npz,native_physics_raw.npz,Native_Physics_*_R51.blend};
physics_settings.json next to this file.
"""
import sys, json, math, os
from pathlib import Path
sys.dont_write_bytecode = True
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
meta = json.loads((H / 'capture_receipt.json').read_text())
meta.update(json.loads((W / 'capture_topology.json').read_text()))
cache = dict(np.load(W / 'capture.npz'))
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
SETUP_ONLY = ARGS.get('setup_only') == '1'
# colliders=nolegs (R51b, author 2026-10-06: "why can't it just ignore his leg?"): drop every Rider-collider vertex
# whose dominant rig bone is in the thigh_l/thigh_r subtrees (rider_labels.py), and every face touching one. Horse,
# saddle, armour inputs and all cloth settings are unchanged. Outputs carry the suffix '_nolegs'.
COLLIDERS = ARGS.get('colliders', 'faithful')
# partition=fitted (R51c): see the armour loop. Default 'r53' keeps the Cataphract's pinned/free partition.
# partition=fitted53 (R51d): the same fitted region (Full_upper_barding + neck) and its own skinned + shrinkwrapped
# surface as targets, all pinned, but given the R53 recipe's full pinned-region treatment (sewn-crown refinement on
# the hind, triangulation, initial fit, 55 mm moving sewn-target fit with the hind topmost-surface rule, sewn-face
# envelope fit). R51c skipped those fits and R50's own surface then entered the horse body at the cantle and tail root.
# partition=geom (R51d, author 2026-10-06 "make the armor resting on the surfaces of the top of the horse rigid ...
# then let the hanging parts hang naturally"): rigid set and per-phase rigid positions from rigid_partition.py
# (geometric rule + rig fastened to the galloping body); everything else is cloth as in R51c.
PARTITION = ARGS.get('partition', 'r53'); assert PARTITION in ('r53', 'fitted', 'fitted53', 'geom'), PARTITION
SUFFIX = ARGS.get('suffix', ('' if COLLIDERS == 'faithful' else '_' + COLLIDERS) if PARTITION == 'r53' else '_r51c' if PARTITION == 'fitted' else '_r51d')
FW = np.load(W / 'capture_fitted.npz') if PARTITION in ('fitted', 'fitted53') else None
# rigid=<name>: partition file rigid_partition_<name>.npz (R51d default; R51f: rigid=r51f suffix=_r51f0)
RP = np.load(W / f"rigid_partition_{ARGS.get('rigid', 'r51d')}.npz") if PARTITION == 'geom' else None
# carry=<m>,carry_pieces=R7 (R51f): hanging vertices take a constant offset = Gaussian-weighted mean of the nearby rigid
# snap displacements (weight exp(-(d/carry)^2), divided by max(sum of weights, 1), so it falls off to zero), so the
# curtain comes along with its snapped attachment. Without it the R51f hind curtain exploded (seam 827 m).
CARRY = float(ARGS.get('carry', '0')); CARRY_PIECES = ARGS.get('carry_pieces', 'R7').split('+')
# start=harmonic (R51f, lead decision): the rigid snap displacement (rig - original rest at phase 0) is extended into the
# hanging curtain by a harmonic solve on the mesh graph (uniform Laplacian; rigid vertices are Dirichlet, the hem is
# free). The displaced mesh is the cloth's start AND rest shape, and each hanging vertex's goals shift by the same
# constant, so the curtain starts consistent with its snapped attachment. Cloth settings are unchanged.
START = ARGS.get('start', 'capture')


def harmonic_extension(n_vertices, faces, fixed_idx, fixed_disp):
    A = np.zeros((n_vertices, n_vertices))
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]): A[a, b] = A[b, a] = 1.
    free = np.setdiff1d(np.arange(n_vertices), fixed_idx)
    L = np.diag(A.sum(1)) - A
    Lff = L[np.ix_(free, free)] + 1e-9 * np.eye(len(free)); rhs = A[np.ix_(free, fixed_idx)] @ fixed_disp
    D = np.zeros((n_vertices, 3)); D[fixed_idx] = fixed_disp; D[free] = np.linalg.solve(Lff, rhs)
    return D
# cycles=N: settle N cycles (R53: 10). keep_cycles=1 also stores every 33-sample window from cycle 10 on.
CYCLES_RUN = int(ARGS.get('cycles', '10')); KEEP_CYCLES = ARGS.get('keep_cycles', '0') == '1'
rider_filter = None
if COLLIDERS == 'nolegs':
    lab = np.load(W / 'rider_collider_labels.npz'); keep = ~lab['leg']
    assert keep.shape[0] == cache['collider_Rider'].shape[1]
    new_index = -np.ones(len(keep), dtype=int); new_index[keep] = np.arange(int(keep.sum()))
    faces = [tuple(int(new_index[i]) for i in f) for f in meta['collider_faces']['Rider'] if all(keep[i] for i in f)]
    rider_filter = {'removed_vertices': int((~keep).sum()), 'kept_vertices': int(keep.sum()),
                    'removed_faces': len(meta['collider_faces']['Rider']) - len(faces), 'kept_faces': len(faces),
                    'rule': 'dominant deform bone in thigh_l/thigh_r subtrees (rider_labels.json)'}
    cache['collider_Rider'] = cache['collider_Rider'][:, keep]; meta['collider_faces']['Rider'] = faces
else:
    assert COLLIDERS == 'faithful', COLLIDERS

# Empty factory scene: drop the startup cube/camera/light (memory only).
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(meta['templates_blend'], link=False) as (src, dst):
    dst.objects = [meta['templates'][n] for n in meta['armor']]
template_by = dict(zip(meta['armor'], dst.objects))
scene = bpy.context.scene; scene.render.fps = 40; scene.use_gravity = True; scene.gravity = (0, 0, -9.81)
scene.render.threads = 2
PERIOD = 32; SETTLE = 10; END = 1 + (SETTLE + 1) * PERIOD     # simulate_armor.py: SETTLE=10, END=353
CYC = int(dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])).get('cycles', '10'))
END = 1 + (max(CYC, SETTLE) + 1) * PERIOD
TEST_FRAMES = int(dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])).get('test_frames', '0'))
if TEST_FRAMES: END = TEST_FRAMES                                  # timing test only: nothing is saved after the bake
scene.frame_start = 1; scene.frame_end = END


def collection(name):
    co = bpy.data.collections.new(name); scene.collection.children.link(co); return co
HORSE = collection('R50_Horse_Collision')


def mesh(name, q, faces):
    me = bpy.data.meshes.new(name + '_Mesh'); me.from_pydata(q, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free()
    return ob


def shape_cycle(ob, samples):
    ob.shape_key_add(name='Basis')
    for i, q in enumerate(samples):
        key = ob.shape_key_add(name=f'Native_Walk_{i:02d}'); key.data.foreach_set('co', q.ravel())
        knots = {1: 0., 33: 0.}
        if i == 0: knots.update({1: 1., 2: 0., 32: 0., 33: 1.})
        else: knots.update({i: 0., i + 1: 1., i + 2: 0.})
        for frame, value in sorted(knots.items()): key.value = value; key.keyframe_insert('value', frame=frame)
        key.value = 0
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        fc.modifiers.new('CYCLES')


def add_collision(ob, col):
    col.objects.link(ob); mod = ob.modifiers.new('R50_Enabled_Native_Collision', 'COLLISION')
    mod.show_viewport = mod.show_render = True
    ob.collision.thickness_outer = .009; ob.collision.thickness_inner = .002
    ob.collision.damping = .8; ob.collision.cloth_friction = 6
    ob.collision.use_culling = False; ob.collision.use_normal = False


proxy = {}
for name, faces in meta['collider_faces'].items():
    q = cache['collider_' + name]
    ob = mesh('R50_Collider_' + name, q[0].tolist(), faces); ob.hide_render = True; ob.display_type = 'WIRE'
    shape_cycle(ob, q); proxy[name] = ob
    add_collision(ob, HORSE)                       # Horse, Rider, Saddle: the R53 armour collision collection


def tree(q, faces): return BVHTree.FromPolygons(q.tolist(), faces, all_triangles=False)
horse_tree = tree(cache['collider_Horse'][0], meta['collider_faces']['Horse'])


def initial_fit(q, kind, pinned):
    """Only fit the INITIAL layout; native solver owns all final samples."""
    out = q.copy(); count = 0; largest = 0.
    for i, x in enumerate(q):
        near = horse_tree.find_nearest(Vector(x))
        if near[0] is None: continue
        p, n, _, dist = near; v = Vector(x) - p
        if v.dot(n) < .026:
            candidate = np.array(p + n * .030)
            change = np.linalg.norm(candidate - x)
            if change < .24: out[i] = candidate; count += 1; largest = max(largest, change)
    return out, {'adjusted_initial_vertices': count, 'initial_adjustment_max_m': largest, 'post_bake_pushout': False}


def fit_sewn_envelope(targets, ob, pins, horse_samples, horse_faces):
    """canter_current_r53/fit_sewn_envelope.py fit(), unchanged."""
    faces = [tuple(p.vertices) for p in ob.data.polygons if all(i in pins for i in p.vertices)]
    assert faces
    baseline = targets.copy(); report = []
    for phase in range(32):
        ht = BVHTree.FromPolygons(horse_samples[phase].tolist(), horse_faces)
        shifted = set(); iterations = 0
        while True:
            at = BVHTree.FromPolygons(targets[phase].tolist(), faces)
            pairs = at.overlap(ht)
            if not pairs: break
            iterations += 1; assert iterations <= 60, ('Sewn envelope fit did not converge', phase, len(pairs))
            ids = {i for face, _ in pairs for i in faces[face]}
            for i in ids:
                if abs(baseline[phase, i, 0]) > .06: targets[phase, i, 0] += np.sign(baseline[phase, i, 0]) * .002
                else: targets[phase, i, 2] += .002
            shifted.update(ids)
        for i in shifted:
            if abs(baseline[phase, i, 0]) > .06: targets[phase, i, 0] += np.sign(baseline[phase, i, 0]) * .020
            else: targets[phase, i, 2] += .012
        assert not BVHTree.FromPolygons(targets[phase].tolist(), faces).overlap(ht)
        change = float(np.linalg.norm(targets[phase] - baseline[phase], axis=1).max()); assert change < .12
        report.append({'phase': phase, 'fit_iterations': iterations, 'shifted_sewn_vertices': len(shifted), 'max_input_shift_m': change, 'remaining_sewn_surface_pairs': 0})
    return report


bpy.ops.object.effector_add(type='WIND', location=(0, -2, 1.2))
wind = bpy.context.object; wind.name = 'R50_Steady_Headwind_No_Noise'
wind.field.strength = .15; wind.field.noise = 0.0
wind.rotation_euler = Vector((0, 1, 0)).to_track_quat('Z', 'Y').to_euler()
wind['direction'] = 'horse front (-Y) toward hindquarters (+Y)'; wind['no_turbulence'] = True

garments = {}; reports = {}; native_inputs = {}
for source_name in meta['armor']:
    template = template_by[source_name]
    ob = template.copy(); ob.data = template.data.copy(); ob.name = 'R50_Physics_' + source_name; scene.collection.objects.link(ob)
    ob.hide_render = False; ob.hide_viewport = False; ob.parent = None; ob.matrix_world = Matrix.Identity(4)
    for x in list(ob.modifiers): ob.modifiers.remove(x)
    q = cache['cloth_' + source_name]
    pin_name = 'R50_Upper_Sewn_Attachment'
    if PARTITION in ('fitted', 'geom'):
        # R51c (author 2026-10-06): parts fastened tightly to the horse get no physics. Every vertex of the
        # shrink-fitted upper barding (Full_upper_barding > .5) and every neck-weighted vertex is pinned (weight 1,
        # which Blender Cloth moves exactly with its target) to its own R50 stack surface per phase (original skin +
        # shrinkwrap onto the galloping collider; capture_fitted.py). Only the free curtain is simulated, with the
        # R53 settings and trunk-carried goals. The R53 moving sewn-target fit, envelope fit and hind crown
        # refinement served pinned targets moved 55 mm off the horse; they are not applied to the fitted surface.
        a = source_name.split('_')[1]
        if PARTITION == 'geom':
            fitted_mask = RP[f'rigid_{a}']; Fq = RP[f'positions_{a}']; neck = RP[f'rigid_{a}'] & ~RP[f'by_rule_{a}']
            assert np.isfinite(Fq[:, fitted_mask]).all()
        else:
            neck = sum(FW[f'w_{a}_{b}'] for b in ('Neck1', 'Neck2', 'Neck3', 'Head') if f'w_{a}_{b}' in FW.files) > .5
            fitted_mask = (FW[f'w_{a}_Full_upper_barding'] > .5) | neck
            Fq = FW['fitted_' + source_name]
        assert Fq.shape == q.shape, (Fq.shape, q.shape)
        q_orig = q; q = q.copy(); q[:, fitted_mask] = Fq[:, fitted_mask]
        carry_note = None
        if START == 'harmonic' and a in CARRY_PIECES:
            rig_i = np.where(fitted_mask)[0]; free_i = np.where(~fitted_mask)[0]
            Dh = harmonic_extension(len(q_orig[0]), [list(pl.vertices) for pl in ob.data.polygons], rig_i, Fq[0, rig_i] - q_orig[0, rig_i])
            q[:, free_i] = q[:, free_i] + Dh[free_i][None]
            nd = np.linalg.norm(Dh[free_i], axis=1)
            carry_note = {'start': 'harmonic extension of the rigid snap', 'free_displacement_mm': {'max': float(nd.max() * 1000), 'mean': float(nd.mean() * 1000)},
                          'rigid_snap_max_mm': float(np.linalg.norm(Dh[rig_i], axis=1).max() * 1000)}
        if CARRY > 0 and a in CARRY_PIECES:
            rig_i = np.where(fitted_mask)[0]; free_i = np.where(~fitted_mask)[0]
            D = Fq[0, rig_i] - q_orig[0, rig_i]
            dist = np.linalg.norm(q_orig[0, free_i][:, None, :] - q_orig[0, rig_i][None, :, :], axis=2)
            wgt = np.exp(-(dist / CARRY) ** 2); disp = (wgt @ D) / np.maximum(wgt.sum(1), 1.)[:, None]
            q[:, free_i] = q[:, free_i] + disp[None]
            carry_note = {'carry_radius_m': CARRY, 'carried_free_vertices_over_1mm': int((np.linalg.norm(disp, axis=1) > .001).sum()),
                          'carry_max_mm': float(np.linalg.norm(disp, axis=1).max() * 1000), 'rigid_snap_max_mm': float(np.linalg.norm(D, axis=1).max() * 1000)}
        pinned = set(np.where(fitted_mask)[0].tolist())
        group = ob.vertex_groups[pin_name]; group.remove(list(range(len(q[0])))); group.add(sorted(pinned), 1., 'REPLACE')
        for v in ob.data.vertices:
            if v.index not in pinned: group.add([v.index], .35, 'REPLACE')
        eligible = sorted(pinned); cutoff = None
        topology_note = {'partition': 'R51d geometric rigid/hanging' if PARTITION == 'geom' else 'R51c fitted/free', 'fitted_vertices': int(fitted_mask.sum()), 'neck_vertices': int(neck.sum()),
                         'free_vertices': int((~fitted_mask).sum()), 'hind_crown_refinement': 'not applied', 'carry': carry_note}
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        fixed = [face for face in bm.faces if all(v.index in pinned for v in face.verts)]
        bmesh.ops.triangulate(bm, faces=fixed, quad_method='FIXED', ngon_method='EAR_CLIP')
        bm.to_mesh(ob.data); bm.free(); ob.data.update()
        topology_note['fully_sewn_panels_triangulated_before_fit'] = True
        initial = q[0].copy()
        adjusted, fit = initial_fit(initial, 'armor', pinned)
        free_idx = np.where(~fitted_mask)[0]; initial[free_idx] = adjusted[free_idx]
        fit.update({'initial_fit_applied_to': 'free vertices only',
                    'adjusted_free_vertices': int(np.any(adjusted[free_idx] != q[0][free_idx], axis=1).sum()),
                    'moving_sewn_target_fits': 0, 'sewn_face_envelope': 'not applied: fitted vertices keep their own shrinkwrapped surface'})
        ob.data.vertices.foreach_set('co', initial.ravel()); ob.data.update()
        targets = q + (initial - q[0])[None, :, :]
    else:
        source_group = ob.vertex_groups.get('R15_Upper_Armor_Attachment' if 'Front' in source_name else 'Full_upper_barding')
        assert source_group is not None
        eligible = [v.index for v in ob.data.vertices if any(g.group == source_group.index and g.weight > .5 for g in v.groups)]
        assert len(eligible) > 15, ('Empty upper attachment', source_name)
        cutoff = float(np.quantile(q[0, eligible, 2], .50))
        if PARTITION == 'fitted53':
            a = source_name.split('_')[1]
            neck = sum(FW[f'w_{a}_{b}'] for b in ('Neck1', 'Neck2', 'Neck3', 'Head') if f'w_{a}_{b}' in FW.files) > .5
            fitted_mask = (FW[f'w_{a}_Full_upper_barding'] > .5) | neck
            q = q.copy(); q[:, fitted_mask] = FW['fitted_' + source_name][:, fitted_mask]
            eligible = np.where(fitted_mask)[0].tolist(); cutoff = -1e9          # every fitted vertex: weight 1
            ob.data.vertices.foreach_set('co', q[0].ravel()); ob.data.update()     # mesh starts on the fitted surface
        upper = ob.vertex_groups[pin_name]; upper.remove(list(range(len(q[0]))))
        for i in eligible:
            w = 1. if q[0, i, 2] >= cutoff else .08 if q[0, i, 2] > cutoff - .025 else 0.
            if w: upper.add([i], w, 'REPLACE')
        group = ob.vertex_groups[pin_name]; pinned = {v.index for v in ob.data.vertices if any(g.group == group.index and g.weight >= .99 for g in v.groups)}
        assert len(pinned) > 5, (source_name, len(pinned))
        for v in ob.data.vertices:
            if v.index not in pinned: group.add([v.index], .35, 'REPLACE')
        topology_note = {'partition': 'R51d fitted region pinned, R53 pinned-region treatment'} if PARTITION == 'fitted53' else {}
        if 'Hind_Quarter_Armor' in source_name:
            bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
            layers = [bm.verts.layers.float_vector.new(f'R50_Captured_Phase_{i:02d}') for i in range(32)]
            for v in bm.verts:
                for i, layer in enumerate(layers): v[layer] = Vector(q[i, v.index])
            sew_edges = [e for e in bm.edges if all(v.index in pinned for v in e.verts)]
            old_count = len(bm.verts); assert len(sew_edges) > 100
            bmesh.ops.subdivide_edges(bm, edges=sew_edges, cuts=2, use_grid_fill=True)
            bm.verts.ensure_lookup_table(); bm.verts.index_update()
            q = np.array([[list(v[layer]) for v in bm.verts] for layer in layers])
            assert np.isfinite(q).all() and q[:, :, 2].min() > .1, 'Target layers failed to interpolate'
            for layer in layers: bm.verts.layers.float_vector.remove(layer)
            bm.to_mesh(ob.data); bm.free(); ob.data.update()
            actual = np.array([list(v.co) for v in ob.data.vertices]); assert np.max(np.abs(actual - q[0])) < 1e-5
            pinned = {v.index for v in ob.data.vertices if any(g.group == group.index and g.weight >= .99 for g in v.groups)}
            topology_note = {'original_vertices': old_count, 'simulation_vertices': len(q[0]), 'refinement': 'Two cuts on sewn-crown edges only; UVs and native per-phase targets interpolate, lower curtains unchanged.'}
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        fixed = [face for face in bm.faces if all(v.index in pinned for v in face.verts)]
        bmesh.ops.triangulate(bm, faces=fixed, quad_method='FIXED', ngon_method='EAR_CLIP')
        bm.to_mesh(ob.data); bm.free(); ob.data.update()
        topology_note['fully_sewn_panels_triangulated_before_fit'] = True
        initial = q[0].copy(); fit = {}
        initial, fit = initial_fit(initial, 'armor', pinned)
        ob.data.vertices.foreach_set('co', initial.ravel()); ob.data.update()
        targets = q + (initial - q[0])[None, :, :]
        anchor_max = 0.; anchor_count = 0
        for phase in range(32):
            ht = tree(cache['collider_Horse'][phase], meta['collider_faces']['Horse'])
            for i in pinned:
                pos = Vector(targets[phase, i]); near = ht.find_nearest(pos)
                if near[0] is None: continue
                p, n, _, dist = near
                if (pos - p).dot(n) < .05:
                    fitpos = np.array(p + n * .055); shift = float(np.linalg.norm(fitpos - targets[phase, i]))
                    assert shift < .12, ('Invalid sewing fit', source_name, phase, i, shift)
                    targets[phase, i] = fitpos; anchor_count += 1; anchor_max = max(anchor_max, shift)
                if 'Hind' in source_name:
                    pos = targets[phase, i]
                    hit = ht.ray_cast(Vector((float(pos[0]), float(pos[1]), 3.0)), Vector((0, 0, -1)))
                    if hit[0] is not None and hit[0].z + .055 > pos[2]:
                        shift = float(hit[0].z + .055 - pos[2]); assert shift < .15, ('Crown envelope fit too large', phase, i, shift)
                        targets[phase, i, 2] = hit[0].z + .055; anchor_count += 1; anchor_max = max(anchor_max, shift)
        initial = targets[0].copy(); ob.data.vertices.foreach_set('co', initial.ravel()); ob.data.update()
        fit.update({'moving_sewn_target_fits': anchor_count, 'moving_sewn_target_max_shift_m': anchor_max, 'target_clearance_m': .055})
        fit['sewn_face_envelope'] = fit_sewn_envelope(targets, ob, pinned, cache['collider_Horse'], meta['collider_faces']['Horse'])
    shape_cycle(ob, targets)
    native_inputs[source_name] = targets
    mod = ob.modifiers.new('R50_Native_Heavy_Cloth', 'CLOTH')
    s = mod.settings; mass = 7.5
    s.quality = 16; s.mass = mass / len(initial); s.air_damping = 3
    s.tension_stiffness = 2500; s.compression_stiffness = 2500; s.shear_stiffness = 1500; s.bending_stiffness = 80
    s.tension_damping = 30; s.compression_damping = 30; s.shear_damping = 30; s.bending_damping = 30
    s.goal_default = 0; s.goal_min = 0; s.goal_max = 1; s.goal_friction = 8
    s.vertex_group_mass = pin_name; s.pin_stiffness = 25
    s.effector_weights.wind = .03; s.effector_weights.turbulence = 0; s.effector_weights.gravity = 1
    co = mod.collision_settings; co.use_collision = True; co.collision_quality = 8
    co.distance_min = .018; co.use_self_collision = True; co.self_distance_min = .002
    co.self_friction = 8; co.impulse_clamp = 0; co.self_impulse_clamp = 0
    co.collection = HORSE
    exclusion = ob.vertex_groups.new(name='R50_Sewn_Contact_Exclusion'); exclusion.add(sorted(pinned), 1., 'REPLACE')
    co.vertex_group_object_collisions = exclusion.name; co.vertex_group_self_collisions = exclusion.name
    mod.point_cache.frame_start = 1; mod.point_cache.frame_end = END
    garments[source_name] = (ob, mod)
    for p in ob.data.polygons: p.use_smooth = True
    reports[source_name] = {'vertices': len(initial), 'pinned_vertices': len(pinned), 'eligible_upper_vertices': len(eligible),
                            'pin_cutoff_z_m': cutoff, 'topology': topology_note, 'distributed_goal_weight': .35,
                            'total_mass_kg': mass, 'mass_per_vertex': s.mass, 'bending_stiffness': s.bending_stiffness,
                            'bending_damping': s.bending_damping, 'structural_stiffness': s.tension_stiffness,
                            'wind_weight': s.effector_weights.wind, 'collision_collection': co.collection.name,
                            'collision_quality': co.collision_quality, 'collision_gap': co.distance_min,
                            'self_collision': co.use_self_collision, 'initial_fit': fit}
    print('## armour set up', source_name, len(initial), 'vertices', len(pinned), 'pinned', flush=True)

report = {'solver': 'Blender 4.4 native CLOTH, sequential scene evaluation', 'fps': 40, 'period_frames': PERIOD,
          'settle_cycles': SETTLE, 'simulation_end': END, 'kept_samples': 'frames 321..353 (33 samples)',
          'wind': {'strength': .15, 'world_direction': [0, 1, 0], 'noise': 0, 'turbulence': 0},
          'garments': reports, 'collider_sources': meta['collider_sources'], 'collider_set': COLLIDERS, 'partition': PARTITION,
          'rider_filter': rider_filter, 'post_bake_fitting': False,
          'recipe': 'shcde-byzantine-mod art/cataphract/review/canter_current_r53 native_physics.py (armour branch) + simulate_armor.py + fit_sewn_envelope.py',
          'status': 'baking; not reviewed'}
(H / f'physics_settings{SUFFIX}.json').write_text(json.dumps(report, indent=1))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / f'Native_Physics_Setup_R51{SUFFIX}.blend'), compress=True)
np.savez_compressed(W / f'physics_input{SUFFIX}.npz', **native_inputs)
if SETUP_ONLY:
    print('## setup only', flush=True); sys.exit(0)

import time
T0 = time.time()
raw = {n: [] for n in garments}; every = {n: [] for n in garments}
start = 1 + SETTLE * PERIOD
for frame in range(1, END + 1):
    scene.frame_set(frame); bpy.context.view_layer.update()
    for n, (ob, mod) in garments.items():
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear()
        assert q.shape == native_inputs[n][0].shape and np.isfinite(q).all(), ('Invalid native cloth', n, frame, q.shape)
        if start <= frame <= start + PERIOD: raw[n].append(q)
        if KEEP_CYCLES and frame >= start: every[n].append(q)
        if TEST_FRAMES: every[n].append(q)                       # test mode: keep every frame for diagnosis
    if (frame - 1) % 32 == 0 or TEST_FRAMES: print('## gallop armour', frame, 'of', END, round(time.time() - T0, 1), 's', flush=True)
if TEST_FRAMES:
    np.savez_compressed(W / f'debug_test_frames{SUFFIX}.npz', **{n: np.array(v) for n, v in every.items()}, **{'goals_' + n: native_inputs[n] for n in garments})
    for n, (ob, mod) in garments.items():
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        qq = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear()
        dev = np.linalg.norm(qq - native_inputs[n][(END - 1) % 32], axis=1)
        print('## test end deviation from goals', n.split('_')[1], 'max mm', round(float(dev.max() * 1000), 1), 'p99', round(float(np.percentile(dev, 99) * 1000), 1), flush=True)
    print('## test timing', round((time.time() - T0) / END, 2), 's per frame', flush=True); sys.exit(0)
data = {n: np.array(v) for n, v in raw.items()}
if KEEP_CYCLES: np.savez_compressed(W / f'native_physics_cycles{SUFFIX}.npz', **{n: np.array(v) for n, v in every.items()})
np.savez_compressed(W / f'native_physics_raw{SUFFIX}.npz', **data)
for n, values in data.items():
    ob, mod = garments[n]
    for x in ob.modifiers:
        if x.type in ['CLOTH', 'COLLISION']: x.show_viewport = x.show_render = False
    ob.shape_key_clear(); ob.data.vertices.foreach_set('co', values[0].ravel()); ob.data.update()
    reports[n]['raw_loop_join_mm'] = float(np.linalg.norm(values[-1] - values[0], axis=1).max() * 1000)
    reports[n]['maximum_frame_step_mm'] = float(np.linalg.norm(np.diff(values, axis=0), axis=2).max() * 1000)
    reports[n]['raw_bbox_m'] = [values.min(axis=(0, 1)).tolist(), values.max(axis=(0, 1)).tolist()]
    reports[n]['output_object'] = ob.name
    # Deviation from the goal targets (how far the cloth moved away from the trunk-carried capture).
    reports[n]['max_departure_from_targets_mm'] = float(np.linalg.norm(values[:32] - native_inputs[n], axis=2).max() * 1000)
for o in proxy.values():
    for x in o.modifiers:
        if x.type == 'COLLISION': x.show_viewport = x.show_render = False
scene.frame_set(1)
report['status'] = 'native output complete; loop closure, collision and visual review pending'
(H / f'physics_settings{SUFFIX}.json').write_text(json.dumps(report, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(W / f'Native_Physics_Baked_R51{SUFFIX}.blend'), compress=True)
print('## gallop armour seams', json.dumps({n: reports[n]['raw_loop_join_mm'] for n in reports}), flush=True)
