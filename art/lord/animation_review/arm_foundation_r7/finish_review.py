"""Bind the reviewed image package to the exact saved candidate and checks."""
from pathlib import Path
import json,hashlib
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(n):return json.loads((HERE/n).read_text())
meta=read('manifest.json');expected=meta['candidate_sha256']
assert sha(HERE/'Lord_R7_Guarded_Overhand.blend')==expected
assert sha(HERE/'Lord_R7_Arm_Control_Neutral.blend')==meta['neutral_sha256']
for p,h in meta['scripts_sha256'].items():assert sha(p)==h
checks=read('verification.json');assert checks['candidate_sha256']==expected
assert sha(HERE/'verify.py')==checks['verification_script_sha256']
assert checks['author_rejected_R6_negative_case']['new_profile_rejects']
assert all(t['rejected'] for t in checks['api_rejections'])
for n in ['render_all.json','render_diagnostic.json']:
 r=read(n);assert r['scene_sha256']==expected and sha(HERE/'render.py')==r['script_sha256']
 for name,h in r['images'].items():assert sha(HERE/'frames'/(name+'.png'))==h
composition=read('composition.json');assert composition['candidate_sha256']==expected
assert sha(HERE/'compose.py')==composition['script_sha256']
for r in composition['composites']:
 assert sha(HERE/r['output'])==r['sha256']
 for name,h in r['inputs'].items():assert sha(HERE/'frames'/name)==h
reviewed=['left_arm_review.png','arm_diagnostic.png','frames/right.png','frames/back.png','frames/hand.png']
receipt={'date':'2026-10-02','candidate_sha256':expected,
 'files':{n:sha(HERE/n) for n in ['calibration.json','fit.json','manifest.json','verification.json',
 'render_all.json','render_diagnostic.json','composition.json','README.md','CONTRACT.md']+reviewed},
 'agent_visual_review':{'inspected':reviewed,
 'finding':'The left elbow sits below the shoulder and flexes toward the held shaft without the previous extreme raised/rolled arm. Front, side and hidden-cloak/yoke views show the actual skinned forearm. Original open fingers and the right-hand open grip remain visible; equipment fitting and closed grasps are not certified.'},
 'scope':'static left-arm control foundation and candidate only',
 'author_review':'pending','game_installation':'none',
 'remaining':['author arm-pose review','closed glove grips','kit clearance/fitting',
 'other limb calibration','historical action migration','motion and cloth review','native sprite facings/export']}
(HERE/'review_receipt.json').write_text(json.dumps(receipt,indent=2))
print('## R7 exact-scene review package verified',expected)
