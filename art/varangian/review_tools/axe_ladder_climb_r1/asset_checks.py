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
    def freeze(action):
        return [(fc.data_path,fc.array_index,fc.extrapolation,
                 [(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type,k.easing,k.back,k.amplitude,k.period) for k in fc.keyframe_points]) for fc in p.action_curves(action)]
    # Native RED: two generators are unequal even for the exact same action.
    # Eager immutable payloads compare equal before opening the next scene.
    active=bpy.data.objects['Shared_Humanoid_CC0_Rig'].animation_data.action
    assert p.action_curves(active)!=p.action_curves(active)
    assert freeze(active)==freeze(active)
    curves={a.name:freeze(a) for a in bpy.data.actions}
    return snap,unsupported,curves
a,au,ac=capture(SOURCE);b,bu,bc=capture(x['candidate'])
restored=json.loads((S/'hand_restore.json').read_text())
arms=bpy.data.objects['Male_Peasant_Arms'];mask_index=arms.vertex_groups['Varangian_Armour_Shown'].index
mask=[sum(g.weight for g in v.groups if g.group==mask_index) for v in arms.data.vertices]
assert mask==restored['mask_weights']
# The sole mesh-weight amendment is the approved complete hand visibility mask.
for snap in [a,b]:
    mesh=snap['meshes']['Male_Peasant_Arms'];idx=next(q[0] for q in mesh['vertex_groups'] if q[1]=='Varangian_Armour_Shown')
    mesh['weights']=[[g for g in row if g[0]!=idx] for row in mesh['weights']]
new_meshes=sorted(set(b['meshes'])-set(a['meshes']))
assert new_meshes==['Varangian climbing axe leather belt loop']
for n in new_meshes:del b['meshes'][n]
categories=['meshes','materials','images','rig']
differences={n:p.field_differences(a[n],b[n]) for n in categories}
actions_equal=all(n in bc and bc[n]==v for n,v in ac.items())
record('asset_checks.json',dict(candidate_sha256=x['candidate_sha256'],source_sha256=SOURCE_SHA,
    checked_categories=categories,new_meshes=new_meshes,original_meshes=len(a['meshes']),original_materials=len(a['materials']),original_images=len(a['images']),
    differences=differences,original_actions=len(ac),original_actions_exact=actions_equal,missing_original_actions=sorted(set(ac)-set(bc)),changed_original_actions=[n for n in ac if n in bc and ac[n]!=bc[n]],new_actions=sorted(set(bc)-set(ac)),generator_comparison_regression='Native generator inequality reproduced; eager same-action snapshots identical',approved_visibility_mask_vertices_changed=restored['changed_mask_vertices'],normal_visibility_mask_exact=True,
    source_unsupported=au,candidate_unsupported=bu,
    geometry_material_rest_actions_preserved=all(v[1]==0 for v in differences.values()) and actions_equal,
    limits=['Semantic snapshot excludes modifiers/arbitrary attributes and constraint graphs; evaluated body/cloak/gear preservation checked separately.',
            'Unpacked/generated petal pixels not hashed by shared snapshot, explicitly listed; production appearance must be visually inspected.',
            'Axe parent/transform, sword/scabbard visibility and new loop are intentional; object hierarchy category not compared wholesale.']))
assert all(v[1]==0 for v in differences.values()),{n:v for n,v in differences.items() if v[1]}
assert actions_equal
print('ORIGINAL_ASSETS_ACTIONS_PRESERVED',len(a['meshes']),len(ac),flush=True)
