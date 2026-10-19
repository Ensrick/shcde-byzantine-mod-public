"""Semantic original-asset and exact action-curve comparison, with coverage limits."""
import bpy,sys,json,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
spec=importlib.util.spec_from_file_location('preservation',R/'art/reference_workflow/checks/compare_preservation.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
x=json.loads((S/'manifest.json').read_text());assert sha(SOURCE)==SOURCE_SHA and sha(x['candidate'])==x['candidate_sha256']
def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    snap,unsupported=p.snapshot('Shared_Humanoid_CC0_Rig')
    curves={a.name:p.action_curves(a) for a in bpy.data.actions}
    return snap,unsupported,curves
a,au,ac=capture(SOURCE);b,bu,bc=capture(x['candidate'])
new_meshes=sorted(set(b['meshes'])-set(a['meshes']))
assert new_meshes==['Varangian climbing axe leather belt loop']
for n in new_meshes:del b['meshes'][n]
categories=['meshes','materials','images','rig']
differences={n:p.field_differences(a[n],b[n]) for n in categories}
actions_equal=ac==bc
record('asset_checks.json',dict(candidate_sha256=x['candidate_sha256'],source_sha256=SOURCE_SHA,
    checked_categories=categories,new_meshes=new_meshes,original_meshes=len(a['meshes']),original_materials=len(a['materials']),original_images=len(a['images']),
    differences=differences,original_actions=len(ac),actions_exact=actions_equal,
    source_unsupported=au,candidate_unsupported=bu,
    geometry_material_rest_actions_preserved=all(v[1]==0 for v in differences.values()) and actions_equal,
    limits=['Semantic snapshot excludes modifiers/arbitrary attributes and constraint graphs; evaluated body/cloak/gear preservation checked separately.',
            'Unpacked/generated petal pixels not hashed by shared snapshot, explicitly listed; production appearance must be visually inspected.',
            'Axe parent/transform, sword/scabbard visibility and new loop are intentional; object hierarchy category not compared wholesale.']))
assert all(v[1]==0 for v in differences.values()),{n:v for n,v in differences.items() if v[1]}
assert actions_equal
print('ORIGINAL_ASSETS_ACTIONS_PRESERVED',len(a['meshes']),len(ac),flush=True)
