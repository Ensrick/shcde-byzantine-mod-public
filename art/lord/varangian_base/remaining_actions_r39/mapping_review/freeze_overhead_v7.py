"""Freeze a diagnostic/integration package; never starts Blender."""
from pathlib import Path
import json,hashlib,ast
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
plan=WORK/'mapping_review/reachable_overhead_v7/PLAN.json';p=load(plan)
meta=WORK/'existing_actions/samples_v2/overhead.json';m=load(meta)
geo=WORK/'existing_actions/current_geometry_v1/RESULT.json';g=load(geo)
paths=[OWN/'build_overhead_v7.py',OWN/'strict_surface_contacts.py',OWN/'check_actual_rigid_v7.py',Path(__file__),
       OWN/'capsule_mesh.py',OWN/'test_capsule_mesh.py',
       REPO/'art/tools/gear_kit.py',REPO/'art/lord/varangian_base/skirt_restore_r29/model_signature.py',
       REPO/'art/lord/varangian_base/arm_reset_r26/guard.py',REPO/'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',
       meta,Path(m['source']),Path(m['samples_file']),Path(g['source']),geo,Path(g['surfaces_npz']),plan,
       plan.with_name('AXIAL_SLIDE_CONTRACT.json'),plan.with_name('EQUATIONS_READBACK.json'),plan.with_name('ACTUAL_RIGID_SURFACES.json')]
paths+=list(map(Path,p['dependencies']))
for name,expected in p['dependencies'].items():assert sha(name)==expected,('Changed planned dependency',name)
assert sha(m['source'])==m['sha256'] and sha(m['samples_file'])==m['samples_sha256']
assert sha(g['source'])==g['source_sha256'] and sha(g['surfaces_npz'])==g['surfaces_sha256']
slide=load(plan.with_name('AXIAL_SLIDE_CONTRACT.json'));rigid=load(plan.with_name('ACTUAL_RIGID_SURFACES.json'))
assert slide['plan_sha256']==rigid['plan_sha256']==sha(plan) and rigid['samples']==181 and not rigid['bad']
assert slide['fraction_delta'][0]==slide['fraction_delta'][-1]==0.
for path in paths:
    if path.suffix=='.py':ast.parse(path.read_text(encoding='utf-8-sig'))
result=dict(status='FROZEN, UNLAUNCHED NATIVE DIAGNOSTIC/OVERHEAD BUILDER; root exclusive grant required',owner='lord_remaining_review_r38',
            sha256={p.as_posix():sha(p) for p in sorted(set(paths))},
            scene=str(g['source']),expected_source_sha256=g['source_sha256'],output_contract='Fresh directory on D:/CodexArtWork only; no approved source save/runtime/game/desktop/cloth/export.',
            coverage='All181 full source half-phases, original complete approved body action/slot/duration,12 current native arm control channels, actual native original fist/neutral-wrist/bounds, independent source-scaled axial mace location-only. Actual physical finite shaft ray and equipped native triangle contact diagnostics before arm keys. Exact source controls/mace mount at entry/recovery.',
            expected_initial_outcome='Diagnostic may reject inherited source seam contacts. No baseline-count waiver: unclassified arm/body or weapon/equipped intersections block candidate saving. Complete actual posed selected surfaces/matrices retained for local witness review without another native load.',
            limitations='Four kernel regressions, AST/dependency checks and offline rigid-surface zero-crossing gate only. No native run, saved actor, clothed multi-view pixels, full action author approval or game export yet.')
f=OWN/'OVERHEAD_V7_FREEZE.json';f.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('FROZEN',f,sha(f),'dependencies',len(result['sha256']))
