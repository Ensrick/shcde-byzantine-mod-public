"""Undo rejected R2 bow-arm solve; show the earlier mounted hold unaltered."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review as base
OUT = base.ART / 'border_rider' / 'review' / 'restored_hold_r3'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = json.loads((HERE / '_work' / 'loop_report.json').read_text())
    frozen = source['source_sha256']
    for relative, expected in frozen.items():
        assert base.sha(base.REPO / relative) == expected, f'Baseline changed: {relative}'
    base.rr.wear_on_build(shield=True, team=base.cs.RED)
    stage = base.bid.Stage()
    base.warrior.build_parts()
    frames, _ = base.bid.idle_props(stage, base.bid.idle_frames(stage))
    base.apply(stage, frames[0])
    # Diagnostic only: no new shield attachment or arm fitting is attempted.
    for obj in base.rr._SCENE['shields'].values():
        obj.hide_render = True
    base.rs.setup_render(base.CFG, 16)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('RestoredHoldR3_Camera')
    views = {'front': (0, 1, -.32), 'left': (-1, 0, -.32),
             'front_left': (-1, 1, -.4), 'front_right': (1, 1, -.4)}
    for name, direction in views.items():
        base.hc.gk.aim_camera(cam, Vector((0, 0, 1.4)), Vector(direction), 3.9)
        base.hc.gk.render_png(cam, OUT / f'{name}.png', (640, 640))
        print('## restored hold', name, flush=True)
    target = Vector((.1, -.34, 1.89))
    for name, direction in {'arm_front': (0, 1, 0), 'arm_left': (-1, 0, 0),
                            'arm_front_right': (1, 1, -.1)}.items():
        base.hc.gk.aim_camera(cam, target, Vector(direction), 1.05)
        base.hc.gk.render_png(cam, OUT / f'{name}.png', (640, 640))
        print('## arm diagnostic', name, flush=True)
    outfit = base.warrior._STATE['source']
    material_audit = [{'name': m.name, 'image_nodes': [n.image.name if n.image else None
                      for n in m.node_tree.nodes if n.type == 'TEX_IMAGE']}
                     for m in outfit.data.materials if m and m.use_nodes]
    for relative, expected in frozen.items():
        assert base.sha(base.REPO / relative) == expected, f'Input changed during render: {relative}'
    report = {'change': 'Removed all R2 bow translation, tilt search and elbow swivel overrides.',
        'pose_source': 'Existing R1 mounted hold from data/mounted.json; procedural, not a source riding clip.',
        'shield': 'Hidden only for diagnostic; arm carry fit deferred.',
        'phase': 1, 'views': list(views), 'checks': frames[0]['rep'],
        'materials': material_audit, 'source_sha256': frozen,
        'input_files_unchanged': True, 'author_review': 'pending', 'installed': False,
        'texture_status': 'Original Textures.rar and Warrior.mtl absent; flat placeholders retained, not restored textures.'}
    (OUT / 'manifest.json').write_text(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
