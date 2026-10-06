"""R23 copy (lord-attack-r23) of the R22 script; R22 header follows.
R22 copy of preserve_r21.py (Claude 2026-10-05): ROOT is lord-attack-r23. Rig constraints are not in the
snapshot; the approved wrist widening is verified separately by audit_r22.py (adopt_widened_wrists)."""
import bpy,json,sys,hashlib
from pathlib import Path
P=Path(__file__).parent;ROOT=Path('D:/CodexArtBackups/lord-attack-r23');sys.path[:0]=[str(P.parents[2]/'reference_workflow/checks'),str(P.parents[2]/'tools')]
import compare_preservation as cp,anim_cookbook as ac
meta=json.loads((ROOT/'authoring_report.json').read_text());mode=sys.argv[-1]
info=meta if mode=='motion' else json.loads((ROOT/mode/'cloth_report.json').read_text())
def actions():return {a.name:cp.digest([(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(a).fcurves]) for a in bpy.data.actions}
bpy.ops.wm.open_mainfile(filepath=meta['source']);A,ua=cp.snapshot('Shared_Humanoid_CC0_Rig');aa=actions();bpy.ops.wm.open_mainfile(filepath=info['candidate']);B,ub=cp.snapshot('Shared_Humanoid_CC0_Rig');bb=actions()
checks={};changed={};authorized_replacement=[]
for cat in ['meshes','images','materials','object_hierarchy']:
 changed[cat]=[n for n,h in A[cat].items() if n not in B[cat] or cp.digest(h)!=cp.digest(B[cat][n])];checks[cat]=not changed[cat]
 if cat=='object_hierarchy' and changed[cat]==['Lord_R43_Settled_Cape']:
  diff,count=cp.field_differences(A[cat]['Lord_R43_Settled_Cape'],B[cat]['Lord_R43_Settled_Cape']);assert count==len(diff) and all(r['path'].startswith('/static_transforms/') for r in diff),diff
  authorized_replacement=diff;checks[cat]=True
checks['rig']=cp.digest(A['rig'])==cp.digest(B['rig']);changed['actions']=[n for n,h in aa.items() if bb.get(n)!=h];checks['all_source_actions']=not changed['actions']
report=dict(candidate=info['candidate'],candidate_sha256=info['candidate_sha256'],checks=checks,changed=changed,authorized_hidden_old_cape_action_replacement=authorized_replacement,source_action_count=len(aa),original_mesh_count=len(A['meshes']),original_material_count=len(A['materials']),additional_objects=sorted(set(B['object_hierarchy'])-set(A['object_hierarchy'])),scope='Semantic geometry/UV/weights, shader graphs/packed images, rest rig/object hierarchy and all original actions. Deliberate old-cape action removal changes its animated/static transform comparison category; recorded explicitly. Visibility/hidden physics changes and new solver/collision/bake objects are separately scoped.',unsupported_source=ua,unsupported_candidate=ub,passed=all(checks.values()))
(Path(info['candidate']).parent/'preservation.json').write_text(json.dumps(report,indent=2));assert report['passed'],changed;print('## R21 source assets preserved',checks,flush=True)
