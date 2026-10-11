"""Verify completed PNG evidence and probe scoped cleanup after the v1 failure."""
from pathlib import Path
import json, sys, bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'design_r93'), str(HERE.parent/'design_r89')]
import fit, preservation
import render_bow_scope

source = json.loads((HERE/'scene_receipt.json').read_text())
progress = json.loads((HERE/'render_progress.json').read_text())
assert not (HERE/'render_receipt.json').exists()
assert source['scene_sha256'] == progress['scene_sha256'] == fit.g.sha(source['scene'])
assert fit.g.sha(source['source_scene']) == source['source_sha256']
rows = progress['images']
expected = {(key, view) for key in source['registry'] for view in ['mounted','upper','native_density']}
expected |= {(key, view) for key in ['ruddy_gold','ruddy_silver'] for view in ['front','side','back']}
assert len(rows) == 36 and {(r['key'], r['view']) for r in rows} == expected
for row in rows:
    assert fit.g.sha(row['path']) == row['sha256']
    image = bpy.data.images.load(row['path'], check_existing=False)
    assert tuple(image.size) == (row['pixels'], row['pixels'])
    assert len(image.pixels) == row['pixels']*row['pixels']*4 and image.has_data
    bpy.data.images.remove(image)

bpy.ops.wm.open_mainfile(filepath=source['scene'])
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
before = preservation.snapshot()
sys.path.insert(0, str(fit.old.R/'art/shared_gear/recurve_bow'))
import recurve_bow as bow
bow_source = json.loads((HERE.parent/'design_r74/saber_render_bow_checks.json').read_text())
assert fit.g.sha(bow.MODEL_BLEND) == bow_source['private_bow_source_sha256']
assert fit.g.sha(bow.MODEL_DATA) == bow_source['private_bow_data_sha256']
obj = bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow']
baseline = render_bow_scope.begin(obj)
bow.use_model(obj, 'bow', 'cavalry')
assert obj.data != baseline[0]
assert render_bow_scope.restore(obj, baseline, bow)
bpy.context.view_layer.update()
assert preservation.snapshot() == before, 'Scoped bow swap/cleanup altered protected source data'
assert fit.g.sha(source['scene']) == source['scene_sha256']
assert fit.g.sha(source['source_scene']) == source['source_sha256']

recovery = dict(original_job='logs/actual_saved_palette_proofs_v1.log',
    original_script='failure/render_v1.py', original_script_sha256=fit.g.sha(HERE/'failure/render_v1.py'),
    failure='All 36 renders completed; global gear_model cleanup misidentified inherited Cataphract_Helmet as a bow import and exited before receipt.',
    original_process_saved_nothing=True, completed_image_sha_and_decode_verified=36,
    first_recovery_dependency_failure='logs/scoped_bow_cleanup_recovery_v1.err: Blender has no PIL; failed before opening source. Recovery now uses Blender image decoding.',
    second_recovery_path_failure='logs/scoped_bow_cleanup_recovery_v2.err: local helper directory missing from sys.path; failed before opening source. Recovery now includes HERE explicitly.',
    corrected_scoped_bow_swap_cleanup_probe=True, full_loaded_preservation_snapshot_exact=True,
    source_and_native_disk_hashes_exact=True, rerendered=False,
    note='Failed job remains recorded. Final evidence adopts its completed PNGs after exact hash/decode checks; corrected cleanup is verified in a separate unsaved process.')
(HERE/'render_recovery_receipt.json').write_text(json.dumps(recovery, indent=2))
(HERE/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=source['scene_sha256'], images=rows,
    lighting='Production hoplite-b, Cycles CPU16, original Standard color management, one worker.',
    framing='Actual face-bearing evaluated points, fixed cameras across all finish/trim pairs, 8% framing margin.',
    render_only_bow=dict(source_sha256=bow_source['private_bow_source_sha256'], data_sha256=bow_source['private_bow_data_sha256'],
        policy='Detailed bow was render-only; failed render process exited without saving. Separate corrected cleanup probe restores original bow and removes only imported datablocks, with exact loaded snapshot.'),
    recovery_receipt='render_recovery_receipt.json',
    scope='Static five finishes x two trims on accepted R93 anatomy; geometry, pose, cloth tint and source worn maps preserved. Other team/horse/loadout/motion/export/game coverage pending.',
    author_review='pending', installed=False), indent=2))
print('## R94 adopted36 completed PNGs; scoped bow cleanup verified; native/source exact; failed job preserved', flush=True)
