"""Separate displaced-surface trial from the frozen rejected A recipe."""
from pathlib import Path
import hashlib
H = Path(__file__).resolve().parent
source = H / '_work/forward_cuffs/rejected_A/rebase_forward_cuffs.py'
text = source.read_text(encoding='utf8')
replacements = [
    ("W = H / '_work/forward_cuffs'", "W = H / '_work/forward_cuffs_B'"),
    ("'Cataphract_Forward_Current_Cuffs.blend'", "'Cataphract_Forward_Displacement_Cuffs_B.blend'"),
    ("'forward_cuff_receipt.json'", "'forward_cuff_B_receipt.json'"),
    ("inv = np.array((rig.matrix_world @ rig.pose.bones['hand_' + side].matrix).inverted())", "inv = np.array((rig.matrix_world @ rig.pose.bones['lowerarm_' + side].matrix).inverted())"),
    ("targets[role][side] = {'ids': ids, 'wrist_local_targets': (xyz @ inv.T)[:, :3]}",
     "old_key = 'original' if side == 'l' else 'original_positions'\n        old_xyz = np.array([skin(ob, ob.data.vertices[i]) @ np.r_[co, 1] for i, co in zip(ids, patch[old_key])])\n        targets[role][side] = {'ids': ids, 'wrist_local_targets': ((xyz - old_xyz) @ inv.T)[:, :3]}"),
    ("hand_matrix = np.array(rig.matrix_world @ rig.pose.bones['hand_' + side].matrix)", "hand_matrix = np.array(rig.matrix_world @ rig.pose.bones['lowerarm_' + side].matrix)"),
    ("world = np.c_[spec['wrist_local_targets'], np.ones(len(spec['ids']))] @ hand_matrix.T", "world = np.c_[spec['wrist_local_targets'], np.zeros(len(spec['ids']))] @ hand_matrix.T"),
    ("ob.data.vertices[i].co = (np.linalg.inv(m) @ desired)[:3]; ids.add(i)", "desired = desired + m @ np.r_[old[i], 1]\n            ob.data.vertices[i].co = (np.linalg.inv(m) @ desired)[:3]; ids.add(i)"),
    ("Approved fitted wrist-local cap shape mapped through actual source hand frame and source linear skin inverse.", "Approved fitting displacement mapped through actual source forearm frame onto original source positions and its linear skin inverse."),
]
for old, new in replacements:
    assert text.count(old) == 1, old
    text = text.replace(old, new)
(H / '_work/forward_cuffs_B').mkdir(parents=True, exist_ok=True)
(H / '_work/forward_cuffs_B/recipe.py').write_text(text, encoding='utf8')
exec(compile(text, str(source), 'exec'), {'__file__': str(H / 'rebase_forward_cuffs.py'), '__name__': '__main__'})
