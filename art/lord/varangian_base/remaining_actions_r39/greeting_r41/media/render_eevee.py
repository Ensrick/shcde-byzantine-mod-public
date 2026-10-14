"""Original approved EEVEE32 capture; exact greeting actor and fresh cloth replay."""
import ast
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from adapter import OLD, PIPE, REPO, UNIT, c, load, actor_result, source_authorities, coverage

m = load('_r41_original_eevee_renderer', OLD/'render_eevee.py')
original_guard = m.guard_render_state


def initialize(spec):
    _, phases = actor_result(spec); build, _ = source_authorities(spec)
    r26 = m.loaded('_r41_r26', UNIT.parent/'arm_reset_r26/guard.py')
    r28 = m.loaded('_r41_r28', UNIT.parent/'carry_skirt_r28/clavicle_guard.py')
    exact = m.loaded('_r41_material_loop', UNIT/'signature_memory/rest_render_compare_v2/compare_render.py')
    collector = exact.material_collector(UNIT.parent/'skirt_restore_r29/model_signature.py')
    rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    body = bpy.data.objects['Shared_Humanoid_CC0_Rig']; mace = bpy.data.objects['Lord_Mace']
    for name, action in spec['expected_actions'].items():
        ob = bpy.data.objects[name]
        actual = ob.animation_data.action if ob.animation_data else None
        slot = getattr(ob.animation_data,'action_slot',None) if ob.animation_data else None
        c.require((actual.name if actual else None) == action
                  and (slot.identifier if slot else None) == spec['expected_action_slots'][name],
                  'Actual greeting active action/slot changed:'+name)
    bpy.context.scene.frame_set(spec['source_action']['frame_start']); bpy.context.view_layer.update()
    # Reuse the exact production hash function that made ACTOR_PHASES, not a new signature format.
    tree = ast.parse((PIPE/'native_common.py').read_text(encoding='utf-8'))
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'actor_hash']
    c.require(len(nodes) == 1, 'Frozen actual actor hash helper absent')
    sys.path.insert(0, str(REPO/'art/tools'))
    import gear_kit as gk
    env = dict(bpy=bpy, np=np, hashlib=hashlib, c=c, gk=gk)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(PIPE/'native_common.py'), 'exec'), env)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); er = rig.evaluated_get(dg)
    mount = np.asarray((er.matrix_world@er.pose.bones['hand_r'].matrix).inverted()@mace.evaluated_get(dg).matrix_world)
    cape = bpy.data.objects[spec['cape_object']]
    c.require(cape.parent is None and not cape.constraints and not cape.vertex_groups
              and np.array_equal(np.asarray(cape.matrix_world), np.eye(4)), 'Untransformed exact native cape required')
    c.require(not cape.hide_render and not cape.hide_viewport and cape.get('raw_native_cloth') is True
              and cape.get('action_id') == build['action']['action_id'] and cape.get('team_colour_primary') is True,
              'Full visible genuine greeting/team cape required')
    c.require([mod.type for mod in cape.modifiers] == ['TRIANGULATE', 'SOLIDIFY']
              and abs(cape.modifiers[1].thickness-.002) < 1e-9 and cape.modifiers[1].offset == 0,
              'Audited complete2mm replay shell required')
    count, _ = coverage(spec['source_action'])
    with np.load(spec['cape_raw_path'], allow_pickle=False) as data:
        raw = np.array(data['positions']); review = np.array(data['review_positions']); faces = np.array(data['faces'])
    c.require(raw.shape == (120+count,1413,3) and review.shape == (count,1413,3)
              and np.isfinite(raw).all() and np.array_equal(review, raw[120:]),
              'Full unfiltered actual greeting raw sample domain required')
    c.require(np.array_equal(np.asarray([tuple(poly.vertices) for poly in cape.data.polygons]), faces),
              'Original replay face order changed')
    keys = cape.data.shape_keys.key_blocks
    c.require(len(keys) == count+1 and keys[0].name == 'Basis', 'Full native phase shape replay required')
    for index, key in enumerate(keys):
        phase = max(0,index-1); coordinates = np.empty(1413*3,np.float32); key.data.foreach_get('co',coordinates)
        c.require(index == 0 or key.name == 'Native phase'+str(phase), 'Raw phase key identity changed')
        c.require(np.array_equal(coordinates.reshape(1413,3),review[phase].astype(np.float32)),
                  'Actual saved key differs from raw sample')
    m.RENDER_GUARDS.update(r26=r26.source_guard, r28=r28.check_clavicles, rig=rig,
        raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'], reset=c.read(spec['reset_authority']),
        profile=json.loads(rig['R28_CLAVICLE_PROFILE']), collector=collector, materials=collector(),
        source_context=m.source_context(), anchors={}, body=body, mace=mace, right_mount=mount,
        actor_hash=env['actor_hash'], actor_phases=phases, phase_hashes=dict(zip(phases['frames'],phases['hashes'],strict=True)),
        cape=cape, cape_review=review, cape_spec=spec,
        anchor_scope='Actual clothprepared visible world geometry plus all4rig matrices at every captured source phase; greeting left hand intentionally free')
    guard()


