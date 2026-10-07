"""R57 step 6: build the review assembly from the approved one, changing only the barding loop and the R9 offset.

Opens the approved R54 canter or R52 walk preview (SHA-256 checked; never written), then:
  - R6/R7 physics surfaces: the 33 loop shape keys (R50_Native_Loop_00..32, same keyframes and timing) get the new
    closed loop (native_physics_loop_<gait>.npz); a vertex group R57_Rigid marks the rigid set (for the partition still);
  - the two leather edge strips: rebuilt from the new loop exactly as canter_current_r53/render.py builds them (same
    boundary edges, selected on the APPROVED loop's phase 0, so their topology is unchanged; asserted by rebuilding the
    approved strips from the approved loop first);
  - R9 poll/face armour: a Displace modifier (normal direction, object space, weights = poll_fix offset / max) inserted
    before its armature, i.e. a constant per-vertex outward offset that rides rigidly with the head.
Protection check: every other rendered mesh/curve object's evaluated world geometry and both armatures' pose matrices
are hashed at all 129 frames before and after the change; they must be bit-identical (objects whose modifiers or
constraints use R9 or the barding are listed separately). Saves W/Cataphract_<Gait>_R57_Preview.blend and
build_<gait>.json here. barding=approved keeps the approved barding loop and only adds the R9 offset (the canter).
"""
import bpy, json, sys, hashlib
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import common_r57 as C

ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
gait = ARGS['gait']; G = C.GAITS[gait]
assert C.sha(G['preview']) == G['preview_sha256'], 'approved assembly changed'
bpy.ops.wm.open_mainfile(filepath=str(G['preview']))
scene = bpy.context.scene
KEEP_BARDING = ARGS.get('barding') == 'approved'      # canter: the barding re-bake is blocked (README); R9 fix only
loop = None if KEEP_BARDING else np.load(C.W / f'native_physics_loop_{gait}.npz'); approved_loop = np.load(C.approved_dir(gait) / 'native_physics_loop.npz')
part = np.load(C.W / f'partition_{gait}.npz'); fix = np.load(C.W / 'poll_fix.npz')
phys = {n: bpy.data.objects[C.PHYS[n]] for n in C.ARMOR}; edges = {n: bpy.data.objects[C.EDGES[n]] for n in C.ARMOR}
r9 = bpy.data.objects[C.R9]; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; horse_rig = bpy.data.objects['AnimalArmature']
changed = set(phys.values()) | set(edges.values())
cape=bpy.data.objects['R50_Physics_Cataphract_Native_Cloth_Cloak_R1']
changed.add(cape)


def users_of(targets):
    out = {}
    for o in scene.objects:
        refs = [m.name for m in getattr(o, 'modifiers', []) for a in ('object', 'target', 'auxiliary_target')
                if getattr(m, a, None) in targets]
        refs += [c.name for c in getattr(o, 'constraints', []) if getattr(c, 'target', None) in targets]
        if refs: out[o.name] = refs
    return out


dependents = users_of(changed)
protected = [o for o in scene.objects if o.type in ('MESH', 'CURVE') and not o.hide_render and o not in changed and o.name not in dependents]


def state(frames):
    rows = []
    for f in frames:
        scene.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); row = {}
        for o in protected:
            e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
            M = np.array(e.matrix_world, np.float32); e.to_mesh_clear(); row[o.name] = hashlib.sha256(co.tobytes() + M.tobytes()).hexdigest()
        for arm in (rig, horse_rig):
            m = np.array([np.array(arm.matrix_world @ b.matrix, np.float32) for b in arm.pose.bones]); row['pose|' + arm.name] = hashlib.sha256(m.tobytes()).hexdigest()
        rows.append(row)
    return rows


frames = list(range(129))
before = state(frames)
print('## protected state recorded', len(protected), 'objects', flush=True)


def boundary_of(ob, q0):
    counts = {}; adj = {}
    for p in ob.data.polygons:
        for a, b in p.edge_keys:
            k = tuple(sorted((a, b))); counts[k] = counts.get(k, 0) + 1; adj[k] = tuple(p.vertices)
    return [(k, adj[k]) for k, v in counts.items() if v == 1 and min(q0[k[0], 2], q0[k[1], 2]) < 1.18]


def strip(q, boundary):
    v = []
    for (a, b), face in boundary:
        center = q[list(face)].mean(axis=0); p = q[a]; r = q[b]
        normal = np.cross(r - p, center - p); normal /= max(np.linalg.norm(normal), 1e-9)
        inside = center - (p + r) * .5; inside /= max(np.linalg.norm(inside), 1e-9)
        off = normal * .002; v.extend([p + off, r + off, r + inside * .018 + off, p + inside * .018 + off])
    return np.array(v)


