"""The Lord's at-rest idle (Claude, 2026-10-06).

Author 2026-10-06: "The at rest idle doesn't work either" (the Varangian's relaxed idle leans on
the grounded greataxe; with the mace it became a raised staff). The Lord's at-rest stance is the
first pose of his building-inspection block, held for long stretches (CHECKLIST.md item 4).

Built from two author-approved Varangian clips on the same skeleton:
- the whole body and the weapon arm: the approved one-handed rest (axe_shared_rest/outward_head_r2,
  "rest_still"), which carries a one-handed weapon pointing down at his side;
- the left arm, hand on the hip: the Danish relaxed idle R3 (its shield arm would hold nothing).
The mace takes the one-handed axe's place in that hand, head down, palm PALM_ABOVE_BUTT above the
pommel end.

  blender -b <rest_still.blend> --python rest_idle.py -- extract <arm.json> [frame]
  blender -b <dressed Lord_Relaxed_Idle.blend> --python rest_idle.py -- apply <arm.json> <out.blend>
"""
import bpy, json, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'tools')]
import anim_cookbook as ac

A = sys.argv[sys.argv.index('--') + 1:]
MODE = A[0]
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; sc = bpy.context.scene
ARM = ('clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r')
FINGERS = ('thumb_', 'index_', 'middle_', 'ring_', 'pinky_')
def right_arm(name): return name in ARM or (name.startswith(FINGERS) and name.endswith('_r'))
def left_arm(name): return name in ('clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l') or (name.startswith(FINGERS) and name.endswith('_l'))
def rows(m): return [list(r) for r in m]
def haft_line(co):
    c = co.mean(0); w, v = np.linalg.eigh(np.cov((co - c).T)); ax = v[:, 2]
    t = (co - c) @ ax; lo, hi = t.min(), t.max()
    def spread(sel):
        p = co[sel] - c; return np.linalg.norm(p - np.outer(p @ ax, ax), axis=1).mean()
    if spread(t > lo + .85 * (hi - lo)) < spread(t < lo + .15 * (hi - lo)):
        ax, t, lo, hi = -ax, -t, -hi, -lo
    return c + ax * lo, ax, float(hi - lo)
def palm_world():
    pb = rig.pose.bones; return rig.matrix_world @ ((pb['hand_r'].head + pb['middle_01_r'].head) / 2)

if MODE == 'extract':
    out = Path(A[1]); frame = int(A[2]) if len(A) > 2 else sc.frame_start
    sc.frame_set(frame); bpy.context.view_layer.update()
    axe = bpy.data.objects['Varangian_SharedRest_OneHand_Axe']
    hand = rig.matrix_world @ rig.pose.bones['hand_r'].matrix
    co = np.array([v.co[:] for v in axe.data.vertices]); butt, ax, length = haft_line(co)
    data = dict(source=bpy.data.filepath, frame=frame, action=rig.animation_data.action.name,
                pose={pb.name: rows(pb.matrix_basis) for pb in rig.pose.bones if right_arm(pb.name)},
                frame_range=[sc.frame_start, sc.frame_end], weapon_in_hand=rows(hand.inverted() @ axe.matrix_world), haft=dict(butt=butt.tolist(), axis=ax.tolist(), length=length))
    out.write_text(json.dumps(data, indent=1)); print('## extracted', len(data['pose']), 'bones from', data['action'], flush=True)

