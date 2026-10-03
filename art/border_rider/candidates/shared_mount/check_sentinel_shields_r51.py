"""Fresh-reopen static preservation and team-mask inventory for R51 candidates."""
import sys, json, hashlib
from pathlib import Path
import bpy
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sentinel_shields_r51 as build
import team_cloth_r29, idle_padded_r6

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def snapshot():
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    return {
        'meshes': {o.name: team_cloth_r29.geometry_digest(o) for o in bpy.data.objects if o.type == 'MESH'},
        'materials': {m.name: idle_padded_r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree},
        'rigs': {o.name: digest([(b.name, list(map(list, b.matrix_basis))) for b in o.pose.bones])
                 for o in bpy.data.objects if o.type == 'ARMATURE'},
        'actions': {a.name: digest([(f.data_path, f.array_index,
                    [(list(p.co), list(p.handle_left), list(p.handle_right), p.interpolation) for p in f.keyframe_points])
                    for f in a.fcurves]) for a in bpy.data.actions},
        'attachments': {o.name: digest([o.parent.name if o.parent else None, o.parent_type, o.parent_bone,
                         list(map(list, o.matrix_basis)), list(map(list, o.matrix_parent_inverse))])
                        for o in bpy.data.objects if o.type in ('MESH', 'ARMATURE')},
    }

def main():
    receipt = json.loads((build.OUT / 'receipt.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=receipt['source'])
    source = snapshot()
    checks = []
    for row in receipt['patterns']:
        path = Path(row['candidate'])
        assert build.sha(path) == row['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(path))
        actual = snapshot()
        for kind, entries in source.items():
            for name, expected in entries.items():
                assert actual[kind][name] == expected, (row['key'], kind, name)
        root = bpy.data.objects['BR_Sentinel_Shield_' + row['key']]
        assert root.parent_type == 'BONE' and root.parent_bone == 'lowerarm_l'
        assert len(root.children) == 3
        board = next(o for o in root.children if 'VikingShieldWood_' in o.name)
        patterns = [m for m in board.data.materials if m and m.get('sentinel_pattern') == row['key']]
        assert len(patterns) == 1
        mat = patterns[0]
        rgb = tuple(mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value)[:3]
        assert max(abs(a - b * .67) for a, b in zip(rgb, build.RED)) < 1e-6
        masks = [n.name for n in mat.node_tree.nodes if n.name.startswith('Sprite_Team_Mask_')]
        assert len(masks) == 1 and board.data.attributes.get('sprite_team')
        faces = [p.index for p in board.data.polygons if board.data.materials[p.material_index] == mat]
        assert len(faces) == 178
        assert any(n.type == 'TEX_IMAGE' and n.image and n.image.packed_file for n in mat.node_tree.nodes)
        assert bpy.data.objects['BR_Chi_Rho_Shield_Arm'].hide_render
        assert bpy.data.objects['BR_Chi_Rho_Shield_Saddle'].hide_render
        row_check = {'key': row['key'], 'protected_counts': {k: len(v) for k, v in source.items()},
            'native_attachment': {'parent': root.parent.name, 'bone': root.parent_bone},
            'team_region': {'object': board.name, 'material': mat.name, 'expected_faces': len(faces),
                            'pixel_mask_node': masks[0]},
            'source_actions_geometry_materials_pose_mounts_unchanged': True,
            'fixed_pattern_and_team_mask_packed': True}
        checks.append(row_check)
        print('## R51 reopened shield', row['key'], flush=True)
    (build.OUT / 'saved_checks.json').write_text(json.dumps({'checks': checks,
        'coverage': 'Fresh saved frame-1 mesh/UV/weight/material/rig-pose/action-key/attachment comparisons; '
                    'three-part bone mounting, packed pattern and explicit 178-face team region. '
                    'No full-motion collision audit or runtime checks.'}, indent=2), encoding='utf-8')

if __name__ == '__main__': main()