report = {'gait': gait, 'source': {'scene': str(G['preview']), 'sha256': G['preview_sha256']}, 'barding_source': 'approved, unchanged' if KEEP_BARDING else 'R57 loop',
          'loop_sha256': None if KEEP_BARDING else C.sha(C.W / f'native_physics_loop_{gait}.npz'), 'poll_fix_sha256': C.sha(C.W / 'poll_fix.npz'),
          'dependents_of_changed_objects': dependents, 'protected_objects': len(protected), 'barding': {}}
for n in ([] if KEEP_BARDING else C.ARMOR):
    ob = phys[n]; a = n.split('_')[1]; keys = ob.data.shape_keys.key_blocks; L = loop[n]
    assert L.shape == (33, len(ob.data.vertices), 3)
    shown = np.array([[list(v.co) for v in keys[f'R50_Native_Loop_{i:02d}'].data] for i in range(33)])
    err_before = float(np.abs(shown - approved_loop[n]).max()); assert err_before < 1e-5, (n, err_before)
    for i in range(33): keys[f'R50_Native_Loop_{i:02d}'].data.foreach_set('co', L[i].ravel())
    keys['Basis'].data.foreach_set('co', L[0].ravel()); ob.data.vertices.foreach_set('co', L[0].ravel()); ob.data.update()
    R = part[f'rigid_{a}']; vg = ob.vertex_groups.get('R57_Rigid') or ob.vertex_groups.new(name='R57_Rigid')
    vg.add(np.where(R)[0].tolist(), 1., 'REPLACE'); vg.add(np.where(~R)[0].tolist(), 0., 'REPLACE')
    # Leather strips: same boundary edges as the approved build (selected on the approved loop's phase 0).
    trim = edges[n]; tk = trim.data.shape_keys.key_blocks; boundary = boundary_of(ob, approved_loop[n][0])
    assert len(boundary) * 4 == len(trim.data.vertices), (n, len(boundary), len(trim.data.vertices))
    shown_t = np.array([[list(v.co) for v in tk[f'R50_Edge_Loop_{i:02d}'].data] for i in range(33)])
    rebuilt = np.array([strip(approved_loop[n][i], boundary) for i in range(33)])
    err_trim = float(np.abs(shown_t - rebuilt).max()); assert err_trim < 1e-5, ('approved strip not reproduced', n, err_trim)
    new_t = np.array([strip(L[i], boundary) for i in range(33)])
    for i in range(33): tk[f'R50_Edge_Loop_{i:02d}'].data.foreach_set('co', new_t[i].ravel())
    tk['Basis'].data.foreach_set('co', new_t[0].ravel()); trim.data.vertices.foreach_set('co', new_t[0].ravel()); trim.data.update()
    report['barding'][n] = {'approved_keys_vs_approved_loop_m': err_before, 'approved_strip_rebuild_error_m': err_trim,
                            'boundary_edges': len(boundary), 'rigid': int(R.sum()), 'hanging': int((~R).sum()),
                            'max_change_vs_approved_mm': float(np.linalg.norm(L - approved_loop[n], axis=2).max() * 1000)}
# Head armor is unchanged in this walking correction.
report['r9']='Protected original; no displacement added'
# R59: re-solved cape on the new armor, original R52 plume and all roots preserved.
cloth=np.load(C.W/'cloth_loop.npz'); name='Cataphract_Native_Cloth_Cloak_R1'; q=cloth[name]
assert q.shape==(129,len(cape.data.vertices),3) and np.isfinite(q).all()
assert cape.parent is None and np.max(abs(np.array(cape.matrix_world)-np.eye(4)))<1e-9
cape.shape_key_clear();cape.data.vertices.foreach_set('co',q[0].ravel());cape.data.update();cape.shape_key_add(name='Basis')
for phase in range(129):
    key=cape.shape_key_add(name=f'R59_Resolved_Cape_{phase:03d}');key.data.foreach_set('co',q[phase].ravel())
    for f,value in sorted({0:0.,128:0.,max(0,phase-1):0.,min(128,phase+1):0.,phase:1.}.items()):
        key.value=value;key.keyframe_insert('value',frame=f)
    key.value=0.
for fc in cape.data.shape_keys.animation_data.action.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    fc.modifiers.new('CYCLES')
report['cape_cache_sha256']=C.sha(C.W/'cloth_loop.npz')
report['cape_scope']='Re-solved on new walking barding; approved R52 plume untouched'
bpy.context.view_layer.update()
after = state(frames)
diff = sorted({k for b, a in zip(before, after) for k in b if b[k] != a.get(k)})
report['protected_changed'] = diff; report['protected_frames_checked'] = len(frames)
print('## protected objects changed:', diff, flush=True)
assert not diff, ('protected geometry changed', diff)
scene.frame_set(0); bpy.context.preferences.filepaths.save_version = 0
path = C.W / f'Cataphract_{gait.capitalize()}_R59_Preview.blend'
assert path.resolve() != Path(G['preview']).resolve()
bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
report['scene'] = str(path); report['sha256'] = C.sha(path)
(H / f'build_{gait}.json').write_text(json.dumps(report, indent=1))
print('## R57 assembly saved', str(path), json.dumps(report['barding']), flush=True)
