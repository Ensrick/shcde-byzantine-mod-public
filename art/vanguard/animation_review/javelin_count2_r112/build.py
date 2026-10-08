"""Visibility-only derivative of the approved complete R111 action."""
import bpy
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / 'art/tools'))
import anim_cookbook as ac
source = json.loads((HERE.parent / 'javelin_arm_plane_r111/manifest.json').read_text())
approval = json.loads((HERE.parent / 'javelin_arm_plane_r111/approval.json').read_text())
assert approval['state'] == '3D-APPROVED'
assert source['sha256'] == approval['sha256']
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == source['sha256']
prop = bpy.data.objects['Vanguard_Javelin_Left_C']
assert prop.type == 'MESH' and prop.parent_bone == 'hand_l'
assert not prop.hide_render
ad = prop.animation_data
assert ad and ad.action and not ad.drivers and not ad.nla_tracks
source_visibility_action = ad.action.name
ad.action.use_fake_user = True  # Retain the original action after the object switches to its copy.
action = ad.action.copy()
action.name = 'Vanguard_R112_Hidden_Spare_C'
ad.action = action
ad.action_slot = action.slots[0]
curves = [fc for fc in ac.channelbag(action).fcurves if fc.data_path == 'hide_render']
assert len(curves) == 1
for k in curves[0].keyframe_points:
    k.co.y = k.handle_left.y = k.handle_right.y = 1.0
curves[0].update()
prop.hide_render = True
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
assert prop.hide_render
root = Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-count2-r112/final')
root.mkdir(parents=True, exist_ok=True)
dest = root / 'vanguard_javelin2_throw_r112.blend'
assert not dest.exists(), 'Never overwrite a frozen review scene.'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
m = {
    'scene': str(dest), 'sha256': hashlib.sha256(dest.read_bytes()).hexdigest(),
    'source_scene': source['scene'], 'source_sha256': source['sha256'],
    'source_approval': '../javelin_arm_plane_r111/approval.json',
    'rig': source['rig'], 'action': source['action'], 'kit': 'javelin2',
    'frames': source['frames'], 'source_fps': source['source_fps'],
    'preview_fps': source['preview_fps'], 'release_frame': source['release_frame'],
    'projectile_hide_frame': source['projectile_hide_frame'],
    'hidden_spare': prop.name, 'raw_render_root': str(root),
    'source_spare_action': source_visibility_action,
    'hidden_spare_action': action.name,
    'allowed_visibility_change': 'Isolated copy of spare C action; only hide_render keys set to True. Preserve every transform curve; retain original action with fake-user storage flag.',
    'status': 'PROPOSED ammunition-count derivative; complete checks/review pending',
    'author_review': 'pending', 'installed_in_game': False,
    'native_export_migration_done': False
}
(HERE / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n')
print('## R112 visibility-only two-javelin scene', m['sha256'], flush=True)
