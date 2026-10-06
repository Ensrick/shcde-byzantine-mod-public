"""The Lord on the Varangian: the Lord's mace in place of the Danish greataxe (Claude, 2026-10-06).

Author 2026-10-06: "take the Varangian model and animations using the two-handed axe. Replace
the axe with this mace. No need to scale up the model, we'll just have to make sure the mace fits
the hands." and "In-game to make the model bigger, we'll simply render its sprites at a larger
size." Earlier (2026-10-06) on the rebuilt Lord: the mace was "no longer in his right hand and his
default grip is too high up the shaft in both hands".

blender -b <approved Varangian Danish-axe scene.blend> --python mace_on_varangian.py -- <out.blend>

The Varangian scene is only read; the result is saved as a new file.
- The mace (from the Lord asset library, the approved R20 mace) is parented to the Varangian's
  axe object, so it follows every approved axe motion and stays in the right hand, which carries
  the axe socket. The axe is hidden, not removed: its animation drives the mace.
- Size: the Lord's mace in proportion to this figure (the Lord was 1.112x taller than the base;
  the figure is not scaled up any more, so the mace is scaled by 1/1.112).
- The mace lies on the axe's haft line. Two-handed actions: the butt sits BUTT_MARGIN below the
  lowest hand, so both hands hold the lower shaft, and the upper hand stays HEAD_MARGIN below the
  head. One-handed actions: the hand ONE_HAND_HEAD below the head. Where the hands slide along
  the axe haft further than the shorter mace allows (the overhead chop), the mace slides through
  the grip instead, smoothly, frame by frame.
"""
import bpy, json, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector

OUT = Path(sys.argv[sys.argv.index('--') + 1])
LIB = 'D:/CodexArtBackups/lord-rebuild/Lord_Assets_Rest.blend'
LORD_SCALE = 1.11242                       # the rebuilt Lord's uniform scale (build_report.json)
BUTT_MARGIN, HEAD_MARGIN, ON_HAFT = .06, .07, .06   # metres: palm centre to butt end / to head flare; palm within this of the haft = holding it
sc = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
axe = bpy.data.objects['Varangian_Core_danish_axe_Weapon']

def haft_line(co):
    """Long axis of a weapon mesh: PCA axis, oriented butt -> head (head = the end with more spread)."""
    c = co.mean(0); w, v = np.linalg.eigh(np.cov((co - c).T)); ax = v[:, 2]
    t = (co - c) @ ax; lo, hi = t.min(), t.max()
    def spread(sel):
        p = co[sel] - c; return np.linalg.norm(p - np.outer(p @ ax, ax), axis=1).mean()
    if spread(t > lo + .85 * (hi - lo)) < spread(t < lo + .15 * (hi - lo)):
        ax, t, lo, hi = -ax, -t, -hi, -lo
    return c + ax * lo, ax, float(hi - lo)
def profile(co, butt, ax, length, bins=60):  # max radius per slice along the haft
    t = (co - butt) @ ax; r = np.linalg.norm((co - butt) - np.outer(t, ax), axis=1)
    edges = np.linspace(0, length, bins + 1)
    return edges, np.array([r[(t >= a) & (t < b)].max() if ((t >= a) & (t < b)).any() else 0 for a, b in zip(edges[:-1], edges[1:])])

with bpy.data.libraries.load(LIB) as (_s, _d): _d.objects = ['Rest_Lord_Drawn_Spathion']
mace = _d.objects[0]; sc.collection.objects.link(mace); mace.name = 'Lord_Mace'; mace.data.name = 'Lord_Mace'
mace.parent = None; mace.matrix_world = Matrix.Identity(4)
mco = np.array([v.co[:] for v in mace.data.vertices]); m_butt, m_ax, m_len = haft_line(mco)
edges, prof = profile(mco, m_butt, m_ax, m_len)
m_haft_r = float(np.median(prof[5:40])); i0 = 30 + int(np.argmax(prof[30:] > 1.8 * m_haft_r)); m_head = float(edges[i0])

aco = np.array([v.co[:] for v in axe.data.vertices]); a_butt, a_ax, a_len = haft_line(aco)
_, aprof = profile(aco, a_butt, a_ax, a_len); a_haft_r = float(np.median(aprof[5:40]))

# Palms along the axe haft, every frame, in metres (the axe object's own scale removed).
def palm(side):
    pb = rig.pose.bones
    return rig.matrix_world @ ((pb['hand_' + side].head + pb['middle_01_' + side].head) / 2)
