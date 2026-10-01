"""Authentic fitting review of two rear saddle connections; no production edits."""
import sys, json
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rest_fidget_r28 as r28
import team_cloth_r29 as cloth
import rear_saddle_r31 as rear
base, source, r14, r26, r23 = r28.base, r28.source, r28.r14, r28.r26, r28.r23
OUT = base.ART/'border_rider/review/rear_saddle_r31'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    frozen = json.loads((HERE/'horse_harness_r30_receipt.json').read_text())['source_sha256']
    for rel, sha in frozen.items():
        assert base.sha(base.REPO/rel) == sha, rel
    ref = source.reference_snapshot()
    stage, originals, _ = r14.prepare()
    source.validate_reference(stage, ref)
    socket = Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    frames, _, _ = r28.build(stage, originals, socket, .50)
    frames = [r28.gesture(stage, r28.synchronize_seat(stage, f)) for f in frames]
    r26.install_horse_samples(stage, frames)
    r23.apply(stage, frames[0], True)
    dye = cloth.install(stage, base)
    cloth.tint(dye, base, base.cs.RED)
    protected = {o.name: cloth.geometry_digest(o) for o in bpy.data.objects if o.type == 'MESH'}
    stage.sc.horse_rest()
    bpy.context.view_layer.update()
    state = rear.build(stage, base)
    rear.r30.tint(state, base, base.cs.RED)
    r30_mesh_sha = cloth.geometry_digest(state['harness'])
    checks = []
    for f in frames:
        r23.apply(stage, f, True)
        checks.append({'phase': f['p'], 'joins': rear.apply(state, stage, base, f), 'seat': r28.seat_check(stage, f)})
    r23.apply(stage, frames[0], True)
    rear.apply(state, stage, base, frames[0])
    for name, sha in protected.items():
        assert cloth.geometry_digest(bpy.data.objects[name]) == sha, name
    assert cloth.geometry_digest(state['harness']) == r30_mesh_sha
    base.rs.setup_render(base.CFG, 20)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('R31_Rear_Join_Review')
    views = {'left': (-1,0,-.18), 'right': (1,0,-.18), 'back': (0,-1,-.22), 'rear_threequarter': (-1,-1,-.30)}
    for label in ('before', 'after'):
        state['r31_connections'].hide_render = label == 'before'
        for view, direction in views.items():
            base.hc.gk.aim_camera(cam, Vector((0,.19,1.30)), Vector(direction), 1.30)
            base.hc.gk.render_png(cam, OUT/f'{label}_{view}.png', (576,576))
            print('## R31 render', label, view, flush=True)
    for p in (12,24):
        f = next(f for f in frames if f['p'] == p)
        r23.apply(stage, f, True)
        rear.apply(state, stage, base, f)
        base.hc.gk.aim_camera(cam, Vector((0,.19,1.30)), Vector((-1,-1,-.30)), 1.30)
        base.hc.gk.render_png(cam, OUT/f'after_phase{p:02d}.png', (576,576))
    for rel, sha in frozen.items():
        assert base.sha(base.REPO/rel) == sha, rel
    for path in (Path(__file__), Path(rear.__file__), HERE/'horse_harness_r30_receipt.json'):
        frozen[str(path.relative_to(base.REPO))] = base.sha(path)
    receipt = {'operation': 'Connect existing R30 rear strap ends to actual R11 saddle rear leather flap corners.',
               'source_sha256': frozen, 'protected_meshes': protected, 'r30_harness_geometry_sha256': r30_mesh_sha,
               'saddle_anchor_local': [list(p) for p in state['r31_saddle_anchors_local']],
               'saddle_anchor_roles': state['r31_saddle_anchor_roles'], 'checks': checks,
               'author_review': 'pending', 'installed': False,
               'coverage': '32 endpoint and seat checks; original mesh and R30 harness geometry fingerprints; four matched close views and phases 12/24. No continuous collision/gait/physics certification.'}
    (HERE/'rear_saddle_r31_receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    (OUT/'manifest.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print('## R31 complete', state['r31_saddle_anchors_local'], flush=True)


if __name__ == '__main__':
    main()
