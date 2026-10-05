"""Separate protected assets, core motion checks and explicit outfit limitations."""
from pathlib import Path
import json,hashlib
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((ROOT/'authoring_report.json').read_text());r=json.loads((ROOT/'appearance_preservation.json').read_text());v=json.loads((ROOT/'verification.json').read_text())
assert sha(m['candidate'])==m['candidate_sha256']==v['candidate_sha256']
assert r['input_files_unchanged'] and r['summary']['coverage_complete'] and not r['summary']['differences_truncated']
assert not any(r['unsupported_features'].values())
for category in ('meshes','materials','images','rig'):assert r['category_hashes'][category]['source']==r['category_hashes'][category]['candidate'],category
# The shared comparator correctly records these as hierarchy/pose differences.
# Keep its raw failed report. These two objects are explicitly allowed to move
# in this attack; no other property, object, geometry or material is exempted.
allowed={'/object_hierarchy/'+name+suffix for name in ('Lord_Drawn_Spathion','Lord_R43_Settled_Cape') for suffix in ('/rotation_mode','/static_transforms/location','/static_transforms/rotation_quaternion','/static_transforms/scale','/static_transforms/rotation_euler/0','/static_transforms/rotation_euler/1','/static_transforms/rotation_euler/2')}
assert len(r['differences'])==14 and {d['path'] for d in r['differences']}==allowed
for d in r['differences']:
 if d['path'].endswith('/rotation_mode'):assert (d['source'],d['candidate'])==('XYZ','QUATERNION')
 if d['path'].endswith(('/location','/rotation_quaternion','/scale')):assert d['candidate']=={'animated':True}
asset=dict(candidate_sha256=m['candidate_sha256'],protected_assets_passed=True,mesh_count=84,bone_count=83,raw_report_sha256=sha(ROOT/'appearance_preservation.json'),authorized_differences=r['differences'],scope='Exact mesh/UV/weight/material/image/rest hashes preserved. Only the permitted weapon/cape object transform animation and quaternion mode differ; shared raw report retained unchanged. Original native controls/actions/fists checked independently.')
(ROOT/'preservation_scope.json').write_text(json.dumps(asset,indent=2))
core=[dict(frame=x['frame'],failures=[p for p in x['failures'] if p!='Skirt intersects trousers']) for x in v['failures']];core=[x for x in core if x['failures']]
assert not core,core[:5]
assert v['original_actions_preserved'] and v['sample_count']==865
report=dict(candidate_sha256=m['candidate_sha256'],complete_action=True,core_pose_checks_passed=True,core_checked_samples=865,protected_assets_passed=True,aggregate_outfit_checks_passed=v['passed_measured_subset'],outfit_findings=v['failures'],author_approval=False,scope=v['scope'],known_limitations=['Two rear-waist skirt triangles (712/713, measured centroids around upper waist) touch the trouser seat in 73 sampled integer poses. Hanging plate/leg clipping was not found in the integer diagnostic; the aggregate outfit audit remains failed, not silently waived.','The preserved settled cape follows the chest rigidly; no new cloth simulation.','Complete fixed-camera visual review and author review remain separate requirements.'])
(ROOT/'review_readiness.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:report[k] for k in ('complete_action','core_pose_checks_passed','core_checked_samples','protected_assets_passed','aggregate_outfit_checks_passed','author_approval')}))
