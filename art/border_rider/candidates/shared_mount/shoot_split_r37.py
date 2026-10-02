"""Current Border Rider: independent native shot layers, offline review only.

No source scene saves, production atlas writes, runtime changes or deployment.
R36 animation is preserved, including its unresolved recorded contact failures.
"""
import sys, json
from pathlib import Path
from contextlib import contextmanager
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shoot_directions_r36 as shot
import render_movement_r35 as movement
base, source, r28, r14, r23 = shot.base, shot.source, shot.r28, shot.r14, shot.r23
cloth, reins = shot.cloth, shot.reins
OUT = base.ART / 'border_rider/review/shoot_split_r37'


@contextmanager
def only(objects):
    saved = {o: o.hide_render for o in bpy.data.objects if o.type == 'MESH'}
    try:
        for o, hidden in saved.items():
            o.hide_render = hidden or o not in objects
        bpy.context.view_layer.update()
        yield
    finally:
        for o, hidden in saved.items():
            o.hide_render = hidden
        bpy.context.view_layer.update()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    probe = '--probe' in sys.argv
    frozen = json.loads((HERE/'upright_selected_r34_receipt.json').read_text())['source_sha256']
    for p in (Path(__file__), Path(shot.__file__), Path(movement.__file__),
              Path(base.warrior.__file__), base.br.DATA/'actions.json'):
        frozen[str(p.relative_to(base.REPO))] = base.sha(p)
    for rel, digest in frozen.items():
        assert base.sha(base.REPO/rel) == digest, rel
    reference = source.reference_snapshot()
    stage, originals, _ = r14.prepare()
    source.validate_reference(stage, reference)
    native_horse_pose = stage.horse_pose
    socket = Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle, _, _ = r28.build(stage, originals, socket, .50)
    idle = [r28.gesture(stage, r28.synchronize_seat(stage, f)) for f in idle]
    r28.r26.install_horse_samples(stage, idle)
    rest = idle[0]
    r23.apply(stage, rest, True)
    dye = cloth.install(stage, base)
    cloth.tint(dye, base, base.cs.RED)
    protected = {o.name: cloth.geometry_digest(o) for o in bpy.data.objects if o.type == 'MESH'}
    material_hashes = {m.name: r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    stage.sc.horse_rest()
    bpy.context.view_layer.update()
    gear = reins.rear.build(stage, base)
    reins.rear.r30.tint(gear, base, base.cs.RED)
    r23.apply(stage, rest, True)
    actor, upper_frames = shot.build(stage, rest)
    stage.horse_pose = native_horse_pose
    moving = movement.build(stage, rest)
    r28.r26.install_horse_samples(stage, idle)
    r23.apply(stage, rest, True)
    # Split the current fitted outfit into semantic render copies. Do not reuse
    # the old per-facing split: changing membership by two independent headings
    # can duplicate or omit equipment in cross-facing combinations.
    parts = {key: obj for key,(obj,index) in base.warrior._STATE.get('parts',{}).items()}
    if not parts:
        parts = base.warrior.build_parts()
    assert all(len(o.data.polygons) > 0 for o in parts.values())
    arrow = base.br.build_arrow()
    arrow.name = 'BR_R37_Shooting_Arrow'
    arrow.parent = stage.sc.tt
    string = base.br.mesh_object('BR_R37_Drawn_String', bmesh.new(),
                                base.br.material('br_string','string'), parent=stage.sc.tt)
    base.rs.setup_render(base.CFG, 12)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('BR_R37_Independent_Shot_Layers')
    # Ground pivot is directly beneath the seated pelvis, shared by all layers.
    # Center around this fixed point BEFORE heading rotation. Rotating an offset
    # upper body around the old scene origin would orbit it away from the saddle.
    pelvis = stage.sc.rig.matrix_world @ rest['pose'].m['pelvis'].translation
    stage.sc.tt.location.x -= pelvis.x
    stage.sc.tt.location.y -= pelvis.y
    pivot_translation = list(stage.sc.tt.location)
    checks, membership = [], {}

    def prepare(f, family):
        stage.sc.tt.rotation_euler.z = 0
        r23.apply(stage, f, True)
        # Reins remain saddle-side, not in the shooting hand.
        reins.apply(gear, stage, base, {**f, 'pose':rest['pose']} if family == 'upper' else f)
        stage.kit['bow_string'].hide_render = family == 'upper'
        string.hide_render = family != 'upper'
        arrow.hide_render = family != 'upper' or f.get('arrow') is None
        if family == 'upper':
            base.br.replace_mesh(string, base.warrior.string_path_mesh(f['bow_m'], f['nock']))
            if f['arrow'] is not None:
                arrow.matrix_basis = f['arrow']
        bpy.context.view_layer.update()
        ids, points = source.source_hand_local(stage)
        assert ids == reference['ids']
        error = float(np.max(np.abs(points - np.array(reference['hand_local_coordinates']))))
        assert error < 3e-6
        return error

    def layers():
        lower = {stage.sc.horse_mesh, stage.kit['tack'], stage.kit['reins'], stage.kit['quiver'], stage.kit['case']}
        lower.update(parts[n] for n in ('leg_l','leg_r','skirt_l','skirt_r'))
        # Newly fitted harness objects are render-only meshes created by R30–32.
        lower.update(o for o in bpy.data.objects if o.type == 'MESH' and
                     (o.name.startswith('Kenchoo_') or o.name.startswith('BR_Harness') or o.name.startswith('BR_Rear') or o.name.startswith('BR_R30') or o.name.startswith('BR_R31') or o.name.startswith('BR_R32')))
        visible = {o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render}
        return lower & visible, visible - lower

    for family, frames in (('upper',upper_frames), ('standing',idle), ('moving',moving)):
        r28.r26.install_horse_samples(stage, idle if family != 'moving' else moving)
        for i, f in enumerate(frames):
            if probe and i != (20 if family == 'upper' else 0):
                continue
            error = prepare(f, family)
            lower, upper = layers()
            selected = upper if family == 'upper' else lower
            assert selected and stage.sc.horse_mesh in lower and parts['upper'] in upper
            names = sorted(o.name for o in selected if o != arrow)
            membership.setdefault(family, names)
            assert names == membership[family], (family, i, 'layer membership changed')
            # Arrow visibility changes during the shot; that is intentional.
            if family == 'upper':
                targets = [base.warrior._STATE['display'], stage.sc.horse_mesh]
                checks.append({'family':family,'index':i,'fist_error_m':error,
                    'string_body_horse_pairs':base.bm.crossings([string],base.bm.tree_of(targets)),
                    'arrow_body_horse_pairs':base.bm.crossings([arrow],base.bm.tree_of(targets)) if not arrow.hide_render else 0})
            else:
                checks.append({'family':family,'index':i,'fist_error_m':error,'seat':r28.seat_check(stage,f)})
            for heading in range(8):
                stage.sc.tt.rotation_euler.z = base.hc.facing_turn(heading)
                bpy.context.view_layer.update()
                base.hc.gk.aim_camera(cam,Vector((0,0,1.60)),Vector(base.hc.GAME_DIR),4.10)
                dest = OUT/'layers'/family/f'f{heading}'/f'{i:02d}.png'
                dest.parent.mkdir(parents=True,exist_ok=True)
                with only(selected):
                    base.hc.gk.render_png(cam,dest,(432,432))
            stage.sc.tt.rotation_euler.z = 0
            print('## R37 rendered',family,i,'fist',error,flush=True)
    stage.sc.tt.location = Vector((0,0,0))
    # Restore the original frame before comparing dynamic display geometry.
    r28.r26.install_horse_samples(stage,idle)
    string.hide_render = arrow.hide_render = True
    r23.apply(stage,rest,True)
    for name,digest in protected.items():
        assert cloth.geometry_digest(bpy.data.objects[name]) == digest,name
    for name,digest in material_hashes.items():
        assert r14.r6.material_signature(bpy.data.materials[name]) == digest,name
    for rel,digest in frozen.items():
        assert base.sha(base.REPO/rel) == digest,rel
    report = {'operation':'Current-kit native upper/lower independent shooting preview',
        'probe':probe,'source_sha256':frozen,'protected_meshes':protected,'material_signatures':material_hashes,
        'checks':checks,'membership':membership,'pivot_translation_m':pivot_translation,
        'shot_table':shot.ba.SHOT_TABLE,'upper_phase_ms':50,'standing_phase_ms':100,'moving_sample_ms':25,
        'coverage':'64 independent heading/aim composites per movement state. Upper R36 shot preserved. Standing lower 32 samples, moving lower 32 samples including alternates. Static baseline carrier timing, no live trace.',
        'limitations':'R36 arrow/string contacts unresolved. Shared upper art cannot encode pair-specific anatomical twists. Upper/lower occlusion and asynchronous seam require author review. Shield still hidden pending fit. No production sprites or game changes.',
        'author_review':'pending','installed':False}
    (OUT/('probe.json' if probe else 'manifest.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R37 complete',len(checks),'samples',flush=True)


if __name__ == '__main__':
    main()
