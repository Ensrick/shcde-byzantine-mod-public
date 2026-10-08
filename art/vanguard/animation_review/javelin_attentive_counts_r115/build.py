"""Visibility-only reduced-count attentive idles from the approved R108 scene."""
import bpy
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / 'art/tools'))
import anim_cookbook as ac
source = json.loads((HERE.parent / 'javelin_attentive_r108/manifest.json').read_text())
approval = json.loads((HERE.parent / 'javelin_attentive_r108/approval.json').read_text())
assert approval['state'] == '3D-APPROVED' and source['sha256'] == approval['sha256']
assert hashlib.sha256(Path(source['scene']).read_bytes()).hexdigest() == source['sha256']
for count in (2, 1):
    bpy.ops.wm.open_mainfile(filepath=source['scene'])
    ac.play(bpy.data.objects[source['rig']], bpy.data.actions[source['action']])
    bpy.context.scene.frame_set(1)
    changes = []
    for name in (['Vanguard_Javelin_Left_C'] if count == 2 else ['Vanguard_Javelin_Left_B', 'Vanguard_Javelin_Left_C']):
        prop = bpy.data.objects[name]
        assert prop.type == 'MESH' and prop.parent_bone == 'hand_l' and not prop.hide_render
        ad = prop.animation_data
        assert not ad or (not ad.drivers and not ad.nla_tracks)
        old_action = ad.action if ad else None
        new_action = None
        if old_action:
            old_action.use_fake_user = True
            new_action = old_action.copy()
            new_action.name = f'Vanguard_R115_Count{count}_Hidden_{name}'
            ad.action = new_action
            if len(new_action.slots):
                ad.action_slot = new_action.slots[0]
            curves = [c for c in ac.channelbag(new_action).fcurves if c.data_path == 'hide_render']
            assert len(curves) <= 1
            if curves:
                for k in curves[0].keyframe_points:
                    k.co.y = k.handle_left.y = k.handle_right.y = 1.0
                curves[0].update()
            else:
                prop.hide_render = True
                prop.keyframe_insert(data_path='hide_render', frame=1)
                prop.keyframe_insert(data_path='hide_render', frame=source['frames'][1])
        prop.hide_render = True
        changes.append({'object': name, 'source_action': old_action.name if old_action else None, 'hidden_action': new_action.name if new_action else None})
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    assert all(bpy.data.objects[c['object']].hide_render for c in changes)
    root = Path(f'D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-attentive-counts-r115/count{count}')
    root.mkdir(parents=True, exist_ok=True)
    dest = root / f'vanguard_attentive_javelin{count}_r115.blend'
    assert not dest.exists(), 'Preserve frozen scenes.'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    m = {
        'scene': str(dest), 'sha256': hashlib.sha256(dest.read_bytes()).hexdigest(),
        'source_scene': source['scene'], 'source_sha256': source['sha256'],
        'source_approval': '../javelin_attentive_r108/approval.json',
        'rig': source['rig'], 'action': source['action'], 'kit': f'javelin{count}',
        'frames': source['frames'], 'source_fps': source['source_fps'], 'preview_fps': source['preview_fps'],
        'hidden_spares': changes, 'raw_render_root': str(root),
        'allowed_changes': 'Hide surplus spares only. Isolate any existing prop action and preserve all transform curves plus original actions. Original fists, grip, shield, motion, timing, materials and model unchanged.',
        'status': 'PROPOSED; complete checks and material review pending',
        'author_review': 'pending', 'installed_in_game': False, 'native_export_migration_done': False
    }
    (HERE / f'manifest{count}.json').write_text(json.dumps(m, indent=2) + '\n')
    print('## R115 saved count', count, m['sha256'], flush=True)