rows = []
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    mw = axe.matrix_world; k = float(np.mean(mw.to_scale())); inv = mw.inverted()
    row = dict(frame=f, scale=k)
    for s in 'rl':
        p = np.array(inv @ palm(s)) - a_butt; t = float(p @ a_ax)
        row[s] = (t * k, float(np.linalg.norm(p - t * a_ax)) * k)
    rows.append(row)
mace_head_m = m_head / LORD_SCALE; mace_len_m = m_len / LORD_SCALE
# Where the mace butt may sit along the axe haft (metres from the axe butt) on each frame:
#  two hands on the haft: butt BUTT_MARGIN below the lower hand at most, head HEAD_MARGIN above
#  the upper hand at least (the preferred place is set below);
#
#  one hand only (the relaxed idle leans on the axe): the hand ONE_HAND_HEAD below the head (the
#  author on the old rest pose: "bring the head of the mace up a bit ... keeping his hand from
#  clipping into the head").
ONE_HAND_HEAD = .12
# Two-handed: the hands centred on the handle (butt to where the head flares), as placed in the
# first frame, which is his rest stance in every Danish action; the same placement then carries
# through the action (sliding only where the hands travel too far), so the mace does not jump
# between actions. History, author 2026-10-06: R1 put the butt at the lower fist ("that grip is a bit
# too low"); R3 left a fist of shaft below ("it's too raised in his hands, his hands should be
# positioned closer to the center of the shaft at rest, but not by moving his arms or hands, just
# the mace's position in them").
held = [[row[s][0] for s in 'rl' if row[s][1] < ON_HAFT] for row in rows]
assert any(held), 'no frame has a hand on the haft'
two_handed = any(len(h) == 2 for h in held)
lo = np.array([max(h) - mace_head_m + HEAD_MARGIN if h else -np.inf for h in held])
hi = np.array([min(h) - BUTT_MARGIN if h else np.inf for h in held])
first_two = next((h for h in held if len(h) == 2), None)
want = (float(np.mean(first_two)) - mace_head_m / 2 if two_handed else
        float(np.median([max(h) - mace_head_m + ONE_HAND_HEAD for h in held if h])))
s = np.clip(np.full(len(rows), want), lo, hi)
tight = lo > hi                                               # the hands span more than the mace allows
s[tight] = (lo[tight] + hi[tight]) / 2
if (s != want).any():                                         # the grip slides: smooth it, then keep it valid
    for _ in range(4):
        s = np.convolve(np.pad(s, 2, mode='edge'), np.ones(5) / 5, mode='valid')
        s = np.where(tight, (lo + hi) / 2, np.clip(s, lo, hi))
k0 = rows[0]['scale']
R = Vector(m_ax).rotation_difference(Vector(a_ax)).to_matrix().to_4x4()
S = Matrix.Diagonal((1 / (LORD_SCALE * k0),) * 3 + (1,))
def T(slide): return Matrix.Translation(Vector(a_butt + a_ax * slide / k0)) @ R @ S @ Matrix.Translation(-Vector(m_butt))
mace.parent = axe; mace.matrix_parent_inverse = Matrix.Identity(4); mace.rotation_mode = 'QUATERNION'
sliding = float(s.max() - s.min()) > 1e-4
for row, slide in zip(rows, s):
    mace.matrix_basis = T(float(slide))
    if sliding: mace.keyframe_insert('location', frame=row['frame'])
axe.hide_render = True; axe.hide_set(True)
sc.frame_set(sc.frame_start)

on = [(h, x) for h, x in zip(held, s) if h]
report = dict(source=bpy.data.filepath, frames=[sc.frame_start, sc.frame_end], action=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,
              mace_length_m=round(mace_len_m, 4), mace_head_from_butt_m=round(mace_head_m, 4), mace_haft_radius_m=round(m_haft_r / LORD_SCALE, 4),
              axe_length_m=round(a_len * k0, 4), axe_haft_radius_m=round(a_haft_r * k0, 4),
              frames_with_a_hand_on_haft=len(on), two_handed=two_handed, grip_slides=sliding, frames_hands_span_too_wide=int(tight.sum()),
              lowest_hand_above_butt_m=round(min(min(h) - x for h, x in on), 4),
              highest_hand_below_head_m=round(min(x + mace_head_m - max(h) for h, x in on), 4))
bpy.context.preferences.filepaths.save_version = 0
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
OUT.with_suffix('.json').write_text(json.dumps(report, indent=1))
print('## mace', report, flush=True)
