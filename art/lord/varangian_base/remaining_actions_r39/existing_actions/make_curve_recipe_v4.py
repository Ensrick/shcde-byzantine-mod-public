"""Own diagonal derivative: corrected source-world guide, unchanged protected law."""
import hashlib
import json
from pathlib import Path

own = Path(__file__).resolve().parent
parent = own / 'plan_attack_curve_v3.py'
text = parent.read_text()
assert hashlib.sha256(parent.read_bytes()).hexdigest() == '9b9ef1640e1abc0d5f49d2fb8b1c5c42daae93e2e9926e8257079327aa76cd5b'
text = text.replace("choices=['sweep','right_diagonal']", "choices=['right_diagonal']")
text = text.replace("'_v3');OWN.mkdir(exist_ok=False)", "'_v4');OWN.mkdir(exist_ok=False)")
start = text.index('oldlocal=')
end = text.index('# Positive cubic basis', start)
text = text[:start] + '''target_path=WORK/'existing_actions/diagonal_source_world_targets_v5/TARGETS.json'
target_data=load(target_path);assert target_data['action']==ACTION and target_data['sample_count']==N
assert target_data['current_source_sha256']==I['source_sha256'] and target_data['original_source_sha256']==meta['sha256']
assert np.max(abs(np.array(target_data['current_native_grasp'])-grasp))<1e-8
assert all(row['source_phase']==phase for row,phase in zip(target_data['rows'],d['phases']))
goals=np.array([row['head_target'] for row in target_data['rows']]);rotgoals=np.array([row['roll_target'] for row in target_data['rows']]);worlds=np.array([row['arm_world'] for row in target_data['rows']]);spacegoals=np.array([row['spacing_target'] for row in target_data['rows']])
assert np.max(abs(np.array([row['axial_slide_m'] for row in target_data['rows']])-slide))<1e-9
''' + text[end:]
start = text.index("seed_path=WORK/'existing_actions/COUPLED_COARSE_V1.json'")
end = text.index("row_size=37;", start)
text = text[:start] + '''seed_path=WORK/'existing_actions/reachable_right_diagonal_v3/PLAN.json';seed=load(seed_path);seed_times=np.array([r['source_phase'] for r in seed['rows']]);seed_controls=np.array([r['controls'] for r in seed['rows']]);reference=np.column_stack([np.interp(d['phases'],seed_times,seed_controls[:,i]) for i in range(P)]);fixed=np.tile(initial,(ncoef,1));rhs=reference-(B[:,:2]@fixed[:2]+B[:,-2:]@fixed[-2:]);coef=np.linalg.lstsq(B[:,free],rhs,rcond=None)[0];coef=np.clip(coef,lo+1e-5,hi-1e-5)
target_record=dict(target_data);target_record.update(status='CORRECTED source-world desired targets only; prior rejected curve initializes optimizer but is not accepted',parent_targets_path=str(target_path),parent_targets_sha256=sha(target_path),seed_path=str(seed_path),seed_sha256=sha(seed_path));(OWN/'TARGETS.json').write_text(json.dumps(target_record,indent=2)+'\\n',encoding='utf-8')
''' + text[end:]
text = text.replace('inventory,reset,r28,baseline,seed_path,Path(__import__', 'inventory,reset,r28,baseline,seed_path,target_path,Path(__import__')
text = text.replace("seed_scope='Rejected seven-pose diagnostic controls interpolated only to initialize this whole-curve solve; neither its targets nor motion are accepted'",
                    "seed_scope='Prior complete V3 controls initialize coefficients only; its helmet-crossing tool target/path remain rejected'")
text = text.replace("derivative_v3_changes='Exact batched37-channel law verified before solve; original scalar FK used for every final output pose; same45 outer/60 inner bounds and checkpoints'",
                    "derivative_v4_changes='Replace unsafe persistent entry-frame mapping with separately published original source-world guide and explicit smooth carry reconciliation only at0–12/72–90. Full body, source axial slide, current radial/shaft-axis grasp, residual weights and native limits remain unchanged', derivative_v3_changes='Exact batched37-channel law verified before solve; original scalar FK used for every final output pose; same45 outer/60 inner bounds and checkpoints'")
recipe = own / 'plan_attack_curve_v4.py'
assert not recipe.exists()
compile(text, str(recipe), 'exec')
recipe.write_text(text, encoding='utf-8')

wrapper_parent = own / 'run_curve.py'
wrapper_text = wrapper_parent.read_text()
wrapper_text = wrapper_text.replace("choices=('sweep', 'right_diagonal')", "choices=('right_diagonal',)")
wrapper_text = wrapper_text.replace('choices=(1, 2, 3), type=int, default=1', 'choices=(4,), type=int, default=4')
wrapper_text = wrapper_text.replace("OWN / 'run_curve.py'", "OWN / 'run_curve_v4.py'")
wrapper_text = wrapper_text.replace("WORK / 'existing_actions/COUPLED_COARSE_V1.json',",
                                    "WORK / 'existing_actions/reachable_right_diagonal_v3/PLAN.json', WORK / 'existing_actions/diagonal_source_world_targets_v5/TARGETS.json',")
wrapper_text = wrapper_text.replace('if args.recipe_version == 3:', 'if args.recipe_version == 4:')
wrapper = own / 'run_curve_v4.py'
assert not wrapper.exists()
compile(wrapper_text, str(wrapper), 'exec')
wrapper.write_text(wrapper_text, encoding='utf-8')
receipt_path = own / 'CURVE_DERIVATION_V4.json'
assert not receipt_path.exists()
receipt_path.write_text(json.dumps(dict(status='PREPARED offline derivative, not launched or accepted',
      parent_recipe=str(parent), parent_sha256=hashlib.sha256(parent.read_bytes()).hexdigest(),
      generator=str(Path(__file__).resolve()), generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      recipe_sha256=hashlib.sha256(recipe.read_bytes()).hexdigest(), wrapper_sha256=hashlib.sha256(wrapper.read_bytes()).hexdigest(),
      changes='Correct unsafe diagonal source/tool frame mapping with original-source world targets and smooth carry endpoint reconciliation. Prior rejected full curve seeds only coefficients. All source body poses, neutral fists/wrists, native bounds, exact batch/scalar residual law,13 cubic coefficients and45/60 bounded iteration contracts preserved.',
      limits='Desired geometry scan and numeric plan are independent preparations. No native scene, actual fitted clearance, complete grasp, cloth, pixels, author acceptance or game install implied.'), indent=2) + '\n', encoding='utf-8')
print(recipe, wrapper, flush=True)
