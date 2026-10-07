"""Reopen R123 and independently compare original model data to protected R46.

Re-run existing native arm and action-specific checks from the saved scene.
This is sampled preservation/contact evidence, not author visual approval.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_deep_windup_r123 as action
import team_cloth_r29 as geometry
import idle_padded_r6 as materials


def inventory():
    meshes = {
        obj.name: {
            'geometry': geometry.geometry_digest(obj),
            'slots': [slot.material.name if slot.material else None
                      for slot in obj.material_slots],
            'polygon_slots': [poly.material_index for poly in obj.data.polygons],
        }
        for obj in bpy.data.objects if obj.type == 'MESH'
    }
    # Blender drops zero-user donor datablocks on save. Protect all used/fake-user
    # networks; mesh-slot equality above independently protects every assigned one.
    shaders = {mat.name: materials.material_signature(mat)
               for mat in bpy.data.materials
               if mat.use_nodes and mat.node_tree and mat.users > 0}
    return meshes, shaders


def main():
    out = action.OUT
    receipt = json.loads((out / 'build_receipt.json').read_text(encoding='utf-8'))
    if 'sampled_proof' in receipt:
        proof = action.base.REPO / receipt['sampled_proof']
        assert action.base.sha(proof) == receipt['sampled_proof_sha256'], 'Sampled proof drift'
        details = json.loads(proof.read_text(encoding='utf-8'))
        receipt['baseline_samples'] = details['baseline_samples']
    candidate = (action.base.REPO / receipt['candidate_scene']).resolve()
    source = (action.base.REPO / receipt['source_scene']).resolve()
    assert action.base.sha(candidate) == receipt['candidate_sha256']
    assert action.base.sha(source) == receipt['source_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source))
    original_meshes, original_materials = inventory()
    unused_source_materials = {mat.name: mat.users for mat in bpy.data.materials
                               if mat.users == 0}
    assert original_meshes and original_materials, 'Empty preservation inventory'
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    current_meshes, current_materials = inventory()
    assert current_meshes == original_meshes, 'Mesh, UV, weight or material-slot drift'
    if current_materials != original_materials:
        difference = {
            'missing': sorted(set(original_materials) - set(current_materials)),
            'added': sorted(set(current_materials) - set(original_materials)),
            'changed': [name for name in original_materials
                        if name in current_materials
                        and original_materials[name] != current_materials[name]],
        }
        (out / '_work/material_audit_difference.json').write_text(
            json.dumps(difference, indent=2), encoding='utf-8')
        print('## R123 material difference', json.dumps(difference), flush=True)
    assert current_materials == original_materials, 'Source material network drift'
    rig = bpy.data.objects[action.base.br.RIG]
    assert rig.animation_data.action.name == receipt['action']
    setup = json.loads((action.build.OUT / 'rig_checks.json').read_text(encoding='utf-8'))
    body = action.r.r.Body(rig)
    from mathutils import Vector
    body.right_local = Vector(receipt['body_right_local'])
    body.forward_local = Vector(receipt['body_forward_local'])
    action.r.r.previous.FRAMES=action.r.FRAMES
    checks = action.r.r.previous.check_action(
        setup, rig, Matrix(receipt['socket_hand_local']),
        Matrix(receipt['shield_forearm_local']), Matrix(receipt['spear_hand_local']))
    directional = action.actual_checks(
        receipt, setup, rig, body, receipt['baseline_samples'])
    result = {
        'candidate': str(candidate.relative_to(action.base.REPO)).replace('\\', '/'),
        'candidate_sha256': receipt['candidate_sha256'],
        'source_sha256': receipt['source_sha256'],
        'original_meshes_preserved': len(original_meshes),
        'original_material_networks_preserved': len(original_materials),
        'excluded_zero_user_donor_materials': unused_source_materials,
        'native_half_frame_samples': len(checks['samples']),
        'direction_half_frame_samples': len(directional['samples']),
        'max_joint_rotation_speed_deg_s': checks['max_joint_rotation_speed_deg_s'],
        'loop_closure_deg': checks['loop_closure_deg'],
        'max_fist_error_m': max(row['fist_error_m'] for row in checks['samples']),
        'max_prop_matrix_error': max(row['prop_matrix_error'] for row in checks['samples']),
        'direction_summary': {k: v for k, v in directional.items() if k != 'samples'},
        'verifier_sha256': action.base.sha(Path(__file__)),
        'sampled_proof_sha256': receipt.get('sampled_proof_sha256'),
        'review_state': 'PROPOSED', 'author_review': 'pending', 'installed': False,
    }
    (out / 'saved_motion_audit.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('## R123 saved motion audit', json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
