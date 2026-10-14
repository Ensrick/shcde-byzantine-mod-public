"""Narrow V2 derivative adds all-phase critical hand/mace/head/body observation.

Original frozen V2 files remain untouched. No native launch, model edits or
new collision proxy. Helpers operate only on original evaluated geometry.
"""
from pathlib import Path
import json,hashlib,ast
OWN=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
old=json.loads((OWN/'DEATH_BUILD_V2_FREEZE.json').read_text(encoding='utf-8'))
for p,h in old['dependencies'].items():assert sha(p)==h,('Immutable V2 changed',p)
builder=(OWN/'build_death_v2.py').read_text(encoding='utf-8').replace('DEATH_BUILD_V2_FREEZE.json','DEATH_BUILD_V3_FREEZE.json').replace('Floor_V2','Floor_V3').replace('CURRENT DEATH V2','CURRENT DEATH V3')
builder=builder.replace('from retime_body_v2 import verify_and_retime, capture, curves','from retime_body_v2 import verify_and_retime, capture, curves\nfrom critical_surfaces_v3 import CriticalSurfaces, regression as critical_regression')
builder=builder.replace("source_roles={o['name']:o for o in typed['objects']}","source_roles={o['name']:o for o in typed['objects']}\nwrite(OUT/'CRITICAL_NATIVE_REGRESSION.json',critical_regression())\ncritical_checker=CriticalSurfaces(bpy.data.objects['Lord_R30_Original_Closed_Hands'],typed['objects'])")
needle="    require('Lord_Mace' in surfaces and len(surfaces)>20,'Required actual physical actor role-set absent')"
replacement=needle+"\n    critical=critical_checker.observe(surfaces,t)\n    checkpoint('CRITICAL_PHASES.jsonl',critical)"
assert needle in builder;builder=builder.replace(needle,replacement)
needle="    checkpoint('PRE_KEY_PHASES.jsonl',row);rows.append(row)"
replacement="    row['actual_all_phase_critical_surfaces']=critical\n"+needle+"\n    require(not critical['critical_crossings'] and not critical['containment_failures'],'Actual hand/full mace through current head/body '+str((t,critical['critical_crossings'],critical['containment_failures'])))"
assert needle in builder;builder=builder.replace(needle,replacement)
builder=builder.replace("original_complete_canonical_signature_passed=True,unchanged_body_curves=793", "original_complete_canonical_signature_passed=True,actual_all_phase_critical_surface_checks=649,critical_containment_unsupported_phase_count=sum(bool(r['actual_all_phase_critical_surfaces']['containment_unsupported']) for r in rows),critical_geometry_not_silently_treated_as_cleared=True,unchanged_body_curves=793")
builder=builder.replace("'No fresh death cloak/cache/render/game export/install/author acceptance.'", "'Closed-volume containment is supported only where the actual original surfaces prove closed/oriented; any unsupported overlapping volumes remain explicit unresolved scope, not safety clearance.','No fresh death cloak/cache/render/game export/install/author acceptance.'")
audit=(OWN/'audit_death_v2.py').read_text(encoding='utf-8').replace('DEATH_BUILD_V2_FREEZE.json','DEATH_BUILD_V3_FREEZE.json').replace('SAVED V2','SAVED V3')
audit=audit.replace('from build_v3 import constraint_seal','from build_v3 import constraint_seal\nfrom critical_surfaces_v3 import CriticalSurfaces, regression as critical_regression')
needle="roles={o['name']:o for o in typed['objects']}"
assert needle in audit;audit=audit.replace(needle,needle+"\nwrite(OUT/'CRITICAL_NATIVE_REGRESSION.json',critical_regression())\ncritical_checker=CriticalSurfaces(bpy.data.objects['Lord_R30_Original_Closed_Hands'],typed['objects'])")
needle="        require('Lord_Mace' in surfaces and len(surfaces)>20,'Saved required physical actor role-set missing')"
assert needle in audit;audit=audit.replace(needle,needle+"\n        critical=critical_checker.observe(surfaces,t);checkpoint('CRITICAL_PHASES.jsonl',critical)")
needle="        checkpoint('SAVED_PHASES.jsonl',row);rows.append(row);require(not bad,'Saved actual floor failure '+str((t,bad)))"
assert needle in audit;audit=audit.replace(needle,"        row['actual_all_phase_critical_surfaces']=critical\n"+needle+"\n        require(not critical['critical_crossings'] and not critical['containment_failures'],'Saved actual hand/full mace through head/body '+str((t,critical['critical_crossings'],critical['containment_failures'])))")
audit=audit.replace("original_complete188action103mesh71material4rig_signature_exact=True,new_action_hashes=new_hashes", "original_complete188action103mesh71material4rig_signature_exact=True,actual_all_phase_critical_surface_checks=649,critical_containment_unsupported_phase_count=sum(bool(r['actual_all_phase_critical_surfaces']['containment_unsupported']) for r in rows),critical_geometry_not_silently_treated_as_cleared=True,new_action_hashes=new_hashes")
audit=audit.replace("'No fresh cape, render, source overwrite, deployment or author approval.'", "'Actual open/nonmanifold/ambiguous volume containment remains explicitly unsupported, never an implicit critical safety pass.','No fresh cape, render, source overwrite, deployment or author approval.'")
audit=audit.replace("status='PASS actual saved649pose/current model/clock/guards/grip/floor/corpse replay; contact classification/cape/visual author approval pending'", "status=('UNACCEPTED actual saved649pose/model/clock/guards/grip/floor/corpse replay; overlapping critical volume containment unsupported' if any(r['actual_all_phase_critical_surfaces']['containment_unsupported'] for r in rows) else 'PASS actual saved649pose/model/clock/guards/grip/floor/supported critical surface/corpse replay; armor contact classification/cape/visual author approval pending')")
runner=(OWN/'dispatch_death_v2.py').read_text(encoding='utf-8').replace('DEATH_BUILD_V2_FREEZE.json','DEATH_BUILD_V3_FREEZE.json').replace('build_death_v2.py','build_death_v3.py').replace('audit_death_v2.py','audit_death_v3.py')
for filename,text in [('build_death_v3.py',builder),('audit_death_v3.py',audit),('dispatch_death_v3.py',runner)]:
    p=OWN/filename;assert not p.exists(),'New derivative filename required';ast.parse(text);p.write_text(text,encoding='utf-8')
print('Prepared narrow V3 scripts only; helper review and input freeze still required')
