"""R29 authentic material previews over the approved R28 idle; headless only."""
import sys, json
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rest_fidget_r28 as r28
import team_cloth_r29 as cloth
base, source, r14, r26, r23 = r28.base, r28.source, r28.r14, r28.r26, r28.r23
OUT = base.ART / 'border_rider/review/team_cloth_r29'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ref = source.reference_snapshot()
    stage, originals, frozen = r14.prepare()
    source.validate_reference(stage, ref)
    prior = json.loads((HERE / 'rest_fidget_r28_receipt.json').read_text())
    frozen.update(prior['source_sha256'])
    for rel, sha in prior['source_sha256'].items():
        assert base.sha(base.REPO / rel) == sha, rel
    socket = Matrix(json.loads((HERE / 'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    frames, _, _ = r28.build(stage, originals, socket, .50)
    frames = [r28.gesture(stage, r28.synchronize_seat(stage, f)) for f in frames]
    r26.install_horse_samples(stage, frames)
    r23.apply(stage, frames[0], True)
    objects = [o for o in bpy.data.objects if o.type == 'MESH']
    protected = {o.name: cloth.geometry_digest(o) for o in objects}
    materials = {m.name: r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes}
    base.rs.setup_render(base.CFG, 20)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('R29_Team_Cloth_Review')
    views = {'front': (0, 1, -.15), 'left': (-1, 0, -.15),
             'back': (0, -1, -.15), 'threequarter': (-1, 1, -.20)}
    def review(label):
        for view, d in views.items():
            base.hc.gk.aim_camera(cam, Vector((0, -.10, 1.50)), Vector(d), 3.35)
            base.hc.gk.render_png(cam, OUT / f'{label}_{view}.png', (576, 576))
        base.hc.gk.aim_camera(cam, Vector((0, -.10, 1.79)), Vector((-1, 1, -.18)), 1.60)
        base.hc.gk.render_png(cam, OUT / f'{label}_close.png', (432, 432))
        stage.sc.tt.rotation_euler.z = base.hc.facing_turn(1)
        bpy.context.view_layer.update()
        base.hc.gk.aim_camera(cam, Vector((0, 0, 1.40)), Vector(base.hc.GAME_DIR), 360 / base.hc.GAME_PPM)
        base.hc.gk.render_png(cam, OUT / f'{label}_native.png', (360, 360))
        stage.sc.tt.rotation_euler.z = 0
        bpy.context.view_layer.update()
        print('## R29 rendered', label, flush=True)
    review('before')
    state = cloth.install(stage, base)
    for o in objects:
        assert cloth.geometry_digest(o) == protected[o.name], o.name
    # Copy/slot edits must preserve every original material graph.
    for name, signature in materials.items():
        assert r14.r6.material_signature(bpy.data.materials[name]) == signature, name
    checks = []
    for f in frames:
        r23.apply(stage, f, True)
        ids, points = source.source_hand_local(stage)
        assert ids == ref['ids']
        error = float(np.max(np.abs(points - np.array(ref['hand_local_coordinates']))))
        assert error < 3e-6
        checks.append({'phase': f['p'], 'source_fist_error_m': error,
                       'seat_sync': r28.seat_check(stage, f),
                       'joint_metrics': r26.r25.r22.joint_metrics(f['pose'])})
    r23.apply(stage, frames[0], True)
    for team, rgb in [('red', base.cs.RED), ('blue', base.cs.BLUE), ('neutral', None)]:
        cloth.tint(state, base, rgb)
        review(team)
    # Flat emission is a 3D shader-derived ID; only the two new regions count.
    scene = bpy.context.scene
    old_color = (scene.view_settings.view_transform, scene.view_settings.look,
                 scene.view_settings.exposure, scene.view_settings.gamma)
    mask_graphs = {m.name: r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes}
    try:
        # Preserve fractional shader coverage numerically in the ID PNG.
        scene.view_settings.view_transform = 'Raw'
        scene.view_settings.look = 'None'
        scene.view_settings.exposure = 0
        scene.view_settings.gamma = 1
        with cloth.new_region_mask():
            review('new_region_mask')
    finally:
        scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure, scene.view_settings.gamma = old_color
    for name, signature in mask_graphs.items():
        assert r14.r6.material_signature(bpy.data.materials[name]) == signature, name
    cloth.tint(state, base, base.cs.RED)
    for rel, sha in prior['source_sha256'].items():
        assert base.sha(base.REPO / rel) == sha, rel
    for p in (Path(__file__), Path(cloth.__file__), HERE / 'rest_fidget_r28_receipt.json'):
        frozen[str(p.relative_to(base.REPO))] = base.sha(p)
    report = {'operation': '3D-only selective team dye: padded torso above belt, green field of patterned saddle blanket; keep quilt, cream/gold pattern and all motion/geometry.',
              'selection': {k: v for k, v in state.items() if k != 'materials'},
              'new_materials': [m.name for m in state['materials']],
              'geometry_sha256': protected, 'original_material_sha256': materials,
              'source_sha256': frozen, 'checks': checks,
              'idle_approved': 'R28 e07c610, author 2026-10-01: OK that is fine',
              'installed': False, 'author_material_review': 'pending',
              'mask_scope': 'R29 additions only; merge with existing mask during future atlas export; never whiten the entire blanket material.',
              'mask_colour_management': 'Raw view, None look, exposure 0, gamma 1; emission coverage, all shader graphs restored and checked.',
              'coverage': '32 original-fist/saddle/joint samples; all mesh positions/topology/weights/UVs unchanged by material installation; original material graphs preserved before tinting; Cycles neutral/red/blue/ID at four static angles plus close/native. Other actions, full eight-facing masks, atlas/runtime not tested.'}
    (HERE / 'team_cloth_r29_receipt.json').write_text(json.dumps(report, indent=2))
    (OUT / 'manifest.json').write_text(json.dumps(report, indent=2))
    print('## R29 complete', state['counts'], flush=True)


if __name__ == '__main__':
    main()