if MODE == 'apply':
    data = json.loads(Path(A[1]).read_text()); out = Path(A[2])
    PALM_ABOVE_BUTT, LORD_SCALE = .08, 1.11242
    # Left arm (hand on the hip) from the relaxed idle, read as seen (its guard included) before
    # that action is replaced. The relaxed idle twists the chest against the hips, so the arm is
    # carried relative to the hips: each bone keeps its orientation relative to the pelvis, the
    # chain stays attached at the shoulder (a chest-relative copy put the hand out in front).
    sc.frame_set(sc.frame_start); bpy.context.view_layer.update()
    chain = sorted((pb for pb in rig.pose.bones if left_arm(pb.name)), key=lambda pb: len(pb.parent_recursive))
    seen = {pb.name: pb.matrix.copy() for pb in chain}; pelvis_seen = rig.pose.bones['pelvis'].matrix.copy()
    body_from = rig.animation_data.action.name
    with bpy.data.libraries.load(data['source']) as (_s, _d): _d.actions = [data['action']]
    act = _d.actions[0].copy(); act.name = 'Lord_Rest_Idle_R1'; bpy.data.actions.remove(_d.actions[0])
    # The Danish scenes carry the Varangian's anatomical guard (VG_ANAT helper bones; hands and feet
    # copy their "end driver" bones). The rest clip was authored and approved on the plain rig, so
    # the guard is muted in this scene, or it overrides the clip's hands and feet.
    vg_muted = 0
    for pb in rig.pose.bones:
        for c in pb.constraints:
            if c.name.startswith('VG '): c.mute = True; vg_muted += 1
    for pb in rig.pose.bones: pb.matrix_basis = Matrix.Identity(4)   # bones the rest clip does not key stay at rest, as in its scene
    # The Danish scenes keep 30 bones (the arms among them) in Euler mode; the rest clip keys
    # quaternions, which Euler-mode bones ignore.
    for fc in ac.channelbag(act).fcurves:
        if fc.data_path.endswith('rotation_quaternion'): rig.pose.bones[fc.data_path.split('"')[1]].rotation_mode = 'QUATERNION'
    rig.animation_data.action = act
    if hasattr(rig.animation_data, 'action_slot') and act.slots: rig.animation_data.action_slot = act.slots[0]
    sc.frame_start, sc.frame_end = data['frame_range']
    cb = ac.channelbag(act)
    for fc in list(cb.fcurves):
        if fc.data_path.startswith('pose.bones["') and left_arm(fc.data_path.split('"')[1]): cb.fcurves.remove(fc)
    sc.frame_set(sc.frame_start); bpy.context.view_layer.update()
    D = rig.pose.bones['pelvis'].matrix @ pelvis_seen.inverted()
    left = {}
    for pb in chain:
        want = (D @ seen[pb.name]).to_3x3().normalized().to_4x4(); want.translation = pb.matrix.translation
        pb.matrix = want; bpy.context.view_layer.update(); left[pb.name] = rows(pb.matrix_basis)
    for f in (sc.frame_start, sc.frame_end):
        for name, m in left.items():
            pb = rig.pose.bones[name]; pb.matrix_basis = Matrix(m)
            rot = 'rotation_quaternion' if pb.rotation_mode == 'QUATERNION' else 'rotation_euler'
            for p in ('location', rot, 'scale'): pb.keyframe_insert(p, frame=f)
    # Mace: on the one-handed axe's haft line, head down, pommel end just above the palm.
    mace = bpy.data.objects['Lord_Mace']
    mace.animation_data_clear(); mace.parent = None; mace.matrix_parent_inverse = Matrix.Identity(4)
    mco = np.array([v.co[:] for v in mace.data.vertices]); m_butt, m_ax, m_len = haft_line(mco)
    a_butt, a_ax = np.array(data['haft']['butt']), np.array(data['haft']['axis'])
    sc.frame_set(sc.frame_start); bpy.context.view_layer.update()
    hand = rig.matrix_world @ rig.pose.bones['hand_r'].matrix
    W = hand @ Matrix(data['weapon_in_hand'])                 # axe object -> world, at this pose
    k = float(np.mean(W.to_scale()))
    palm_t = float((np.array(W.inverted() @ palm_world()) - a_butt) @ a_ax) * k   # palm along the axe haft, metres
    down = a_ax if (W.to_3x3() @ Vector(a_ax)).z < 0 else -a_ax   # the mace's head points at the ground
    butt_t = palm_t - PALM_ABOVE_BUTT * float(down @ a_ax)        # pommel end just above the palm
    R = Vector(m_ax).rotation_difference(Vector(down)).to_matrix().to_4x4()
    S = Matrix.Diagonal((1 / (LORD_SCALE * k),) * 3 + (1,))
    T = Matrix.Translation(Vector(a_butt + a_ax * butt_t / k)) @ R @ S @ Matrix.Translation(-Vector(m_butt))
    mace.matrix_world = W @ T
    world = mace.matrix_world.copy(); mace.parent, mace.parent_type, mace.parent_bone = rig, 'BONE', 'hand_r'; mace.matrix_world = world
    bpy.context.view_layer.update()
    head_low = min((mace.matrix_world @ v.co).z for v in mace.data.vertices)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    report = dict(body_from=data['source'], left_arm_from=body_from, weapon_frame=data['frame'], guard_constraints_muted=vg_muted, palm_above_butt_m=PALM_ABOVE_BUTT,
                  mace_lowest_point_above_ground_m=round(head_low, 4))
    out.with_suffix('.json').write_text(json.dumps(report, indent=1)); print('## rest idle', report, flush=True)
