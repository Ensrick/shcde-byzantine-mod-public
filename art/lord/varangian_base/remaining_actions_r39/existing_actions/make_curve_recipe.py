"""Create a scoped sweep/diagonal derivative of the retained V6 planner.

V6 is case-specific and is not imported as an executable shared API. This
generator records the exact inherited bytes and narrowly declared changes:
action/source/output routing, documented old coarse controls used as an initial
seed only, and raw complete target receipts. Native limits and method unchanged.
The source coarse seed is rejected evidence and never an accepted motion.
"""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
V6 = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review/reachable_overhead_v6.py')
EXPECTED = '4bcfa474e01db9f692d0a2e191469b0f04b8dbb4d5a320950590ad10ab0f808a'
assert hashlib.sha256(V6.read_bytes()).hexdigest() == EXPECTED
text = V6.read_text(encoding='utf-8')


def replace(old, new):
    global text
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)


replace('from pathlib import Path\n',
        'from pathlib import Path\nimport argparse,os\n'
        'os.environ["OPENBLAS_NUM_THREADS"]="1"\n'
        'os.environ["OMP_NUM_THREADS"]="1"\n'
        'os.environ["MKL_NUM_THREADS"]="1"\n')
replace("OWN=WORK/'mapping_review/reachable_overhead_v6';OWN.mkdir(exist_ok=True)",
        "parser=argparse.ArgumentParser();parser.add_argument('--action',choices=['sweep','right_diagonal'],required=True);args=parser.parse_args();ACTION=args.action\n"
        "OWN=WORK/('existing_actions/reachable_'+ACTION+'_v1');OWN.mkdir(exist_ok=False)")
replace("meta=load(WORK/'existing_actions/samples_v2/overhead.json')",
        "meta=load(WORK/('existing_actions/samples_v2/'+ACTION+'.json'))")
replace("oldguide=load(WORK/'mapping_review/FULL_OVERHEAD_NATIVE_GRASP_TRF_V4.json');reference=np.array([r['controls'] for r in oldguide['rows']]);fixed=np.tile(initial,(ncoef,1));rhs=reference-(B[:,:2]@fixed[:2]+B[:,-2:]@fixed[-2:]);coef=np.linalg.lstsq(B[:,free],rhs,rcond=None)[0];coef=np.clip(coef,lo+1e-5,hi-1e-5)",
        "seed_path=WORK/'existing_actions/COUPLED_COARSE_V1.json';oldguide=load(seed_path);seed=next(a for a in oldguide['actions'] if a['action']==ACTION);seed_times=np.array([r['source_phase'] for r in seed['rows']]);seed_controls=np.array([r['controls'] for r in seed['rows']]);reference=np.column_stack([np.interp(d['phases'],seed_times,seed_controls[:,i]) for i in range(P)]);fixed=np.tile(initial,(ncoef,1));rhs=reference-(B[:,:2]@fixed[:2]+B[:,-2:]@fixed[-2:]);coef=np.linalg.lstsq(B[:,free],rhs,rcond=None)[0];coef=np.clip(coef,lo+1e-5,hi-1e-5)\n"
        "(OWN/'TARGETS.json').write_text(json.dumps(dict(status='COMPLETE source-led targets only; coarse seed is rejected diagnostic evidence',action=ACTION,current_source_sha256=I['source_sha256'],original_source_sha256=meta['sha256'],samples_sha256=meta['samples_sha256'],seed_path=str(seed_path),seed_sha256=sha(seed_path),source_body_unchanged=True,native_limits_unchanged=True,current_native_grasp=grasp.tolist(),current_mace_mount=mount.tolist(),native_mace_length_m=native_length,entry_axis_rotation=C.tolist(),source_slide_fraction_range=[float(min(fraction-fraction[0])),float(max(fraction-fraction[0]))],rows=[dict(source_phase=float(d['phases'][j]),head_target=goals[j].tolist(),roll_target=rotgoals[j].tolist(),arm_world=worlds[j].tolist(),spacing_target=float(spacegoals[j]),axial_slide_m=float(slide[j])) for j in range(N)]),indent=2)+'\\n',encoding='utf-8')")
replace("status='OFFLINE COMPLETE SOURCE-LED OVERHEAD PLAN; actual helmet/body geometry/native/pixels pending'",
        "status='OFFLINE COMPLETE SOURCE-LED '+ACTION+' CURVE; exact full-grasp refinement/actual geometry/native/pixels pending'")
replace("dependencies={str(p):sha(p) for p in [inventory,reset,r28,baseline,Path(__import__('arm_model').__file__),Path(meta['samples_file'])]}",
        "dependencies={str(p):sha(p) for p in [inventory,reset,r28,baseline,seed_path,Path(__import__('arm_model').__file__),Path(meta['samples_file'])]}")
replace("current_native_sha256=I['source_sha256']",
        "action=ACTION, inherited_v6_recipe_sha256='" + EXPECTED + "', seed_scope='Rejected seven-pose diagnostic controls interpolated only to initialize this whole-curve solve; neither its targets nor motion are accepted', current_native_sha256=I['source_sha256']")
replace('"""Whole-trajectory bounded source-led planning; offline, no Blender/scene writes.',
        '"""Owned derivative of V6 whole-trajectory planning for sweep/diagonal only.')
ast.parse(text)
output = OWN / 'plan_attack_curve.py'
assert not output.exists(), 'Preserve existing recipe; changes require another named derivative'
output.write_text(text, encoding='utf-8')
(OWN / 'CURVE_DERIVATION.json').write_text(json.dumps(dict(
    original_recipe=str(V6), original_recipe_sha256=EXPECTED, derived_recipe=str(output),
    derived_recipe_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
    changes=['Source/output routing parameterized for sweep or right_diagonal only',
             'Rejected action-specific seven-pose coarse controls used only to initialize global bounded cubic curve',
             'Complete source-led head/roll/axial-slide/relative-grasp targets emitted before optimization',
             'Scoped1thread numerical environment; no native engine or model edits'],
    protected='Original V6 coherent frame transform, actual source axial-slide equation, actual current radial/axis grasp offsets, cubic whole-path method and unexpanded R26/R28 control limits unchanged',
    acceptance='No complete grip, native, source exact hand-path, contact, pixel or author acceptance is asserted by this offline derivation'), indent=2) + '\n', encoding='utf-8')
print(str(output))
