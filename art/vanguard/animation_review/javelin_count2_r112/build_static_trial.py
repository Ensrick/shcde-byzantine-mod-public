"""Visibility-only derivative of the approved complete R111 action."""
import bpy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
source = json.loads((HERE.parent / 'javelin_arm_plane_r111/manifest.json').read_text())
approval = json.loads((HERE.parent / 'javelin_arm_plane_r111/approval.json').read_text())
assert approval['state'] == '3D-APPROVED'
assert source['sha256'] == approval['sha256']
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == source['sha256']
prop = bpy.data.objects['Vanguard_Javelin_Left_C']
assert prop.type == 'MESH' and prop.parent_bone == 'hand_l'
assert not prop.hide_render
prop.hide_render = True
root = Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-count2-r112')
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
    'status': 'PROPOSED ammunition-count derivative; complete checks/review pending',
    'author_review': 'pending', 'installed_in_game': False,
    'native_export_migration_done': False
}
(HERE / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n')
print('## R112 visibility-only two-javelin scene', m['sha256'], flush=True)
