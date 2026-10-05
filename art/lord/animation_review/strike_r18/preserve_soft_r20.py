"""Full semantic appearance comparison; explicitly allow two purple colors only."""
import bpy,sys,json,hashlib
from pathlib import Path
F=Path(__file__).resolve();ROOT=Path('D:/CodexArtBackups/lord-attack-r20');sys.path.insert(0,str(F.parents[3]/'reference_workflow/checks'))
import compare_preservation as cp
m=json.loads((ROOT/'authoring_report.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['source']);A,ua=cp.snapshot('Shared_Humanoid_CC0_Rig');bpy.ops.wm.open_mainfile(filepath=m['candidate']);B,ub=cp.snapshot('Shared_Humanoid_CC0_Rig')
equal={name:cp.digest(A[name])==cp.digest(B[name]) for name in ['meshes','images','rig','object_hierarchy']};assert all(equal.values()),equal
allowed=['Lord_Imperial_Purple','Lord_Deep_Purple'];unchanged={n:cp.digest(A['materials'][n])==cp.digest(B['materials'][n]) for n in A['materials'] if n not in allowed};assert all(unchanged.values())
diff,count=cp.field_differences({n:A['materials'][n] for n in allowed},{n:B['materials'][n] for n in allowed});assert count==len(diff)
assert all('/properties/diffuse_color/' in d['path'] or '/Principled BSDF/sockets/inputs/0:Base Color/default_value/' in d['path'] for d in diff),diff
report=dict(candidate_sha256=m['candidate_sha256'],equal_categories=equal,unchanged_other_material_count=len(unchanged),authorized_color_differences=diff,unsupported_source=ua,unsupported_candidate=ub,passed=True,author_approval=False)
(ROOT/'preservation_scope.json').write_text(json.dumps(report,indent=2));print('## R20 appearance scope preserved',equal,len(unchanged),flush=True)
