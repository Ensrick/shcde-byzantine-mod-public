"""Validate the reopened candidate, its original scene and sampled head fit."""
import hashlib
import json
import sys
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / n) for n in ('actions', 'gear', 'sprites')]
import beard_variant as variant
import b1_common as b1
import b2_common as b2
import b3_common
import render_sprites as rs

manifest = json.loads((HERE / 'manifest.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == manifest['candidate_sha256']
assert hashlib.sha256(b2.BASE.read_bytes()).hexdigest() == manifest['base_sha256']
beard = bpy.data.objects[variant.OBJECT]
baseline = [o for o in bpy.data.objects if o != beard]
assert variant.protected_digest(baseline) == manifest['protected_scene_sha256']
assert beard.parent == bpy.data.objects['Shared_Humanoid_CC0_Rig']
assert len(beard.data.vertices) == 596
assert len(beard.vertex_groups) == 1 and beard.vertex_groups[0].name == 'Head'
assert all(len(v.groups) == 1 and v.groups[0].weight == 1 for v in beard.data.vertices)
assert beard.modifiers[0].object == beard.parent
assert len(beard.data.uv_layers) > 0
ctx = b1.Ctx()
poses = {}
for action in ('Hoplite_Run_Phases', 'Hoplite_Run_X'):
    selected, _, _ = rs.load_block({'blocks': {'clip': {'source': 'run_candidate/round2/run.json', 'action': action}}}, 'clip')
    poses.update({f'{action}:{phase}': pose for phase, pose in selected.items()})
assert len(poses) == 32
checks = []
for phase, pose in poses.items():
    b1.apply_pose(ctx, pose)
    row = {'sample': phase,
           'helmet_pairs': b1.ac.overlap_pairs(beard, bpy.data.objects['Byzantine_Fitted_Helmet']),
           'gorget_pairs': b1.ac.overlap_pairs(beard, bpy.data.objects['Byzantine_Mail_Gorget'])}
    assert row['helmet_pairs'] == row['gorget_pairs'] == 0, row
    checks.append(row)
report = {'reopened_candidate_sha256': manifest['candidate_sha256'],
          'source_scene_unchanged': True, 'original_objects_pose_mesh_and_material_bindings_preserved': True,
          'all_beard_vertices_follow_head': True, 'uv_layers': len(beard.data.uv_layers),
          'run_sample_checks': checks, 'coverage': manifest['coverage'],
          'status': 'numerical candidate audit; author appearance review pending'}
(HERE / 'audit.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('## audit', len(checks), 'saved run poses; zero helmet/gorget crossings', flush=True)
