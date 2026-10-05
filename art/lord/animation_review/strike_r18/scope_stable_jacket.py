"""Verify the explicit garment-only scope; keep the raw full comparison."""
import bpy,json,sys,hashlib
from pathlib import Path
F=Path(__file__).resolve();ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19')
sys.path.insert(0,str(F.parents[3]/'reference_workflow/checks'))
import compare_preservation as cp
m=json.loads((ROOT/'jacket_fix.json').read_text());raw=json.loads((ROOT/'appearance_preservation.json').read_text())
assert raw['input_files_unchanged'] and raw['summary']['coverage_complete']
assert not any(raw['unsupported_features'].values())
for c in ('materials','images','rig'):assert raw['category_hashes'][c]['source']==raw['category_hashes'][c]['candidate'],c
bpy.ops.wm.open_mainfile(filepath=m['source']);A,_=cp.snapshot('Shared_Humanoid_CC0_Rig')
bpy.ops.wm.open_mainfile(filepath=m['candidate']);B,_=cp.snapshot('Shared_Humanoid_CC0_Rig')
assert set(A['meshes'])==set(B['meshes'])
unaffected={n:cp.digest(A['meshes'][n]) for n in A['meshes'] if n!='Male_Peasant_Body'}
assert unaffected=={n:cp.digest(B['meshes'][n]) for n in B['meshes'] if n!='Male_Peasant_Body'}
hierarchy,count=cp.field_differences(A['object_hierarchy'],B['object_hierarchy'])
assert count==len(hierarchy) and count==1,hierarchy
assert hierarchy[0]['path']=='/Male_Peasant_Body/data',hierarchy
report=dict(candidate_sha256=m['candidate_sha256'],materials_images_rest_rig_unchanged=True,other_meshes_preserved=len(unaffected),
            hierarchy_differences=hierarchy,authorized_mesh_replacement='Male_Peasant_Body only',raw_difference_count=raw['summary']['difference_count'],raw_comparator_passed=False,
            scope='Raw comparator retained. All 83 other semantic mesh records plus materials/images/rest rig hash equal; sole object hierarchy difference is derived body mesh datablock name. Derived garment shape/weights checked by reopened audit.',author_approval=False)
(ROOT/'preservation_scope.json').write_text(json.dumps(report,indent=2));print('## stable jacket scope verified',report['other_meshes_preserved'],flush=True)
