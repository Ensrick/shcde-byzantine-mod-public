"""Camera-only stills of the existing R2 idle. No blend or pose edits saved."""
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm_shield_r2 as candidate
base = candidate.base
OUT = base.ART / 'border_rider' / 'review' / 'arm_shield_r2' / 'static_angles'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report_path = base.OUT / 'loop_report.json'
    prior = json.loads(report_path.read_text())
    frozen = dict(prior['source_sha256'])
    frozen.update(prior['r2_inputs_sha256'])
    for relative, expected in frozen.items():
        assert base.sha(base.REPO / relative) == expected, f'Source changed since R2: {relative}'
    base.rr.wear_on_build(shield=True, team=base.cs.RED)
    stage = base.bid.Stage()
    base.warrior.build_parts()
    frames, _ = base.bid.idle_props(stage, base.bid.idle_frames(stage))
    base.apply(stage, frames[0])
    base.rs.setup_render(base.CFG, 32)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('R2_StaticAngles_Camera')
    labels = ['Front', 'Front-left (shield side)', 'Left (shield side)', 'Back-left',
              'Back', 'Back-right', 'Right (bow side)', 'Front-right']
    for i, label in enumerate(labels):
        angle = math.radians(i * 45)
        direction = Vector((-math.sin(angle), math.cos(angle), -math.tan(math.radians(18))))
        base.hc.gk.aim_camera(cam, Vector((0, 0, 1.4)), direction, 3.9)
        base.hc.gk.render_png(cam, OUT / f'{i+1:02d}.png', (720, 720))
        print('## angle', label, flush=True)
    shield = base.rr._SCENE['shields']['arm']
    rig = stage.sc.rig
    elbow = rig.matrix_world @ rig.pose.bones['lowerarm_l'].head
    target = shield.matrix_world.translation.lerp(elbow, .45)
    for name, direction in [('shield_face', (-1, -.55, -.15)),
                            ('forearm_and_straps', (1, 1, -.2))]:
        base.hc.gk.aim_camera(cam, target, Vector(direction), 1.15)
        base.hc.gk.render_png(cam, OUT / f'{name}.png', (720, 720))
        print('## closeup', name, flush=True)
    for relative, expected in frozen.items():
        assert base.sha(base.REPO / relative) == expected, f'Input changed during render: {relative}'
    (OUT / 'manifest.json').write_text(json.dumps({
        'source': str(report_path.relative_to(base.REPO)), 'phase': 1,
        'change': 'Cameras only; assembled unchanged R2 idle',
        'views': labels, 'elevation_degrees': 18, 'size': [720, 720],
        'renderer': 'Cycles; existing sprite lighting; red team tint',
        'source_files_unchanged': True, 'source_sha256': frozen,
        'coverage': 'Eight still views of idle phase 1; two attachment closeups. Shooting untested.',
        'author_review': 'pending', 'installed': False}, indent=2))

if __name__ == '__main__':
    main()