def guard():
    checks = original_guard(); g = m.RENDER_GUARDS
    if g and 'cape_review' in g:
        phase = float(bpy.context.scene.frame_current_final); spec = g['cape_spec']
        c.require(phase.is_integer() and int(phase) in g['phase_hashes'], 'Unplanned greeting capture phase')
        for name, action in spec['expected_actions'].items():
            ob = bpy.data.objects[name]; actual = ob.animation_data.action if ob.animation_data else None
            slot = getattr(ob.animation_data,'action_slot',None) if ob.animation_data else None
            c.require((actual.name if actual else None) == action
                      and (slot.identifier if slot else None) == spec['expected_action_slots'][name],
                      'Greeting active action/slot changed')
        actual = g['actor_hash'](g['actor_phases']['visible'],g['actor_phases']['rigs'])
        c.require(actual == g['phase_hashes'][int(phase)], 'Actual greeting geometry/rig pose differs from original source phase')
        visible = sorted(ob.name for ob in bpy.data.objects if ob.type == 'MESH' and not ob.hide_render)
        c.require(visible == sorted(g['actor_phases']['visible']+[spec['cape_object']]),
                  'Full42 current equipped surfaces must remain present')
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); er = g['rig'].evaluated_get(dg)
        mount = np.asarray((er.matrix_world@er.pose.bones['hand_r'].matrix).inverted()@g['mace'].evaluated_get(dg).matrix_world)
        mount_error = float(np.max(abs(mount-g['right_mount'])))
        c.require(mount_error < 3e-6, 'Original supporting right-mace mount changed')
        keys = g['cape'].data.shape_keys.key_blocks
        basis = np.empty(1413*3,np.float32); keys[0].data.foreach_get('co',basis)
        coordinates = basis.astype(np.float64)
        for key in keys[1:]:
            if key.value:
                current = np.empty(1413*3,np.float32); key.data.foreach_get('co',current)
                c.require(key.relative_key.as_pointer() == keys[0].as_pointer(), 'Unreviewed non-basis raw deformation')
                coordinates += key.value*(current-basis)
        index = int(phase)-spec['source_action']['frame_start']
        error = float(np.linalg.norm(coordinates.reshape(1413,3)-g['cape_review'][index].astype(np.float32),axis=1).max())
        c.require(error < 2e-7, 'Actual replay mix differs from fresh unfiltered raw phase')
        checks.update(cape_raw_phase=phase, cape_raw_value_mix_max_error_m=error, visible_equipped_surfaces=42,
                      cape_real_physics_replayed=True, actual_actor_phase_hash_matches=True,
                      actual_actor_phase_hash=actual, right_mace_mount_error=mount_error)
    return checks


m.initialize_render_guards = initialize
m.guard_render_state = guard
if __name__ == '__main__': m.main()
