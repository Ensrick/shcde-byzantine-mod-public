"""Reopen and verify the changed crown and preserved approved appearance."""
import json
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import sha, skull_fit, crown_skin_pairs
import beard_variant
import b1_common as b1
import render_sprites as rs
import profile as crown

HERE = Path(__file__).resolve().parent
manifest = json.loads((HERE/'manifest.json').read_text())
assert sha(Path(bpy.data.filepath)) == manifest['candidate_sha256']
assert sha(Path(manifest['source'])) == manifest['source_sha256']
obj = bpy.data.objects[crown.OBJECT]
protected = [o for o in bpy.data.objects if o != obj]
assert beard_variant.protected_digest(protected) == manifest['helmet_shape']['protected_other_objects_sha256']
fit = skull_fit(obj, manifest['helmet_shape']['recipe'])
assert abs(fit['ellipse_profile_margin_mm_min']-manifest['helmet_shape']['skull_fit']['ellipse_profile_margin_mm_min']) < .001
ctx = b1.Ctx()
checks = []
for action in ('Hoplite_Run_Phases', 'Hoplite_Run_X'):
    poses, _, _ = rs.load_block({'blocks': {'clip': {'source': 'run_candidate/round2/run.json', 'action': action}}}, 'clip')
    for phase, pose in poses.items():
        b1.apply_pose(ctx, pose)
        pairs = b1.ac.overlap_pairs(obj, bpy.data.objects[beard_variant.OBJECT])
        surface_pairs = crown_skin_pairs(obj, return_pairs=True)
        visible_pairs = crown_skin_pairs(obj, full=False, return_pairs=True)
        new_pairs = [p for p in surface_pairs if p not in manifest['helmet_shape']['baseline_crown_skin_pairs']]
        new_visible = [p for p in visible_pairs if p not in manifest['helmet_shape']['baseline_visible_crown_skin_pairs']]
        assert pairs == 0
        assert not new_pairs and not new_visible
        checks.append({'action': action, 'phase': phase, 'beard_helmet_pairs': pairs,
                       'crown_skin_pairs': len(surface_pairs), 'visible_crown_skin_pairs': len(visible_pairs),
                       'new_crown_skin_pairs': len(new_pairs), 'new_visible_crown_skin_pairs': len(new_visible)})
assert len(checks) == 32
report = {'candidate_sha256': manifest['candidate_sha256'], 'reopened': True,
          'other_objects_mesh_pose_material_bindings_preserved': True,
          'skull_fit': fit, 'run_checks': checks, 'status': 'helmet appearance awaits author verdict'}
report['surface_coverage'] = manifest['helmet_shape']['surface_coverage']
(HERE/'audit.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('## audit crown fit', round(fit['ellipse_profile_margin_mm_min'], 2), 'mm;', len(checks), 'run samples', flush=True)
