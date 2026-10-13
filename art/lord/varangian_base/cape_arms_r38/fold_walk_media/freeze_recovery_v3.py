"""Freeze corrected wrappers and exact original pixels before adoption/new capture."""
from pathlib import Path
import sys, datetime
sys.path.insert(0,str(Path(__file__).resolve().parent))
import media_common_v3 as c
old=c.BANK_ROOT/'media_fold_walk_v1/review__right_side'
inputs=c.candidate_inputs(c.CANDIDATE,require_binding=False)
c.require(inputs['source_sha256']=='e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53'
          and inputs['native_steps']==481 and inputs['native_review_frames']==[360,480], 'Selected exact fold002 differs')
c.check_dependencies(); runtime=c.check_package_runtime(); c.check_executables(); c.check_executables(blender=True)
prior=c.read_json(c.OWN/'FREEZE.json')
for name,digest in prior['production_recipes'].items(): c.require(c.sha(c.OWN/name)==digest,'Frozen V1 production bytes changed')
rows=[c.OWN/'FREEZE.json', c.BANK_ROOT/'NATIVE_INPUTS.json',old/'intent.json',old/'checkpoint.json',old.parent/'SCENE_OPENING.json',c.BANK_ROOT/'render.log']
rows += sorted((old/'image_receipts').glob('*.json')) + [old/'right_side.png'] + sorted((old/'right_side_walk').glob('*.png'))
c.require(len(list((old/'right_side_walk').glob('*.png')))==60, 'Original side capture incomplete')
record={'schema':'R38 fold002 complete two-view corrected wrapper v2',
        'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'production_recipes':c.recipe_hashes(),'dependencies':c.check_dependencies(),'package_runtime':runtime,
        'native_inputs':inputs,'adoption_authority':{'files':{str(p):c.sha(p) for p in rows},
        'cause':'V1 full-image capture inherited diagnostic-only top-level intent dimensions/frame/FPS, then correct manifest guard refused.',
        'preservation':'All frozen V1 recipes, images, per-image contracts, intent and failure log retained untouched.',
        'authorized_reuse':'Only exact actual per-image File/Frame/Camera/sample/dimensions/receipt/pixel verified PNG bytes; new provenance receipts explicitly state adoption, no re-render claim.'},
        'views':list(c.VIEWS),'frames_each':60,'fps':30,'seconds':2,'dimensions':[480,576],
        'cycles_samples':8,'native_saves':0,'native_solves':0,'freeze_script_sha256':c.sha(__file__),
        'scope':'Complete motion review only; body and raw cloth unchanged, no author acceptance.'}
c.write_new_json(c.OWN/'FREEZE_V3.json',record)
print('Corrected V2 frozen',c.sha(c.OWN/'FREEZE_V3.json'),flush=True)
