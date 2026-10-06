"""Copy a finished motion from another unit onto the rebuilt Lord (Claude, 2026-10-05).

The working units and the rebuilt Lord share Shared_Humanoid_CC0_Rig's 65 standard bones
with identical rest matrices, so a motion means the same pose on every body. Some source
rigs add control bones that drive the standard bones through constraints (Varangian VG_ANAT_*,
Vanguard VANGUARD_R55_*), so the pose is read from the EVALUATED standard-bone matrices,
relative to each bone's standard parent (as sentinel/review/axe_sweep_r53/extract.py did),
never from raw channels.

Modes (last argv items):
  bones   <std.json>                         on the rebuilt Lord: write the 65 bones, parents, rest
  extract <std.json> <rig action> <weapon object|-> <weapon action|-> <out.json>
                                              on the source scene: per-frame local poses + weapon
                                              matrix in right-hand space + weapon haft line
  apply   <motion.json> <action name> <out.blend>
                                              on the rebuilt Lord: key the motion, place the mace
                                              on the source weapon's haft line (butt to butt),
                                              keyed in right-hand space, save
"""
import bpy, json, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from mathutils import Matrix, Vector
import anim_cookbook as ac

A = sys.argv[sys.argv.index('--') + 1:]
MODE = A[0]
RIG = 'Shared_Humanoid_CC0_Rig'


def M(rows):
    return Matrix([list(r) for r in rows])


def rows(m):
    return [list(map(float, r)) for r in m]


def haft_line(ob):
    """Weapon long axis in object space: PCA axis, oriented butt -> head (head = end with more spread)."""
    co = np.array([v.co[:] for v in ob.data.vertices])
    c = co.mean(0); w, v = np.linalg.eigh(np.cov((co - c).T)); ax = v[:, 2]
    t = (co - c) @ ax; lo, hi = t.min(), t.max()
    def spread(sel):
        p = co[sel] - c; return np.linalg.norm(p - np.outer(p @ ax, ax), axis=1).mean()
    if spread(t > lo + .85 * (hi - lo)) < spread(t < lo + .15 * (hi - lo)):
        ax, t, lo, hi = -ax, -t, -hi, -lo
    return dict(butt=(c + ax * lo).tolist(), head=(c + ax * hi).tolist(), axis=ax.tolist(), length=float(hi - lo))


if MODE == 'bones':
    rig = bpy.data.objects[RIG]
    data = {b.name: dict(parent=b.parent.name if b.parent else None, rest=rows(b.matrix_local)) for b in rig.data.bones}
    Path(A[1]).write_text(json.dumps(data, indent=1)); print('## bones', len(data), flush=True)

if MODE == 'extract':
    std = json.loads(Path(A[1]).read_text()); rig = bpy.data.objects[RIG]
    rest_err = max(max(abs(x - y) for r1, r2 in zip(rig.data.bones[n].matrix_local, M(d['rest'])) for x, y in zip(r1, r2)) for n, d in std.items())
    assert rest_err < 1e-4, ('source rest bones differ from the Lord base', rest_err)
    act = bpy.data.actions[A[2]]; rig.animation_data.action = act
    weapon = None if A[3] == '-' else bpy.data.objects[A[3]]
    if weapon is not None and A[4] != '-':
        weapon.animation_data.action = bpy.data.actions[A[4]]
    lo, hi = (int(round(x)) for x in act.frame_range); sc = bpy.context.scene; frames = []
    for f in range(lo, hi + 1):
        sc.frame_set(f); bpy.context.view_layer.update(); pose = {}
        for n, d in std.items():
            B = rig.pose.bones[n].matrix; Br = M(d['rest'])
            if d['parent']:
                P = rig.pose.bones[d['parent']].matrix; Pr = M(std[d['parent']]['rest'])
                basis = (Pr.inverted() @ Br).inverted() @ P.inverted() @ B
            else:
                basis = Br.inverted() @ B
            pose[n] = rows(basis)
        row = dict(frame=f, pose=pose)
        if weapon is not None:
            hand = rig.matrix_world @ rig.pose.bones['hand_r'].matrix
            row['weapon_in_hand'] = rows(hand.inverted() @ weapon.matrix_world)
        frames.append(row)
    out = dict(source=bpy.data.filepath, action=act.name, fps=sc.render.fps, rest_error=rest_err, frames=frames,
               weapon=None if weapon is None else dict(name=weapon.name, haft=haft_line(weapon)))
    Path(A[5]).write_text(json.dumps(out)); print('## extracted', len(frames), 'frames, rest error', rest_err, flush=True)

if MODE == 'apply':
    data = json.loads(Path(A[1]).read_text()); name = A[2]; out = Path(A[3])
    rig = bpy.data.objects[RIG]; rig.data.pose_position = 'POSE'
    if not rig.animation_data:
        rig.animation_data_create()
    act = bpy.data.actions.new(name); rig.animation_data.action = act
    for row in data['frames']:
        f = row['frame']
        for n, m in row['pose'].items():
            pb = rig.pose.bones[n]; pb.matrix_basis = M(m)
            pb.keyframe_insert('location', frame=f); pb.keyframe_insert('scale', frame=f)
            pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
    for fc in ac.channelbag(act).fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = data['frames'][0]['frame'], data['frames'][-1]['frame']; sc.render.fps = data['fps']
    report = dict(source=data['source'], source_action=data['action'], action=name, frames=len(data['frames']), rest_error=data['rest_error'])
    mace = bpy.data.objects.get('Lord_Drawn_Spathion')
    if mace is not None and data.get('weapon'):
        # Mace on the source weapon's haft line, butt to butt, at its approved absolute size
        # (the Lord is uniformly scaled; undo that for the mace so it keeps the R20 size).
        src = data['weapon']['haft']; dst = haft_line(mace)
        scale = 1 / bpy.data.objects['Shared_Humanoid_Height'].scale[0]
        a_src, a_dst = Vector(src['axis']), Vector(dst['axis'])
        R = a_dst.rotation_difference(a_src).to_matrix().to_4x4()
        S = Matrix.Diagonal((scale, scale, scale, 1))
        T = Matrix.Translation(Vector(src['butt'])) @ R @ S @ Matrix.Translation(-Vector(dst['butt']))  # mace local -> source weapon local
        if mace.animation_data:
            mace.animation_data.action = None
        mace.parent = None; mace.matrix_parent_inverse = Matrix.Identity(4)
        mace.rotation_mode = 'QUATERNION'; gear = bpy.data.actions.new(name + '_Mace')
        mace.animation_data_create(); mace.animation_data.action = gear
        for row in data['frames']:
            sc.frame_set(row['frame']); bpy.context.view_layer.update()
            hand = rig.matrix_world @ rig.pose.bones['hand_r'].matrix
            mace.matrix_world = hand @ M(row['weapon_in_hand']) @ T
            for p in ('location', 'rotation_quaternion', 'scale'):
                mace.keyframe_insert(p, frame=row['frame'])
        # Slide the mace along its own haft so the hands hold the shaft, not the head (author
        # 2026-10-05: "bring the head of the mace up a bit for the rest position, keeping his hand
        # from clipping into the head"). One constant slide for the whole action: the upper palm
        # stays MARGIN below where the head flares, the lower palm MARGIN above the butt.
        MARGIN = .07  # palm centre to the head's flare: half a fist (~4.5 cm) plus clearance
        co = np.array([v.co[:] for v in mace.data.vertices]); ax = np.array(dst['axis']); b0 = np.array(dst['butt'])
        t = (co - b0) @ ax; rad = np.linalg.norm((co - b0) - np.outer(t, ax), axis=1)
        bins = np.linspace(0, dst['length'], 61); prof = np.array([rad[(t >= lo) & (t < hi)].max() if ((t >= lo) & (t < hi)).any() else 0 for lo, hi in zip(bins[:-1], bins[1:])])
        haft_r = np.median(prof[5:40]); head_start = float(bins[int(np.argmax(prof[30:] > 1.8 * haft_r)) + 30])
        def palm(side):
            return (rig.matrix_world @ ((rig.pose.bones['hand_' + side].head + rig.pose.bones['middle_01_' + side].head) / 2))
        tr, tl = [], []
        for row in data['frames']:
            sc.frame_set(row['frame']); bpy.context.view_layer.update(); inv = mace.matrix_world.inverted()
            tr.append(float((np.array(inv @ palm('r')) - b0) @ ax)); tl.append(float((np.array(inv @ palm('l')) - b0) @ ax))
        need = max(tr) - head_start + MARGIN; room = min(tl) - MARGIN
        slide = max(0.0, min(need, room))
        for row in data['frames']:
            sc.frame_set(row['frame']); bpy.context.view_layer.update()
            hand = rig.matrix_world @ rig.pose.bones['hand_r'].matrix
            mace.matrix_world = hand @ M(row['weapon_in_hand']) @ T @ Matrix.Translation(Vector(-slide * ax))
            for p in ('location', 'rotation_quaternion', 'scale'):
                mace.keyframe_insert(p, frame=row['frame'])
        mace.hide_render = False; mace.hide_viewport = False
        report.update(mace_haft_m=dst['length'] * scale, source_haft_m=src['length'], source_weapon=data['weapon']['name'],
                      mace_head_start_m=head_start * scale, mace_slide_m=slide * scale, slide_needed_m=need * scale, slide_room_m=room * scale,
                      upper_palm_on_haft_m=[min(tr) * scale, max(tr) * scale], lower_palm_on_haft_m=[min(tl) * scale, max(tl) * scale])
    sc.frame_set(sc.frame_start)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    (out.with_suffix('.json')).write_text(json.dumps(report, indent=1)); print('## applied', report, flush=True)
